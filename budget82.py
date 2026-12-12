"""One reservation per Gemini attempt, including retries and image decisions."""
import json
import fcntl
from contextlib import contextmanager
import os
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

PRIMARY='gemini-3.5-flash-lite'
BACKUP='gemini-3.1-flash-lite'
PACIFIC = ZoneInfo('America/Los_Angeles')
LEDGER = Path('checkpoint/gemini-budget.json')
REPORT = Path('output/gemini-budget.json')
RESEARCH = {'source_check', 'excerpts', 'queries', 'urls'}


class QuotaStop(RuntimeError):
    pass


def atomic(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False))
    tmp.replace(path)


def today():
    return datetime.fromtimestamp(time.time(), PACIFIC).date().isoformat()


def read():
    day = today()
    state = {}
    if LEDGER.exists():
        try:
            state = json.loads(LEDGER.read_text())
            if 'recent' not in state:
                # The portable artifact omits the rolling window. Recover it from
                # dispatch timestamps and token reservations before changing runs.
                state['recent']=sorted(set(state.get('starts',[])) | {r[0] for r in state.get('tokens',[])})
            if state['day'] == day:
                return state
        except (ValueError, KeyError, TypeError) as e:
            raise QuotaStop('Unreadable quota checkpoint') from e
    return dict(day=day, stages={}, recent=state.get('recent',[]), blocked=None,
                tokens=state.get('tokens',[]),cooldown=state.get('cooldown',0))


def save(state):
    atomic(LEDGER, state)
    atomic(REPORT, {k:v for k,v in state.items() if k!='recent'})


def check():
    state = read()
    cap = min(400,int(os.getenv('GEMINI_DAILY_CAP') or '400'))
    if state['blocked']=='local daily budget' and sum(state['stages'].values())<cap:
        state['blocked']=None
    if sum(state['stages'].values()) >= cap:
        state['blocked'] = state['blocked'] or 'local daily budget'
    state['limit'] = cap
    if state['blocked']:
        save(state)
        raise QuotaStop(state['blocked'])
    return state


def run_check(state, stage):
    # Use the workflow attempt identity so a restore does not reset daily spend.
    run = (os.getenv('GITHUB_RUN_ID','local'), os.getenv('GITHUB_RUN_ATTEMPT','1'))
    if state.get('run') != list(run):
        state.update(run=list(run),run_calls=0,research_calls=0,starts=[])
    if state['run_calls'] >= 22:
        save(state)
        raise QuotaStop('per-run request limit')
    if stage in RESEARCH and state['research_calls'] >= 12:
        save(state)
        raise QuotaStop('per-run research limit')


@contextmanager
def locked():
    LEDGER.parent.mkdir(exist_ok=True,parents=True)
    with LEDGER.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        yield


def _reserve(stage, estimate, model=PRIMARY):
    rpm=min(10,int(os.getenv('GEMINI_RPM_CAP') or '10'))
    if rpm < 1 or estimate>250000:
        raise QuotaStop('Request outside minute budget')
    while True:
        state=check()
        run_check(state,stage)
        models=state.setdefault('models',{})
        if model not in (PRIMARY,BACKUP):
            raise QuotaStop('Unapproved model')
        if model==BACKUP and models.get(model,0)>=5:
            raise QuotaStop('Auxiliary model daily safety cap')
        now=time.time()
        recent=[t for t in state['recent'] if t>now-60]
        tokens=[row for row in state.get('tokens',[]) if row[0]>now-60]
        until=state.get('cooldown',0)
        if recent:
            until=max(until,recent[-1]+6)
        if len(recent)>=rpm:
            until=max(until,recent[-rpm]+60)
        if sum(row[1] for row in tokens)+estimate>250000:
            until=max(until,tokens[0][0]+60)
        if until<=now:
            break
        time.sleep(until-now+0.01)
    models[model]=models.get(model,0)+1
    state['run_calls']+=1
    if stage in RESEARCH:
        state['research_calls']+=1
    state.setdefault('starts',[]).append(now)
    state.update(recent=recent+[now],tokens=tokens+[[now,estimate]],rpm=rpm)
    state['stages'][stage]=state['stages'].get(stage,0)+1
    save(state)
    return state


def reserve(stage):
    with locked():
        _reserve(stage,0)


def invoke(stage, func, *, estimate=0, model_id=PRIMARY, **kwargs):
    # Keep the lock through dispatch so concurrent workers observe quota responses.
    from resilience import quota_kind
    with locked():
        state=_reserve(stage,estimate,model_id)
        try:
            result=func(**kwargs)
        except Exception as exc:
            kind=quota_kind(exc)
            if kind:
                state['last_429']=kind
                if kind=='day':
                    state['blocked']='provider day quota'
                else:
                    state['cooldown']=time.time()+61
                save(state)
                if kind in ('day','unknown'):
                    raise QuotaStop('provider '+kind+' quota') from None
            raise
        count=getattr(getattr(result,'usage_metadata',None),'total_token_count',None)
        if type(count) is int and count>0:
            state['tokens'][-1][1]=count
            save(state)
        return result


def client():
    from google import genai
    from google.genai import types
    return genai.Client(api_key=os.environ['GEMINI_API_KEY'],
                         http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1)))


def reconcile():
    # Two legacy qualification requests ran before cache restore. Account for
    # them once and only on the Pacific date of the corresponding Actions runs.
    with locked():
        state=read()
        if state['day']=='2026-12-12' and 'pre_restore_qualifications' not in state:
            state['pre_restore_qualifications']=['48959474443','48959566439']
            state['stages']['pre_restore_qualifications']=2
            models=state.setdefault('models',{})
            models[BACKUP]=models.get(BACKUP,0)+2
            save(state)
