import os,time,json,hashlib
from pathlib import Path
TRANSIENT={429,500,502,503,504}
def retry(call, record, sleep=time.sleep):
    for i in range(5):
        try: return call()
        except Exception as e:
            code=getattr(e,'code',None)
            record({'attempt':i+1,'code':code,'type':type(e).__name__,'retry':code in TRANSIENT and i<4})
            if code not in TRANSIENT or i==4: raise
            sleep((10,30,60,120)[i])
def cached(stage,prompt,model,call):
    key=hashlib.sha256(json.dumps([stage,prompt,model,'6.2']).encode()).hexdigest()
    p=Path('checkpoint')/(key+'.json')
    if p.exists(): return json.loads(p.read_text())
    value=call(); p.parent.mkdir(exist_ok=True)
    tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(value,ensure_ascii=False)); tmp.replace(p)
    return value
