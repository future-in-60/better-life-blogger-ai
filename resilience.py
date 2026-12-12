import os,time,json,hashlib
from pathlib import Path
TRANSIENT={429,500,502,503,504}
def quota_window(exc):
    # Never log raw API messages or project identifiers.
    if getattr(exc, 'code', None)!=429:
        return None
    message=(str(exc)+str(getattr(exc,'details',''))).lower().replace(' ', '')
    if any(k in message for k in ('perday','daily','per_day')):
        return 'day'
    if any(k in message for k in ('perminute','per_minute')):
        return 'minute'
    return 'unknown'

def retry(call, record, sleep=time.sleep):
    for i in range(5):
        try: return call()
        except Exception as e:
            code=getattr(e,'code',None)
            window=quota_window(e)
            repeat=code in TRANSIENT and i<4 and window!='day'
            event={'attempt':i+1,'code':code,'type':type(e).__name__,'retry':repeat}
            if window: event['quota_window']=window
            record(event)
            if not repeat: raise
            sleep(61 if window=='minute' else (10,30,60,120)[i])
def cached(stage,prompt,model,call):
    key=hashlib.sha256(json.dumps([stage,prompt,model,'6.2']).encode()).hexdigest()
    p=Path('checkpoint')/(key+'.json')
    # Never replay a HOLD indefinitely. Bound the lifetime of successful model decisions too.
    if p.exists() and time.time()-p.stat().st_mtime < 7*86400:
        try:
            value=json.loads(p.read_text())
            if value.get('status','READY FOR REVIEW')=='READY FOR REVIEW' and not value.get('blockers'):
                return value
        except (OSError,ValueError,AttributeError):
            pass
    value=call()
    if value.get('status','READY FOR REVIEW')!='READY FOR REVIEW' or value.get('blockers'):
        return value
    p.parent.mkdir(exist_ok=True)
    tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(value,ensure_ascii=False)); tmp.replace(p)
    return value
