"""Stock-only observations. Never used as proof of evidence or approval."""
from collections import Counter
from contextvars import ContextVar
from pathlib import Path
import hashlib
import json
import os
import re
import time

import budget82 as budget
from source_first import institution

audit=ContextVar('stock_audit',default=None)


def note(q,step,**fields):
    current=audit.get()
    if current is None:
        return
    row=current.setdefault(q,dict(steps=[],calls=[],tier='C',decision='choose:unassessed'))
    row['steps'].append(step)
    row.update(fields)


def discover(item):
    if audit.get() is None:
        return
    from targeted884 import remaining
    q=item['question']
    state=budget.read()
    used=state.get('manuscripts',{}).get(budget.identity(q),{}).get('total',0)
    note(q,'shortlist',manuscript_left=32-used,guide=item.get('guide'),category=item.get('category'),
         slots=remaining(q,protect=True)[1],question_id=budget.identity(q))


def inspect(item,pages,memo,rows,old,cached,conflict=None):
    if audit.get() is None:
        return
    from topic814 import load
    from sources81 import REGISTRY
    from targeted884 import ROOT
    import audit895
    q=item['question']
    base=ROOT/budget.identity(q)
    path=base/'revalidation.json'
    if not path.exists():
        path=base/'current.json'
    saved=load(path) if path.exists() else old
    registry=load(REGISTRY)
    expected={(r['url'],r['excerpt']) for r in saved.get('verified',[])}
    if not expected:
        expected={(r['url'],t) for r in registry.values() if r.get('question')==q
                  for t in r.get('excerpts',[])}
    actual={(r['url'],r['excerpt']) for r in rows}
    matched={(r['url'],r['excerpt']) for r in cached}
    from supply823 import access_state
    import research
    cache=research.cache_load() if expected-actual else {}
    def classify(u,t):
        if conflict:
            return conflict
        if saved.get('question',q)!=q:
            return 'candidate_identity_mismatch'
        records=[r for r in registry.values() if r.get('url')==u and t in r.get('excerpts',[])]
        record=max((r for r in records if r.get('question')==q),key=lambda r:r.get('time',0),default=None)
        if record is None:
            return 'candidate_identity_mismatch' if records else 'checkpoint_missing'
        if not isinstance(record.get('time'),(float,int)):
            return 'schema_mismatch'
        if not 0<=time.time()-record['time']<604800:
            return 'evidence_expired'
        bound=record.get('binding')
        if bound and record.get('seal')!=audit895.digest([q,u,bound]):
            return 'hash_mismatch'
        page=pages.get(u) or memo.get(u)
        if not page:
            if u in memo:
                outcome=access_state('',cache.get(u,{}))['outcome']
                if outcome in ('restricted','ConnectTimeout','ReadTimeout','ConnectionError','http_error','temporary_service'):
                    return 'source_unreachable'
                if outcome!='missing':
                    return 'unknown_restore_loss'
            return 'source_missing'
        if t not in page:
            return 'source_changed'
        if (u,t) in matched:
            from evidence818 import distinct
            if any(t==other or len(list(distinct([(u,t),(url,other)])))==1 for url,other in actual):
                return 'duplicate_evidence'
            return 'filter_conflict' if page.count(t)!=1 else 'unknown_restore_loss'
        if bound and bound.get('page')!=hashlib.sha256(page.encode()).hexdigest():
            return 'source_changed'
        if u not in pages:
            return 'filter_conflict'
        return 'unknown_restore_loss'
    losses=[dict(source=budget.identity(u),excerpt=budget.identity(t),reason=classify(u,t),
                 access=access_state(pages.get(u) or memo.get(u),cache.get(u,{})))
            for u,t in sorted(expected-actual)]
    note(q,'restore',conflict=conflict,checkpoint=path.name if path.exists() else None,
         stored=len(expected),restored=len(actual),verified_orgs=len({institution(u) for u,t in actual}),
         losses=losses,causes=dict(Counter(x['reason'] for x in losses)))


def preflight(item,report,reason):
    note(item['question'],'preflight',decision='shortlist:'+reason,
         **{k:report.get(k) for k in ('hosts','potential','pictures','usable','independent','supplement')})


def finish(decisions):
    current=audit.get()
    for decision in decisions:
        q=decision['question']
        note(q,'admission',**{k:v for k,v in decision.items() if k not in
             ('question','loss','stored','provider_results','prior')})
    for row in current.values():
        reason=row['decision']
        row['ready']=reason=='evidence818.enqueue:stored'
        row['reentry']=next((v for k,v in [('photo','valid_photos'),('budget','available_budget'),
            ('checkpoint','valid_checkpoint'),('independent','new_independent_guidance'),
            ('institution','new_independent_guidance'),('hold','hold_policy'),
            ('spent','material_change')] if k in reason),None if row['ready'] else 'reassess_supply')
    from pipeline8244 import save
    save(list(current.values()))
    budget.atomic(Path('output/integrity8243.json'),list(current.values()))


def group_notice(term,guide,state):
    if audit.get() is not None:
        print('::notice::'+json.dumps(dict(group8243=budget.identity(term)[:16],
            linked=guide if re.fullmatch('[a-zA-Z0-9_-]{1,45}',guide) else 'existing',
            decision='reuse' if state else 'skip_existing',question_request=False)))


def notices(rows):
    # Fixed fields, bounded strings. No prompts, raw URLs or model replies.
    def safe(s):
        return re.sub('[^a-zA-Z0-9_.:-]','_',str(s))[:60]
    def priority(r):
        return (not bool(r.get('losses') or r.get('calls')),not bool(r.get('restored')),len(r['steps'])==1)
    for r in sorted(rows,key=priority)[:24]:
        print('::notice::'+json.dumps(dict(audit8243=safe(r.get('guide')),
            restored=r.get('restored'),lost=len(r.get('losses',[])),causes=r.get('causes',{}),
            orgs=r.get('verified_orgs'),new_orgs=r.get('new_orgs'),direct=r.get('direct_count'),
            excluded=sum(r.get('screen_excluded',{}).values()),tier=r.get('tier'),
            reason=safe(r['decision']),requests=r.get('charged',0),ready=r['ready'])))


def retained_lines(q,url,page):
    """Recognize only registry-bound live passages. Final restore still validates the checkpoint."""
    import inventory820
    import sources81
    from topic814 import load
    from evidence818 import passages
    model=os.getenv('GEMINI_MODEL','default')
    key,texts=sources81.lookup(q,url,page,model)
    if not texts:
        registry=load(sources81.REGISTRY)
        if key not in registry:
            for record in sorted(registry.values(),key=lambda r:-r.get('time',0)):
                if record.get('url')==url:
                    texts=inventory820.unchanged(record,q,url,page,model)
                    if texts:
                        break
    return [t for t in passages(page) if t in texts]
