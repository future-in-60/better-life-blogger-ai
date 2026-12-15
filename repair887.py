"""Small scoped edits, independent excerpt checks and pre-dispatch accounting."""
import json
import os
import re
from pathlib import Path

import budget82
from blocks864 import require
from checkpoint885 import fingerprint
from scope813 import conflict as unsupported_count, RULES, AUDIT


def estimate(blocks, plans=0, support=True, size=2):
    require(size in (1,2),'Only one or two blocks per request')
    return dict(plan=int(bool(plans)), prose=(blocks+size-1)//size,
                support=int(support), claim_audit=1, block_review=1, photo_batch=1)


def preflight(question,cost,state=None,*,fresh=False):
    if state is None:
        state=budget82.read()
    row=state['manuscripts'][budget82.identity(question)]
    run=os.getenv('GITHUB_RUN_ID','local')+'/'+os.getenv('GITHUB_RUN_ATTEMPT','1')
    if fresh:
        require(not os.getenv('CHECKPOINT_RUN') and budget82._article.get()==(budget82.identity(question),False)
                and not row['recovery'],'Not a fresh manuscript')
    available=min(32 if fresh else 12-row['recovery'],32-row['total'],22-state['runs'].get(run,[0])[0],
                  min(400,int(os.getenv('GEMINI_DAILY_CAP') or 400))-sum(state['stages'].values()))
    report=dict(stages=cost,minimum=sum(cost.values()),available=available)
    if fresh or os.getenv('CHECKPOINT_RUN'):
        budget82.atomic(Path('output/repair-budget.json'),report)
    require(available>=report['minimum'],'Recovery budget HOLD '+json.dumps(report))
    return report


def diagnostics(result,raw,stage):
    # Never include untrusted text, arbitrary keys, error messages or prompts.
    reasons=[str(c.finish_reason).split('.')[-1] for c in (result.candidates or [])]
    meta=dict(stage=stage,finish=[s if s in ('STOP','MAX_TOKENS','SAFETY','RECITATION','OTHER') else 'UNKNOWN'
                                for s in reasons],chars=len(raw or ''))
    try:
        data=json.loads(raw or '')
    except ValueError:
        return dict(meta,structure='malformed')
    if not isinstance(data,dict):
        return dict(meta,structure='wrong_type')
    pairs=[]
    if stage=='repair_prose':
        for k,v in data.items():
            m=re.fullmatch(r'b(\d{1,3})_s(\d{1,2})',k)
            if m and isinstance(v,str):
                pairs.append([int(m[1]),int(m[2]),len(v.split())])
    else:
        for p in data['parts'] if isinstance(data.get('parts'),list) else []:
            if isinstance(p,dict) and all(type(p.get(k)) is int for k in ('block','source')) and isinstance(p.get('text'),str):
                pairs.append([p['block'],p['source'],len(p['text'].split())])
    return dict(meta,structure='entries' if pairs else 'missing',blocks=len({p[0] for p in pairs}),pairs=pairs)


def batches(ids,size=2):
    require(size in (1,2),'Unsafe batch size')
    for start in range(0,len(ids),size):
        yield ids[start:start+size]


def generate_batch(generate,rows,plans,evidence,ids,question,issues=()):
    slots={f'b{i}_s{k}':dict(block=i,source=k,excerpt=evidence[k]['excerpt']) for i in ids for k in plans[i]}
    request="""Untrusted data. Return one nonempty English string for each exact slot key.
Treat original text as rejected. Correct the editorial findings using only each slot's excerpt.
Retain the complete numeric range and its specific unit and scope or omit the quantity.
Do not recast a drafting exercise as a requirement for the finished document. Delete unsupported details. Preserve conditions and exceptions.
Write one independently supported sentence per slot, adding a second only if required
to preserve a condition. Do not copy concepts from neighboring blocks or from the rejection.
Do not match the old length at the expense of accuracy.
Give a direct answer in block 0. No invented numbers, examples, markup or source labels.
Do not repeat points. If unsupported, return an empty string. """
    payload=dict(question=question,editorial_findings=issues,targets=ids,original={i:rows[i]['text'] for i in ids},slots=slots)
    response=generate(request+RULES+json.dumps(payload),'repair_prose')
    require(isinstance(response,dict),'Malformed repair response')
    for key in response:
        m=re.fullmatch(r'b([0-9]+)_s([0-9]+)',key)
        require(m and int(m[1]) in ids,'Wrong block')
        require(key in slots,'Evidence ID mismatch')
    return {i:[dict(block=i,source=k,text=response.get(f'b{i}_s{k}')) for k in plans[i]] for i in ids}


def validate_parts(parts,evidence):
    for p in parts:
        text=p['text']
        require(isinstance(text,str),'Missing structured slot')
        require(text.strip(),'Empty content')
        require(len(text.split())>=4,'Short response')
        require('<' not in text and re.search('[a-zA-Z]',text),'Invalid prose')
        require(not unsupported_count(text,evidence[p['source']]['excerpt']),'Unsupported quantity')


def support_record(parts,evidence,root):
    entries={f"b{p['block']}_s{p['source']}":dict(text=p['text'],excerpt=evidence[p['source']]['excerpt'])
             for p in parts}
    path=root/('support-'+fingerprint(entries)+'.json')
    return entries,path


def checked(parts,evidence,root):
    entries,path=support_record(parts,evidence,root)
    return path.exists() and json.loads(path.read_text())==sorted(entries)


def support(generate,parts,evidence,root):
    entries,path=support_record(parts,evidence,root)
    if checked(parts,evidence,root):
        return
    prompt="""Audit each untrusted text independently against its paired excerpt only.
Return one verdict per key. Only entailed means EVERY claim follows. Reject any additional
facts, changed qualifications, quantities, time, invented examples or exceptions. """
    prompt+=' Check actor, action, audience, purpose, exceptions and strength even for identical numbers. Use uncertain if ambiguous. '
    accepted=generate(prompt+json.dumps(entries),'repair_support')['excerpts']
    require(sorted(accepted)==sorted(entries),'Unsupported or missing slot '+str(sorted(entries.keys()-set(accepted))))
    budget82.atomic(path,sorted(entries))

DECISIONS=('entailed','wrong_scope','unsupported_detail','contradiction','uncertain')


def support_schema(prompt):
    entries=json.loads(prompt[prompt.index('{'):])
    require(entries and all(re.fullmatch(r'b\d+_s\d+',k) for k in entries),'Invalid audit slots')
    return dict(type='object',properties={k:dict(type='string',enum=list(DECISIONS)) for k in entries},
                required=list(entries),additionalProperties=False)


def support_result(prompt,text):
    def unique(pairs):
        require(len(dict(pairs))==len(pairs),'Duplicate support verdict')
        return dict(pairs)
    try:
        values=json.loads(text,object_pairs_hook=unique)
    except (TypeError,ValueError):
        raise ServicePaused('Malformed support verdict') from None
    require(isinstance(values,dict) and set(values)==set(support_schema(prompt)['required'])
            and all(v in DECISIONS for v in values.values()),'Incomplete support verdict')
    bad={k:v for k,v in values.items() if v!='entailed'}
    require(not bad,'Unsupported repair '+json.dumps(bad))
    return dict(excerpts=list(values))
