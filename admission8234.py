"""Run-local AUTO diagnostics. No approval or persistent budget authority."""
import json
import os
import time
from contextvars import ContextVar
from functools import wraps
from pathlib import Path

import budget82 as budget
from source_first import institution

_trace=ContextVar('stock_decisions',default=None)


def mark(q,reason=None,**fields):
    from integrity8243 import note
    note(q,reason or "screen",**fields)
    trace=_trace.get()
    if trace is None or q not in trace:
        return
    row=trace[q]
    if reason:
        row['decision']=reason
    row.update(fields)


def begin(item,report):
    trace=_trace.get()
    if trace is None:
        return
    from targeted884 import remaining
    q=item['question']
    if q in trace:
        return
    state=budget.read()
    run=os.getenv('GITHUB_RUN_ID','local')+'/'+os.getenv('GITHUB_RUN_ATTEMPT','1')
    total,research=state.get('runs',{}).get(run,[0,0])
    used=state.get('manuscripts',{}).get(budget.identity(q),{}).get('total',0)
    trace[q]=dict(category=item.get('category'),guide=item['guide'],question=q,preflight_hosts=report['hosts'],
                  potential=report['potential'],pictures=report['pictures'],files=report['usable'],
                  stored=report.get('stored'),restored=report.get('restored'),
                  verified_orgs=report.get('verified_orgs'),loss=report.get('loss',{}),
                  supplement=report.get('supplement'),raw_leads=report.get('raw_leads'),
                  independent=report.get('independent',0),manuscript_left=32-used,
                  run_left=22-total,research_left=12-research,slots=remaining(q,protect=True)[1],
                  possible=None,selected=False,planned=False,calls=[],charged=0,
                  past_photo_block=False,photo_recovered=False,
                  decision='choose:not_in_portfolio')


def track(fn):
    @wraps(fn)
    def wrapper(*args,**kw):
        if not kw.get('stock_only'):
            return fn(*args,**kw)
        import integrity8243 as audit
        import pipeline8244
        groups=pipeline8244.groups.set({})
        state=audit.audit.set({})
        token=_trace.set({})
        try:
            return fn(*args,**kw)
        finally:
            rows=list(_trace.get().values())
            _trace.reset(token)
            try:
                audit.finish(rows)
            finally:
                pipeline8244.groups.reset(groups)
                audit.audit.reset(state)
            budget.atomic(Path('output/stock-admission.json'),rows)
            # Emit last as well as an artifact: GitHub can truncate notices.
            from intelligence8242 import portfolio,summary
            portfolio(rows)
            for row in rows:
                summary('admission',**row)
                print('::notice::'+json.dumps(dict(stock_admission=row)))
    return wrapper


def finish(q,rows,ready,log):
    if not _trace.get() or q not in _trace.get():
        return
    import research
    calls=_trace.get()[q]['calls']
    if ready:
        reason='evidence818.enqueue:stored'
    elif research.sufficient(rows) and len({institution(r['url']) for r in rows})>=3:
        reason='evidence818.enqueue:gate_rejected'
    elif any(entry.get('reason')=='invalid batch response' for entry in log):
        reason='collect:invalid_response'
    elif not calls:
        reason='collect:no_admissible_batch'
    elif 'excerpts' not in calls:
        reason='collect:first_pass_rejected'
    else:
        reason='collect:audit_or_threshold'
    mark(q,reason,final=len(rows),final_orgs=len({institution(r['url']) for r in rows}))


def batch(q,stage,group,attempts):
    if not _trace.get() or q not in _trace.get():
        return
    row=_trace.get()[q]
    row['calls'].append(stage)
    row['charged']+=attempts
    trace_pairs(q,stage,group.values())


def trace_pairs(q,stage,pairs):
    if _trace.get() is None:
        return
    from supply823 import trail,digest
    from precision822 import signature
    for url,text in pairs:
        trail('conversion_passage',question_id=budget.identity(q),step=stage,
              institution=institution(url),url_id=budget.identity(url),
              excerpt=digest(text),normalized=digest(json.dumps(signature(text))))


def restoration(q,pages,memo,rows,old):
    """Classify observed losses; never infer deletion or expiry from a failed fetch."""
    from collections import Counter
    from sources81 import REGISTRY
    from topic814 import load
    import hashlib
    saved={(r['url'],r['excerpt']) for r in old.get('verified',[])}
    registry=load(REGISTRY)
    if not saved:
        saved={(r['url'],t) for r in registry.values() if r.get('question')==q
               for t in r.get('excerpts',[])}
    missing=saved-{(r['url'],r['excerpt']) for r in rows}
    causes=Counter()
    for u,t in missing:
        matches=[r for r in registry.values() if r.get('url')==u and r.get('question')==q and t in r['excerpts']]
        record=max(matches,key=lambda r:r.get('time',0),default={})
        if not record:
            why='registry_missing'
        elif not 0<=time.time()-record['time']<604800:
            why='expired_or_clock'
        elif u not in memo and u not in pages:
            why='not_refetched'
        elif u not in pages:
            why='filtered' if memo.get(u) else 'fetch_or_extraction'
        elif t not in pages[u]:
            why='excerpt_changed'
        elif record.get('binding',{}).get('page') not in (None,hashlib.sha256(pages[u].encode()).hexdigest()):
            why='changed_page_context_not_reused'
        else:
            why='integrity_policy_or_dedup'
        causes[why]+=1
    return dict(stored=len(saved),restored=len(rows),verified_orgs=len({institution(r['url']) for r in rows}),loss=dict(causes))
