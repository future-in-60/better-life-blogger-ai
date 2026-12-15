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
        if stage=='topic814':
            return arr('overlaps',str) and arr('ideas',dict) and all(all(isinstance(r.get(k),list) for k in ('terms','ids','photos')) for r in v['ideas'])
        if stage=='outline89':
            return arr('sections',dict) and all(isinstance(x.get('heading'),str) and
                isinstance(x.get('sources'),list) and all(type(k) is int for k in x['sources']) for x in v['sections'])
        if stage=='example89': return s('example')
        if stage in ('prose89','section811'):
            return bool(v) and (stage=='section811' or s('example')) and all((k=='example' or re.fullmatch('p[0-9]+',k)) and s(k) for k in v)
        if stage=='repair_prose':
            return bool(v) and all(re.fullmatch(r'b[0-9]+_s[0-9]+',k) and isinstance(t,str) for k,t in v.items())
        if stage=='repair_choices':
            return bool(v) and all(k.isdecimal() and arr(k,str) and all(i.isdecimal() for i in ids)
                                   for k,ids in v.items())
        if stage=='repair_plan':
            return arr('plans',dict) and all(type(x.get('block')) is int and isinstance(x.get('sources'),list)
                and all(type(k) is int for k in x['sources']) for x in v['plans'])
        if stage=='repair_blocks':
            return arr('parts',dict) and all(type(x.get('block')) is int and type(x.get('source')) is int
                and isinstance(x.get('text'),str) for x in v['parts'])
        if stage=='repair_parts': return arr('parts',dict) and all(isinstance(x.get('text'),str) and type(x.get('source')) is int for x in v['parts'])
        if stage=='claim_audit' and not (arr('claims',dict) and all(type(x.get('block')) is int and type(x.get('source')) is int and isinstance(x.get('claim'),str) and x['claim'].strip() for x in v['claims'])): return False
        if stage in ('claim_audit','block_review'):
            return v.get('status') in ('READY FOR REVIEW','HOLD','NEEDS REVISION') and arr('blockers',str) and arr('rejected',int) and all(type(i) is int for i in v['rejected'])
        if stage=='source_check':
            return v.get('status') in ('READY FOR REVIEW','HOLD','NEEDS REVISION') and arr('blockers',str) and arr('excerpts',str)
        if stage=='selection': return s('question')
        if stage=='photo_plan': return arr('photos',dict) and all(isinstance(x.get('query'),str) and type(x.get('section')) is int for x in v['photos'])
        if stage in ('urls','excerpts','queries'): return arr(stage,str)
        if stage=='plan': return arr('questions',dict) and len(v['questions'])==15 and arr('clusters',(dict,str)) and len(v['clusters'])==3 and all(isinstance(q.get('question'),str) and q['question'].strip() for q in v['questions'])
        if stage in ('metadata','body','write','review'):
            if isinstance(v.get('status'),str): v['status']=v['status'].strip().upper().replace('_',' ')
            b=v.get('blockers')
            if isinstance(b,str): v['blockers']=[] if b.strip().lower() in ('','none','no blockers','n/a','[]') else [b.strip()]
            if stage=='metadata':
                if isinstance(v.get('description'),str):
                    d=v['description'].strip()
                    if len(d)>160: d=(d[:157].rsplit(' ',1)[0] or d[:157])+'…'
                    v['description']=d
                if isinstance(v.get('overlap_url'),str) and v['overlap_url'].strip().lower() in ('none','n/a','null',''): v['overlap_url']=''
                v.setdefault('overlap_url','')
                v.setdefault('category','Lifestyle')
            if stage=='body' and isinstance(v.get('evidence_log'),list):
                for c in v['evidence_log']:
                    if isinstance(c,dict) and isinstance(c.get('source_id'),str) and re.fullmatch(r'[0-9]{1,6}',c['source_id']): c['source_id']=int(c['source_id'])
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
    details=[]
    for v in candidates:
        if not isinstance(v,dict): continue
        if stage in ('metadata','body','write','review'):
            if v.get('status') not in ('READY FOR REVIEW','HOLD','NEEDS REVISION'): details.append('status: invalid enum')
            if not isinstance(v.get('blockers'),list) or not all(isinstance(x,str) for x in v['blockers']): details.append('blockers: expected string array')
            if stage=='metadata' and v.get('status')=='READY FOR REVIEW':
                for k in ('title','description'):
                    if not isinstance(v.get(k),str) or not v[k].strip(): details.append(k+': missing or empty string')
            if stage=='body' and v.get('status')=='READY FOR REVIEW': details.append('body/evidence_log: check HTML, claims and integer source IDs')
    raise InvalidResponse('invalid '+stage+': '+('; '.join(dict.fromkeys(details)) or 'missing fields or ambiguous object'))
