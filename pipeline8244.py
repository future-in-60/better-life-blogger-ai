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


def save(rows):
    detail={}
    candidates=[]
    for row in rows:
        flow=row.pop('_flow',{})
        row.pop('_docs',None)
        if len(row['steps'])==1 and not flow:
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
            step=next((s for s in ('registered','excerpts','source_check','trial','novelty_gate','direct',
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
            'decision','mode','ready','photo','slots','providers_live','providers_verified','estimated')}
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


def notices(data):
    rows=data['candidates']
    print('::notice::'+json.dumps(dict(group8243=data['groups'],candidates=data['total'],
        assessed=len(rows),ready=sum(bool(r['ready']) for r in rows))))
    # Pack multiple candidates per annotation. Only fixed codes and counters.
    compact=[]
    for r in rows:
        stages=r['stages']
        compact.append(dict(id=re.sub('[^a-zA-Z0-9_-]','_',str(r['guide']))[:40],
            saved=r['stored'],restored=r['restored'],loss=r['causes'],unique=r['unique'],
            direct=r['unique_direct'],orgs=r['independent_orgs'],
            independent=stages.get('provider',{}).get('pass'),
            sent=r['delivered'],added=r['registered'],unknown=r['unknown'],
            outcomes=r['outcomes'],photo=r['photo'],ready=r['ready']))
    for i in range(0,min(24,len(compact)),4):
        print('::notice::'+json.dumps(dict(flow8244=compact[i:i+4]),separators=(',',':')))
