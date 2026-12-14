import os,time,json,hashlib,random
from pathlib import Path
TRANSIENT={429,500,502,503,504}
def quota_kind(exc):
    """Prefer provider quota violations over generic messages listing several limits."""
    import re
    if str(getattr(exc,'code',None))!='429':
        return None
    fields=[]
    def walk(obj):
        if isinstance(obj,dict):
            for key,value in obj.items():
                if key in ('quotaId','quota_id','quotaMetric','quota_metric','quota_limit','quota_limit_name'):
                    fields.append(str(value))
                elif isinstance(value,(dict,list)):
                    walk(value)
        elif isinstance(obj,list):
            for part in obj:
                walk(part)
    walk(getattr(exc,'details',None))
    walk(getattr(exc,'response_json',None))
    def classify(text):
        lower=text.lower()
        flat=re.sub('[^a-z0-9]','',lower)
        if 'perday' in flat or 'daily' in flat or re.search(r'\b(rpd|tpd)\b',lower):
            return 'day'
        if 'perminute' in flat or re.search(r'\b(rpm|tpm)\b',lower):
            return 'tpm' if 'token' in flat or 'tpm' in lower else 'rpm'
        return None
    return classify(' '.join(fields)) or classify(str(exc)) or 'unknown'


def quota_window(exc):
    kind=quota_kind(exc)
    return 'minute' if kind in ('rpm','tpm') else kind

class ServicePaused(RuntimeError):
    def __init__(self,message='',*,code=None):
        super().__init__(message)
        self.code=code


def retry(call, record, sleep=time.sleep, *, fallback=None):
    strict=os.getenv('STOP_ON_LIMIT')=='1' or bool(os.getenv('CHECKPOINT_RUN'))
    for i in range(5):
        try: return call()
        except ServicePaused:
            raise
        except Exception as e:
            code=getattr(e,'code',None)
            window=quota_window(e)
            repeat=code in TRANSIENT and i<4 and window not in ('day','unknown')
            if strict and str(code) in ('503','429'):
                record(dict(attempt=i+1,code=int(code),kind=error_kind(e),type=type(e).__name__,retry=False))
                raise ServicePaused('HTTP '+str(code)+' paused without retry',code=int(code)) from None
            if code==503 and i>=2:
                repeat=False
            event={'attempt':i+1,'code':code,'kind':error_kind(e),'type':type(e).__name__,'retry':repeat}
            if window: event.update(quota_window=window,quota_kind=quota_kind(e))
            if repeat:
                event['delay']=round(random.uniform(8,12)*2**i,2) if code==503 else (61 if window=='minute' else (10,30,60,120)[i])
            record(event)
            if not repeat:
                if code==503:
                    if fallback:
                        return fallback()
                    raise ServicePaused('Persistent HTTP 503',code=503) from None
                raise
            sleep(event['delay'])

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
    from runtime812 import SWITCHED
    if SWITCHED.get():
        return value
    if value.get('status','READY FOR REVIEW')!='READY FOR REVIEW' or value.get('blockers'):
        return value
    p.parent.mkdir(exist_ok=True)
    tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(value,ensure_ascii=False)); tmp.replace(p)
    return value


def error_kind(exc):
    import httpx
    import requests
    code=getattr(exc,'code',None)
    if str(code).isdigit() and 500<=int(code)<600:
        return 'server'
    if isinstance(exc,(httpx.TransportError,requests.ConnectionError,requests.Timeout,TimeoutError,ConnectionError)):
        return 'network'
    if code:
        return 'api'
    return 'sdk'
