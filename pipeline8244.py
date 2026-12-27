"""Run-local stock trace. No evidence, history or scheduling authority."""
from collections import Counter
from contextvars import ContextVar
from pathlib import Path
import hashlib
import json
import re

import budget82
from source_first import institution

groups=ContextVar('proposal_flow',default=None)


def group(**counts):
    state=groups.get()
    if state is not None:
        state.update(counts)


def observe(q,stage,pairs,pages,reason='pass'):
    from integrity8243 import audit
    run=audit.get()
    if run is None or q not in run:
        return
    row=run[q]
    flow=row.setdefault('_flow',{})
    docs=row.setdefault('_docs',{})
    from inventory820 import context
    from intelligence8242 import key
    for url,text in pairs:
        if url not in docs or docs[url]['body'] is not pages[url]:
            docs[url]=dict(body=pages[url],source=budget82.identity(url),org=institution(url),
                           page=hashlib.sha256(pages[url].encode()).hexdigest())
        doc=docs[url]
        excerpt=hashlib.sha256(text.encode()).hexdigest()
        uid=budget82.identity(doc['source']+doc['page']+excerpt)
        if uid not in flow:
            flow[uid]=dict(source=doc["source"],org=doc["org"],page=doc["page"],excerpt=excerpt,claim=key(text),context=context(pages[url],text),
                           stages={},visits=Counter())
        rec=flow[uid]
        rec['stages'][stage]=reason
        if reason=='interrupted':
            rec['submitted']=True
        else:
            rec['visits'][stage]+=1


def rank(q,pages,result,accepted,skip):
    from integrity8243 import audit
    if audit.get() is None:
        return
    from evidence818 import passages
    from research893 import overlaps
    from intelligence8242 import key
    verified={(r['url'],r['excerpt']) for r in accepted}
    approved={key(t) for _,t in verified}
    rejected={key(t) for _,t in skip}-approved
    prior=[' '.join(t.casefold().split()) for _,t in skip]
    selected=set(result)
    # The model never sees bodies rejected upstream. Record a separate
    # document funnel for these rather than attributing a model rejection.
    row=audit.get().get(q)
    if row is None:
        return
    row['providers_live']=sorted({institution(u) for u in pages})
    row['providers_verified']=sorted({institution(u) for u,_ in verified})
    for u,page in pages.items():
        for t in passages(page):
            if (u,t) in selected:
                reason='pass'
            elif key(t) in approved:
                reason='verified_duplicate'
            elif key(t) in rejected:
                reason='seen_duplicate'
            elif overlaps(t,prior):
                reason='near_duplicate'
            else:
                reason='rank_context_or_score'
            observe(q,'rank',[(u,t)],pages,reason)


def cut(q,stage,before,after,pages,reason):
    kept=set(after)
    observe(q,stage,kept,pages)
    observe(q,stage,set(before)-kept,pages,reason)


def photo(item):
    from continuity821 import photo_gap,photo_retry
    from integrity8243 import audit,note
    if audit.get() is None:
        return
    q=item['question']
    hold=photo_gap(q)
    # Only report eligibility for the existing, separate sealed refill path.
    from topic814 import load
    import ready815
    folder=ready815.ROOT/budget82.identity(q)
    rejected=load(folder/'visual.json').get('rejected',[])
    events=load(folder/'state.json').get('events',[])
    visual=any(e.get('stage815')=='VISUAL' and not e.get('passed') and e.get('batches',0)>=2 for e in events)
    eligible=hold and photo_retry(item)
    note(q,'photo_policy',photo=dict(hold=hold,retry=eligible,
         reason='visual_block' if visual else 'sealed_refill_required' if eligible else
                'protected_hold' if hold else 'past_shortage' if ready815.exhausted(q) else 'preflight',
         rejected=len(rejected),
         candidates=len(item.get('candidates85',[])),files=item.get('usable',0),
         queries=item.get('query_diversity',0)))


def verdict(q,stage,group,accepted,result,pages):
    from review822 import reasons
    failures=reasons(result)
    for k,pair in group.items():
        label='first' if stage=='source_check' else 'audit'
        outcome='pass' if k in accepted else label+'_'+failures.get(k,'rejected')
        observe(q,stage,[pair],pages,outcome)


def documents(item,candidates,memo,traces,pages):
    """Record only this collection's observations, never infer a live fetch from a cache."""
    from integrity8243 import audit
    from supply823 import access_state
    current=audit.get()
    q=item.get('question')
    if not current or q not in current:
        return
    docs=current[q].setdefault('_access',{})
    for u in dict.fromkeys(item['urls']+candidates):
        trace=traces.get(u,[])
        record={k:v for entry in trace for k,v in entry.items()}
        body=memo.get(u,'') if u in candidates else ''
        cache=('limit' if u not in candidates else 'memo' if u not in traces else
               'negative' if record.get('cached') else 'miss')
        state=access_state(body,record)
        outcome=state['outcome']
        if not re.fullmatch('[A-Za-z_]{1,36}',outcome):
            outcome='other'
        docs[budget82.identity(u)]=dict(org=institution(u),cache=cache,
            attempted=cache=='miss' and bool(trace or body),http=state['http'],
            outcome=outcome,extracted=bool(body),retained=u in pages)


def document_counts(docs,flow):
    counts={h:Counter(selected=0,direct=0,legacy=0,duplicates=0,submitted=0) for h in docs}
    for passage in flow.values():
        if passage['source'] not in counts:
            continue
        c=counts[passage['source']]
        stages=passage['stages']
        c['selected']+=stages.get('select')=='pass'
        c['direct']+=stages.get('direct')=='pass'
        c['legacy']+=stages.get('direct')=='legacy_score'
        c['duplicates']+=any('duplicate' in reason for reason in stages.values())
        c['submitted']+='source_check' in stages
    return {h:dict(doc,**counts[h]) for h,doc in docs.items()}


def save(rows):
    detail={}
    candidates=[]
    for row in rows:
        flow=row.pop('_flow',{})
        row.pop('_docs',None)
        docs=document_counts(row.pop('_access',{}),flow)
        if len(row['steps'])==1 and not flow and not docs:
            continue
        outcomes=Counter()
        stages={}
        for uid,rec in flow.items():
            trail=rec['stages']
            for stage,why in trail.items():
                totals=stages.setdefault(stage,Counter())
                totals['inputs']+=max(1,rec['visits'][stage])
                totals['unique']+=1
                totals['pass' if why=='pass' else 'excluded']+=1
                if 'duplicate' in why:
                    totals['duplicates']+=1
            step=next((s for s in ('registered','excerpts','source_check','trial','trial_window','novelty_gate','direct','capacity',
                                    'potential','novel','provider','institution','select','rank') if s in trail),None)
            why=trail.get(step,'unknown')
            if why=='pass' and step=='registered':
                why='verified'
            elif why=='pass':
                why=row['decision'] if not row['ready'] else 'outside_selected_batch'
            rec['result']=why
            outcomes[why]+=1
        detail[row.get('question_id',row.get('guide'))]=flow
        summary={k:row.get(k) for k in ('guide','question_id','category','stored','restored','causes',
            'decision','mode','ready','photo','slots','providers_live','providers_verified','estimated',
            'verified_orgs','fresh','fresh_orgs','signal_count','selected','files','pictures','prior',
            'trial_complete','pending','pool','charged','manuscript_left','stalled','low_yield',
            'unspent','required_fresh','possible','planned','preflight_hosts','potential')}
        summary['eligible']=row.get('preflight_hosts') is not None
        summary['documents']=docs
        summary['unique_direct']=len({r['claim'] for r in flow.values() if r['stages'].get('select')=='pass'})
        summary['independent_orgs']=len({r['org'] for r in flow.values()
            if r['stages'].get('novelty_gate')=='pass' or r['stages'].get('novel')=='pass'})
        summary.update(stages=stages,outcomes=outcomes,
            unique=len(flow),claims=len({r['claim'] for r in flow.values()}),
            delivered=stages.get('source_check',{}).get('unique',0),
            registered=stages.get('registered',{}).get('pass',0),
            unknown=outcomes['unknown'])
        candidates.append(summary)
    counts=dict(evaluated=0,linked=0,reused=0,requests=0,proposed=0,registered=0)
    counts.update(groups.get() or {})
    budget82.atomic(Path('output/pipeline8244.json'),
                    dict(total=len(rows),groups=counts,candidates=candidates,passages=detail))


def priority(row):
    return (bool(row.get('eligible')), bool(row.get('selected')), bool(row.get('ready')),
            row.get('restored') or 0, row.get('unique_direct') or 0)


def public_decision(row):
    # Never include the question, raw URLs, provider responses or free-form messages.
    def code(value):
        return value if isinstance(value,str) and re.fullmatch('[a-zA-Z0-9_.:-]{1,80}',value) else 'unknown'
    prior=row.get('prior') or {}
    result={k:row.get(k) for k in ('eligible','restored','verified_orgs','unique_direct',
        'signal_count','pool','fresh','fresh_orgs','trial_complete','pending','estimated','slots',
        'unspent','required_fresh','possible','planned','preflight_hosts','potential',
        'manuscript_left','stalled','low_yield','pictures','files','selected','delivered','charged','registered','ready')}
    result.update(id=code(row.get('guide')),decision=code(row.get('decision')),
                  prior={k:prior.get(k) for k in ('completed','audited','verified')})
    return result


def notices(data):
    from intelligence8242 import summary
    rows=sorted(data['candidates'],key=priority,reverse=True)
    shown=rows[:24]
    def documents(row):
        docs=[(h[:16],doc) for h,doc in row.get('documents',{}).items()
              if re.fullmatch(r'[a-z0-9-]+\.edu',doc['org'])]
        return sorted(docs,key=lambda pair:tuple(pair[1].get(k) or 0 for k in
                      ('submitted','direct','selected','retained','extracted','attempted')),reverse=True)
    def emit(payload):
        print('::notice::'+json.dumps(payload,separators=(',',':')))
    eligible=[public_decision(r) for r in rows if r.get('eligible')]
    visible=sum(min(6,len(documents(r))) for r in shown)
    stats=dict(group8243=data['groups'],candidates=data['total'],assessed=len(rows),
               ready=sum(bool(r['ready']) for r in rows),eligible_candidates=len(eligible),
               omitted_candidates=data['total']-len(shown),
               omitted_documents=sum(len(documents(r)) for r in rows)-visible)
    emit(stats)
    summary('coverage82410',**stats)
    for decision in eligible:
        summary('eligible82410',**decision)
    for i in range(0,len(eligible),3):
        emit(dict(eligible82410=eligible[i:i+3]))
    compact=[]
    for r in shown:
        stages=r['stages']
        decision=public_decision(r)
        compact.append(dict(id=decision['id'],decision=decision['decision'],
            saved=r['stored'],restored=r['restored'],loss=r['causes'],unique=r['unique'],
            direct=r['unique_direct'],orgs=r['independent_orgs'],
            independent=stages.get('provider',{}).get('pass'),
            sent=r['delivered'],added=r['registered'],unknown=r['unknown'],
            outcomes=r['outcomes'],photo=r['photo'],ready=r['ready']))
    for i in range(0,len(compact),4):
        emit(dict(flow8244=compact[i:i+4]))
    for r in shown:
        docs=documents(r)
        if docs:
            emit(dict(id=public_decision(r)['id'],university8249=docs[:6],
                      omitted_documents=max(0,len(docs)-6)))
