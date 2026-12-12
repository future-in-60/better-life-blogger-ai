"""One reservation per Gemini attempt, including retries and image decisions."""
import json
import os
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

PACIFIC = ZoneInfo('America/Los_Angeles')
LEDGER = Path('checkpoint/gemini-budget.json')
REPORT = Path('output/gemini-budget.json')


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
    if LEDGER.exists():
        try:
            state = json.loads(LEDGER.read_text())
            if state['day'] == day:
                return state
        except (ValueError, KeyError, TypeError) as e:
            raise QuotaStop('Unreadable quota checkpoint') from e
    return dict(day=day, stages={}, recent=[], blocked=None)


def save(state):
    atomic(LEDGER, state)
    atomic(REPORT, {k:v for k,v in state.items() if k!='recent'})


def check():
    state = read()
    cap = int(os.getenv('GEMINI_DAILY_CAP') or '75')
    if sum(state['stages'].values()) >= cap:
        state['blocked'] = state['blocked'] or 'local daily budget'
    state['limit'] = cap
    if state['blocked']:
        save(state)
        raise QuotaStop(state['blocked'])
    return state


def reserve(stage):
    rpm = int(os.getenv('GEMINI_RPM_CAP') or '8')
    if rpm < 1:
        raise QuotaStop('Requests disabled')
    while True:
        state = check()
        now = time.time()
        recent = [t for t in state['recent'] if t > now-60]
        if len(recent) < rpm:
            break
        time.sleep(max(1, 61-(now-recent[0])))
    state['recent'] = recent+[now]
    state['stages'][stage] = state['stages'].get(stage,0)+1
    save(state)


def invoke(stage, func, **kwargs):
    from resilience import quota_window
    reserve(stage)
    try:
        return func(**kwargs)
    except Exception as exc:
        window = quota_window(exc)
        if window in ('day','unknown'):
            state = read()
            state['blocked'] = 'provider '+window+' quota'
            save(state)
            raise QuotaStop(state['blocked']) from None
        raise


def client():
    from google import genai
    from google.genai import types
    return genai.Client(api_key=os.environ['GEMINI_API_KEY'],
                         http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1)))
