import json
import re

class InvalidResponse(ValueError):
    pass

def normalize(raw, stage):
    if not isinstance(raw,str) or not raw.strip(): raise InvalidResponse('empty response')
    raw=raw.strip()
    raw=re.sub(r'^```(?:json)?\s*|\s*```$', '', raw, flags=re.I)
    try: value=json.loads(raw)
    except ValueError: raise InvalidResponse('invalid JSON') from None
    def valid(v):
        if not isinstance(v,dict): return False
        def s(k): return isinstance(v.get(k),str) and bool(v[k].strip())
        def arr(k,typ): return isinstance(v.get(k),list) and all(isinstance(x,typ) for x in v[k])
        if stage=='selection': return s('question')
        if stage in ('urls','excerpts','queries'): return arr(stage,str)
        if stage=='plan': return arr('questions',dict) and len(v['questions'])==15 and arr('clusters',(dict,str)) and len(v['clusters'])==3 and all(isinstance(q.get('question'),str) and q['question'].strip() for q in v['questions'])
        if stage in ('metadata','body','write','review'):
            if v.get('status') not in ('READY FOR REVIEW','HOLD','NEEDS REVISION') or not arr('blockers',str): return False
            if stage=='review' or v['status']!='READY FOR REVIEW': return True
            if stage=='metadata': return s('title') and s('description') and len(v['description'])<=160
            if stage=='body': return s('body') and arr('evidence_log',dict) and bool(v['evidence_log']) and all(isinstance(c.get('claim'),str) and c['claim'].strip() and type(c.get('source_id')) is int for c in v['evidence_log'])
            return all(s(k) for k in ('question','title','description','body')) and arr('evidence_log',dict) and bool(v['evidence_log']) and all(all(isinstance(c.get(k),str) and c[k].strip() for k in ('claim','url','excerpt')) for c in v['evidence_log'])
        return False
    candidates=value if isinstance(value,list) else [value]
    matches=[v for v in candidates if valid(v)]
    if len(matches)==1 or (stage=='selection' and matches): return matches[0]
    if stage in ('urls','excerpts','queries') and isinstance(value,list) and all(isinstance(x,str) for x in value): return {stage:value}
    raise InvalidResponse('missing, ambiguous or invalid fields: '+stage)
