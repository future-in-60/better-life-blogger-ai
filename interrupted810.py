"""Recover only a transport-interrupted, pre-draft AUTO writing stage."""
import json
import os
from pathlib import Path

import budget82
import resume82


def eligible(state,detail):
    from queue87 import ROOT,identity
    q=state.get('question')
    pause=detail.get('pause') or {}
    if not q or state.get('stage')!='writing' or state.get('draft') is not None:
        return False
    if (detail.get('question')!=q or detail.get('stage')!='writing' or
            pause.get('kind')!='server' or pause.get('next_stage')!='writing'
            or pause.get('reason') not in ('HTTP 503 paused without retry','HTTP 503 circuit open')
            or any(detail.get(k) for k in ('review','blockers','error'))):
        return False
    origin=detail.get('run',{}).get('run_id')
    if not isinstance(origin,str) or not origin.isdecimal():
        return False
    marker=ROOT/'queue87'/identity(q)/(origin+'.json')
    if not marker.exists():
        return False
    row=json.loads(marker.read_text())
    if row.get('stage')!='writing' or row.get('question')!=q or row.get('reason')!=pause['reason']:
        return False
    ledger=budget82.read()
    budget82.check_service(ledger,budget82.PRIMARY)
    history=ledger.get('manuscripts',{}).get(identity(q),{})
    return (0<history.get('total',0)<32 and history.get('recovery',12)<12 and
            not (ROOT/'server810'/identity(q)).exists())


def ordered_evidence(snapshot,question,live):
    # Registry iteration follows page order, but source IDs follow acceptance order.
    from audit895 import digest
    record=json.loads(snapshot.read_text())
    rows=record['verified']
    if (record.get('question')!=question or record.get('verified_sha256')!=digest(rows)
            or resume82.signature(rows)!=resume82.signature(live)):
        return None
    return rows


def prepare(existing):
    from auto82 import duplicate,excluded,PRIOR
    from feasibility85 import shortlist
    from queue87 import approvals,ROOT
    from pipeline84 import held
    from targeted884 import restore,r,orgs,CheckpointConflict
    from photos import staged
    from source_first import institution
    state=resume82.load()
    detail=ROOT/'last-hold84.json'
    if not state or not detail.exists() or not eligible(state,json.loads(detail.read_text())):
        return None
    q=state['question']
    if duplicate(q,existing+approvals()+[dict(question=x) for x in PRIOR+excluded()+list(held())]):
        return None
    base=Path(__file__).parent
    tasks=json.loads((base/'tasks82.json').read_text())
    from topic814 import tasks as discovered
    tasks.extend(discovered())
    task=next((row for row in tasks if row['question']==q),None)
    if not task:
        return None
    rules=resume82.policy(task)
    guides=json.loads((base/'guides82.json').read_text())
    options=shortlist([dict(task,urls=task.get('urls') or guides[task['guide']])],{},task['category'])
    if not options:
        return None
    item=options[0]
    try:
        pages,_,_,rows,*_=restore(q,item['live85'])
    except CheckpointConflict:
        return None
    if not (len(orgs(rows))>=3 and r.sufficient(rows) and resume82.matching(q,rows,rules)):
        return None
    origin=json.loads(detail.read_text())['run']['run_id']
    snapshot=ROOT/'targeted884'/budget82.identity(q)/(origin+'-1.json')
    if snapshot.exists():
        rows=ordered_evidence(snapshot,q,rows)
        if rows is None:
            return None
    budget82.bind(q,recovery=True)
    budget82.atomic(ROOT/'server810'/budget82.identity(q),dict(run=os.getenv('GITHUB_RUN_ID'),sources=state['sources']))
    staged.clear()
    staged.extend(item['candidates85'])
    attempt=dict(question=q,category=item['category'],intent=item['intent'],guide=item['guide'],
                 sufficient=True,approved_excerpts=len(rows),preflight=True,usable=item['usable'],
                 pictures=len(staged),reachable_institutions=len({institution(u) for u in pages}),
                 details=[dict(reused=len(rows))])
    return q,rows,[attempt]
