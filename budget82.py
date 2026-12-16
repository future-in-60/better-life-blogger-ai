"""One reservation per Gemini attempt, including retries and image decisions."""
import json
import fcntl
import hashlib
from contextvars import ContextVar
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
# Stock and writing use separate runs but spend the same lifetime balance.
WRITE_FLOOR = 9


def stock_slots(state, question):
    row=state.get('manuscripts',{}).get(identity(question),{})
    return 32-row.get('total',0)-WRITE_FLOOR


RESEARCH = {'source_check', 'excerpts', 'queries', 'urls', 'topic814'}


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
            if 'days' in state:
                import daily8123 as daily
                daily.validate(state)
                return daily.roll(state,day)
            if LEDGER.with_name('daily8123').joinpath('head.json').exists():
                raise QuotaStop('Stale budget checkpoint')
            if 'recent' not in state:
                # The portable artifact omits the rolling window. Recover it from
                # dispatch timestamps and token reservations before changing runs.
                state['recent']=sorted(set(state.get('starts',[])) | {r[0] for r in state.get('tokens',[])})
            if os.getenv('GITHUB_ACTIONS')=='true' and state['day']!=day:
                from runtime812 import POLICY
                if not POLICY.get('reset') or state['day']>day:
                    return state
            if state['day'] == day:
                return state
        except (ValueError, KeyError, TypeError) as e:
            raise QuotaStop('Unreadable quota checkpoint') from e
    return dict(day=day, stages={}, recent=state.get('recent',[]), blocked=None,
                manuscripts=state.get('manuscripts',{}),runs=state.get('runs',{}),
                tokens=state.get('tokens',[]),cooldown=state.get('cooldown',0), outages=state.get('outages',{}))


def save(state):
    if 'days' in state:
        from daily8123 import commit
        commit(state)
    else:
        if LEDGER.with_name('daily8123').joinpath('head.json').exists():
            raise QuotaStop('Stale budget checkpoint')
        atomic(LEDGER, state)
    report={k:v for k,v in state.items() if k not in ('recent','runs','manuscripts','days','reservations')}
    if _article.get():
        report['manuscript']=state.get('manuscripts',{}).get(_article.get()[0])
    atomic(REPORT, report)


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


_article = ContextVar('article', default=None)


def identity(question):
    return hashlib.sha256(' '.join(question.casefold().split()).encode()).hexdigest()


def bind(question, recovery=False):
    if not question.strip():
        raise QuotaStop('Missing manuscript identity')
    key = identity(question)
    with locked():
        state = read()
        records = state.setdefault('manuscripts', {})
        if recovery and key not in records:
            raise QuotaStop('Legacy request history unavailable for this manuscript')
        records.setdefault(key, dict(total=0, recovery=0, rounds=[]))
        _article.set((key, recovery))
        run_check(state,'bind')
        save(state)


def revision(round_id):
    if not _article.get():
        raise QuotaStop('Missing manuscript for revision')
    key, _ = _article.get()
    with locked():
        state = read()
        rounds = state['manuscripts'][key]['rounds']
        if round_id not in rounds:
            if len(rounds) >= 2:
                raise QuotaStop('Manuscript revision limit')
            rounds.append(round_id)
            save(state)


def run_check(state, stage):
    run = [os.getenv('GITHUB_RUN_ID','local'), os.getenv('GITHUB_RUN_ATTEMPT','1')]
    runs = state.setdefault('runs', {})
    if state.get('run'):
        runs['/'.join(state['run'])] = [state['run_calls'], state['research_calls']]
    if state.get('run') != run:
        total, research = runs.get('/'.join(run), [0,0])
        state.update(run=run,run_calls=total,research_calls=research,starts=[])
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


def check_service(state,model):
    from resilience import ServicePaused
    deadline=state.get('outages',{}).get(model,0)
    if deadline>time.time():
        raise ServicePaused('HTTP 503 cooldown until '+datetime.fromtimestamp(deadline,PACIFIC).isoformat(),code=503)


def pause_model(model):
    with locked():
        state=read()
        state.setdefault('outages',{})[model]=time.time()+900
        save(state)


def _reserve(stage, estimate, model=PRIMARY):
    rpm=min(10,int(os.getenv('GEMINI_RPM_CAP') or '10'))
    tpm=min(250000,int(os.getenv('GEMINI_TPM_CAP') or '250000'))
    if rpm < 1 or estimate>tpm:
        raise QuotaStop('Request outside minute budget')
    while True:
        state=check()
        check_service(state,model)
        run_check(state,stage)
        models=state.setdefault('models',{})
        if model not in (PRIMARY,BACKUP):
            raise QuotaStop('Unapproved model')
        if model==BACKUP and models.get(model,0)>=5:
            raise QuotaStop('Auxiliary model daily safety cap')
        now=time.time()
        if 'days' in state and datetime.fromtimestamp(now,PACIFIC).date().isoformat()!=state['day']:
            continue
        recent=[t for t in state['recent'] if t>now-60]
        tokens=[row for row in state.get('tokens',[]) if row[0]>now-60]
        until=state.get('cooldown',0)
        if recent:
            until=max(until,recent[-1]+6.1)
        if len(recent)>=rpm:
            until=max(until,recent[-rpm]+60)
        if sum(row[1] for row in tokens)+estimate>tpm:
            until=max(until,tokens[0][0]+60)
        if until<=now:
            break
        time.sleep(until-now+0.01)
    if os.getenv('REQUIRE_ARTICLE_LEDGER')=='1' and not _article.get():
        raise QuotaStop('Missing manuscript context')
    if _article.get():
        key, recovery = _article.get()
        row = state.get('manuscripts',{}).get(key)
        if not row or row['total'] >= 32 or (recovery and row['recovery'] >= 12):
            raise QuotaStop('Manuscript request limit or missing ledger')
        if (os.getenv('RESEARCH_STOCK')=='true' and stage in RESEARCH
                and 32-row['total']<=WRITE_FLOOR):
            raise QuotaStop('Stock must preserve manuscript writing budget')
        row['total'] += 1
        row['recovery'] += int(recovery)
    models[model]=models.get(model,0)+1
    state['run_calls']+=1
    if stage in RESEARCH:
        state['research_calls']+=1
    state['runs']['/'.join(state['run'])]=[state['run_calls'],state['research_calls']]
    if 'days' in state:
        rid='/'.join(state['run'])+'/'+str(state['run_calls'])
        if rid in state['reservations']:
            raise QuotaStop('Duplicate reservation')
        state['reservations'][rid]=[now,stage,model]
    state.setdefault('starts',[]).append(now)
    state.update(recent=recent+[now],tokens=tokens+[[now,estimate]],rpm=rpm)
    state['stages'][stage]=state['stages'].get(stage,0)+1
    save(state)
    return state


def reserve(stage):
    with locked():
        _reserve(stage,0)


def invoke(stage, func, *, estimate=0, model_id=PRIMARY, input_bytes=None, diagnostics=None, **kwargs):
    # Keep the lock through dispatch so concurrent workers observe quota responses.
    from resilience import quota_kind
    with locked():
        state=_reserve(stage,estimate,model_id)
        import runtime812 as rt
        record=dict(stage=stage,model_id=model_id,at=(state.get("starts") or [None])[-1],day=state.get("day"),retry_index=rt.ATTEMPT.get(),
                    switch='persistent_503' if rt.SWITCHED.get() else None,attempt=state['run_calls'],prompt_bytes=input_bytes,
                    reserved_tpm=estimate,actual_input=None,actual_output=None,actual_total=None)
        def report():
            if diagnostics:
                record.update(diagnostics)
            # GitHub truncates per-step notices. Retain all attempts in the artifact.
            if os.getenv('GITHUB_ACTIONS')=='true':
                with (REPORT.parent/'usage.jsonl').open('a') as f:
                    print(json.dumps(record),file=f)
            print(json.dumps(dict(usage=record)),flush=True)
        try:
            result=func(**kwargs)
        except Exception as exc:
            if diagnostics:
                record['error']=str(diagnostics.get('http') or diagnostics.get('sdk_error','OtherError'))
            else:
                record['error']=str(getattr(exc,'code',None) or type(exc).__name__)
            report()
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
        usage=getattr(result,'usage_metadata',None)
        for field,attr in [('actual_input','prompt_token_count'),('actual_output','candidates_token_count'),
                           ('actual_total','total_token_count')]:
            value=getattr(usage,attr,None)
            if type(value) is int:
                record[field]=value
        report()
        count=record['actual_total']
        if type(count) is int and count>0:
            state['tokens'][-1][1]=count
            save(state)
        return result


def client():
    from google import genai
    from google.genai import types
    return genai.Client(api_key=os.environ['GEMINI_API_KEY'],
                         http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1)))
