"""Recover transport or explicitly pinned correction-interrupted, pre-draft AUTO writing stage."""
import hashlib
import time
import json
import os
from pathlib import Path

import budget82
import resume82


def retry_legacy(state, marker, history):
    # Only a pinned transport origin may follow the old pre-prose migration failure.
    from queue87 import ROOT,identity
    q=state['question']
    detail=ROOT/'last-hold84.json'
    if not detail.exists() or history.get('rounds') or history.get('recovery',0)>3:
        return False
    last=json.loads(detail.read_text())
    prior=json.loads(marker.read_text())
    return (prior.get('sources')==state.get('sources') and prior.get('run')
            and prior['run']==last.get('run',{}).get('run_id')
            and last.get('question')==q and last.get('stage')=='writing'
            and last.get('pause',{}).get('reason')=='HOLD missing metadata or changed source order'
            and not any(last.get(k) for k in ('review','error','blockers'))
            and not (ROOT/'legacy-recheck821'/identity(q)).exists())


def eligible(state,detail,*,pinned=False):
    from queue87 import ROOT,identity
    q=state.get('question')
    pause=detail.get('pause') or {}
    if not q or state.get('stage')!='writing' or state.get('draft') is not None:
        return False
    correction=(pinned and pause.get('kind')=='hold' and pause.get('operation')=='prose89'
                and (pause.get('reason')=='Unsupported corrected quantity'
                     or str(pause.get('reason')).startswith('Correction HOLD ')))
    server=(pause.get('kind')=='server' and pause.get('reason') in
            ('HTTP 503 paused without retry','HTTP 503 circuit open'))
    if (detail.get('question')!=q or detail.get('stage')!='writing' or
            not (correction or server) or pause.get('next_stage')!='writing'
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
    if correction:
        rounds=history.get('rounds',[])
        if len(rounds)!=1 or not rounds[0].startswith('quantity-'):
            return False
    return (0<history.get('total',0)<32 and history.get('recovery',12)<12 and
            (not (ROOT/'server810'/identity(q)).exists() or
             pinned and retry_legacy(state,ROOT/'server810'/identity(q),history)))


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
    from queue87 import ROOT
    from continuity821 import interrupted
    for state,detail in interrupted(ROOT,eligible):
        prepared=_prepare_one(existing,state,detail)
        if prepared:
            return prepared
    return None


def _prepare_one(existing,state,detail):
    from auto82 import duplicate,excluded,PRIOR
    from feasibility85 import shortlist
    from queue87 import approvals,ROOT
    from pipeline84 import held
    from targeted884 import restore,r,orgs,CheckpointConflict
    from photos import staged
    from source_first import institution
    q=state['question']
    if any(json.loads(p.read_text()).get('draft',{}).get('question')==q
           for p in (ROOT/'recovery86').glob('*/progress.json')):
        return None
    if duplicate(q,existing+approvals()+[dict(question=x) for x in PRIOR+excluded()+list(held()-{q})]):
        return None
    base=Path(__file__).parent
    tasks=json.loads((base/'tasks82.json').read_text())
    from topic814 import tasks as discovered
    tasks.extend(discovered())
    task=next((row for row in tasks if row['question']==q),None)
    from evidence818 import ROOT as ready,digest
    lease=ready/'ready'/(budget82.identity(q)+'.json')
    if lease.exists():
        doc=json.loads(lease.read_text())
        payload=doc['payload']
        if digest(payload)!=doc['sha256'] or payload['task']['question']!=q:
            return None
        task=dict(payload['task'],photo_sources=payload['task'].get('photo_sources') or list(payload['files'].values()))
    if not task:
        return None
    rules=resume82.policy(task)
    guides=json.loads((base/'guides82.json').read_text())
    options=shortlist([dict(task,urls=task.get('urls') or guides[task['guide']])],{},task['category'])
    if os.getenv('WRITING_RUN'):
        print('::notice::'+json.dumps(dict(transport_preflight=len(options))))
    if not options:
        return None
    item=options[0]
    if os.getenv('WRITING_RUN'):
        from runtime812 import POLICY
        POLICY['recovery_guide']=item.get('guide')
    try:
        pages,_,_,rows,*_=restore(q,item['live85'])
    except CheckpointConflict:
        return None
    if os.getenv('WRITING_RUN'):
        print('::notice::'+json.dumps(dict(transport_live=len(rows),orgs=len(orgs(rows)),
            words=sum(len(r['excerpt'].split()) for r in rows),same_sources=state['sources']==resume82.signature(rows),
            same_policy=state['policy']==hashlib.sha256(rules.encode()).hexdigest())))
    if not (len(orgs(rows))>=3 and r.sufficient(rows) and state['sources']==resume82.signature(rows)
            and state['policy']==hashlib.sha256(rules.encode()).hexdigest()):
        return None
    origin=json.loads(detail.read_text())['run']['run_id']
    snapshot=ROOT/'targeted884'/budget82.identity(q)/(origin+'-1.json')
    if lease.exists() and not snapshot.exists():
        return None
    if snapshot.exists():
        rows=ordered_evidence(snapshot,q,rows)
        if rows is None:
            return None
    budget82.bind(q,recovery=True)
    if os.getenv('WRITING_RUN'):
        from runtime812 import resume_outline
        indexed=[dict(row,id=i) for i,row in enumerate(r.dedupe(rows))]
        restored=resume_outline(q,indexed,rules)
    from supply8241 import PLAN,inspect
    from runtime812 import POLICY
    floor=None
    if os.getenv('WRITING_RUN') and POLICY.get('correction_key'):
        if not lease.exists():
            from resilience import ServicePaused
            raise ServicePaused('photo_cache_mismatch: missing ready lease')
        floor=inspect(item,indexed,rules,restored)
    if lease.exists():
        from ready815 import reserve,room
        if floor is None and room()<9:
            from continuity821 import decide
            decide(q,'WAIT_BUDGET',stage='writing')
            budget82._article.set(None)
            return None
        token=PLAN.set(floor)
        try:
            ready=reserve(item,rows)
        finally:
            PLAN.reset(token)
        if not ready:
            budget82._article.set(None)
            return None
    budget82.atomic(ROOT/'server810'/budget82.identity(q),dict(run=os.getenv('GITHUB_RUN_ID'),sources=state['sources']))
    staged.clear()
    staged.extend(item['candidates85'])
    attempt=dict(question=q,category=item['category'],intent=item['intent'],guide=item['guide'],
                 sufficient=True,approved_excerpts=len(rows),preflight=True,usable=item['usable'],
                 pictures=len(staged),reachable_institutions=len({institution(u) for u in pages}),
                 details=[dict(reused=len(rows))])
    return q,rows,[attempt]


def pinned(existing,run):
    from resilience import ServicePaused
    from supply8241 import report
    from runtime812 import POLICY
    POLICY.pop('correction_key',None)
    POLICY.pop('recovery_guide',None)
    try:
        return _pinned(existing,run)
    except (ServicePaused, budget82.QuotaStop, OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        reason=str(exc)
        codes=('photo_supply_insufficient','photo_visual_rejected','photo_budget_insufficient',
               'photo_license_invalid','photo_cache_mismatch','legacy_correction_cache_missing',
               'writing_checkpoint_mismatch','evidence_revalidation_failed','recovery_budget_insufficient',
               'mandatory_validation_budget_insufficient')
        code=next((c for c in codes if c in reason),'writing_checkpoint_mismatch')
        if isinstance(exc,budget82.QuotaStop) or 'Recovery budget' in reason:
            code='recovery_budget_insufficient'
        if getattr(exc,'code',None) in (429,503):
            code='provider_interrupted'
        tb=exc.__traceback__
        while tb.tb_next:
            tb=tb.tb_next
        report(POLICY.get('recovery_guide'),tb.tb_frame.f_code.co_name,failure=code,
               correction_cache=False if code=='legacy_correction_cache_missing' else None)
        if isinstance(exc,(ServicePaused,budget82.QuotaStop)):
            raise
        raise ServicePaused('writing_checkpoint_mismatch: malformed recovery data') from None


def _pinned(existing,run):
    """Use original writing state, but only the current ledger, registry and approvals."""
    from resilience import ServicePaused
    root=Path('source86')
    detail=root/'last-hold84.json'
    state=json.loads((root/'pending-auto.json').read_text())
    record=json.loads(detail.read_text())
    current_row=budget82.read().get('manuscripts',{}).get(budget82.identity(state['question']),{})
    if current_row.get('total',0)>=32 or current_row.get('recovery',0)>=12:
        raise ServicePaused('recovery_budget_insufficient: hard limit')
    if (record['run']['run_id']!=run or not 0<=time.time()-state['saved']<resume82.TTL
            or state['model']!=os.getenv('GEMINI_MODEL') or state.get('findings') or state.get('review')
            or not eligible(state,record,pinned=True)):
        raise ServicePaused('HOLD invalid writing origin or budget')
    key=budget82.identity(state['question'])
    if record['pause']['kind']=='hold':
        from blocks864 import require
        from checkpoint885 import fingerprint
        from repair887 import preflight
        section=budget82.read()['manuscripts'][key]['rounds'][0].removeprefix('quantity-')
        require(len(section)==64 and all(c in '0123456789abcdef' for c in section),'Invalid correction key')
        folder=Path('new89')/key
        matches=list((root/folder).glob('*/rejected-quantity-'+section+'.json'))
        require(len(matches)==1,'Missing or ambiguous rejected section')
        rejected=matches[0]
        current=Path('checkpoint')/rejected.relative_to(root)
        require(current.is_file() and current.read_bytes()==rejected.read_bytes(),'Changed rejected section')
        data=json.loads(rejected.read_text())
        require(data['digest']==fingerprint([section,data['part']]),'Invalid rejected digest')
        strategy=current.parent/'chunks812.json'
        require(strategy.is_file() and (rejected.parent/'chunks812.json').is_file()
                and strategy.read_bytes()==(rejected.parent/'chunks812.json').read_bytes(),
                'Missing or changed section plan')
        chunks=json.loads(strategy.read_text())
        pending=sum(not list(current.parent.glob(f'section-{i}-*.json')) for i in range(len(chunks)))
        require(1<=pending<=3,'Invalid pending section count')
        preflight(state['question'],dict(repair=1,sections=pending-1,audits=2,photos=3))
    snapshot=Path('targeted884')/key/(run+'-1.json')
    if not (root/snapshot).is_file() or not (Path('checkpoint')/snapshot).is_file():
        raise ServicePaused('HOLD missing original research snapshot')
    if (root/snapshot).read_bytes()!=(Path('checkpoint')/snapshot).read_bytes():
        raise ServicePaused('HOLD changed original research snapshot')
    if record['pause']['kind']=='hold':
        from runtime812 import POLICY
        POLICY['correction_key']=section
    print('::notice::'+json.dumps(dict(transport_origin=run,question=state['question'],
          manuscript=budget82.read()['manuscripts'][key])))
    prior=Path('checkpoint/server810')/key
    if prior.exists():
        budget82.atomic(Path('checkpoint/legacy-recheck821')/key,
                        dict(previous=json.loads(prior.read_text()),run=os.getenv('GITHUB_RUN_ID')))
    result=_prepare_one(existing,state,detail)
    if not result:
        raise ServicePaused('evidence_revalidation_failed: HOLD pinned writing revalidation failed')
    return result
