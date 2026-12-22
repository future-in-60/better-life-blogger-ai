"""Stock-only planning. No registry, ledger or Ready writes."""
import json
from budget82 import identity, atomic
from source_first import institution
from supply823 import trail
from precision822 import signature
from urllib.parse import urlsplit


def fresh(item, pairs, rows, skip):
    """Only new providers, whole local instructions and untested claims."""
    from relevance823 import direct, linked_guidance
    from evidence818 import distinct
    from difflib import SequenceMatcher
    known={institution(r['url']) for r in rows}
    past=[(r['url'],r['excerpt']) for r in rows]+sorted(skip)
    blocked={signature(t) for _,t in past}
    for u,t in distinct(past+list(pairs)):
        if institution(u) in known or signature(t) in blocked:
            continue
        # A syndicated portal cannot establish the originating agency.
        if institution(u)=='foodsafety.gov':
            continue
        if any(SequenceMatcher(None,signature(t),old).ratio()>=.88 for old in blocked):
            continue
        lines=direct(item,[t])
        if lines is None:
            lines=linked_guidance(item,[t])
        if lines:
            yield u,t


def supplement(item,pages,report,memo,log):
    from targeted884 import restore, remaining, ranked
    from evidence818 import trusted
    from review822 import replacement_index
    from topic814 import INDEX, load
    from supply823 import third
    from supply819 import providers
    import budget82
    q=item['question']
    guide=item['guide']
    rows=[]
    locations=providers(q)
    from admission8234 import restoration,trace_pairs
    old={}
    cached=[]
    if locations:
        _,_,cached,records,_,old,seen,pending=restore(q,pages)
        rows=trusted(records,pages)
        unavailable=len(set(locations)-set(pages))
        loss=len(old.get('verified',[]))-len(rows)
        if unavailable:
            trail('restore',guide=guide,reason='provider_missing_or_filtered',pages=unavailable)
        trail('restore',guide=guide,verified=len(rows),missing=max(0,loss),
              reason='restore_loss' if loss>0 else 'checked')
    from integrity8243 import inspect
    inspect(item,pages,memo,rows,old,cached)
    report.update(restoration(q,pages,memo,rows,old))
    known={institution(r['url']) for r in rows}
    gap=len(rows)>=15 and len(known)<3 and sum(len(r['excerpt'].split()) for r in rows)>=180
    if gap:
        slots=remaining(q,protect=True)[1]
        if slots<(1 if pending else 2):
            reason='manuscript_budget' if budget82.stock_slots(budget82.read(),q)<(1 if pending else 2) else 'run_budget'
            trail('conversion',guide=guide,reason=reason)
            return pages,dict(report,blocked=reason)
        skip=seen|{(r['url'],r['excerpt']) for r in cached}
        def enough(live):
            pool=ranked(q,live,rows,skip,whole=True)
            return len(known|{institution(u) for u,t in list(pending.values())+pool})>=3
        if not enough(pages):
            from relevance823 import direct,linked_guidance
            from evidence818 import passages
            for u,p in pages.items():
                if institution(u) in known:
                    continue
                local=direct(item,passages(p))
                if local is None:
                    local=linked_guidance(item,passages(p))
                reason=('no_direct_guidance' if not local else
                        'previously_screened' if all((u,t) in seen for t in local) else
                        'duplicate_content' if not list(fresh(item,[(u,t) for t in local],rows,skip))
                        else 'ranking_or_institution_gap')
                trail('conversion_source',guide=guide,url_id=identity(u),reason=reason)
            index=replacement_index(load(INDEX),item['category'])
            pages,report=third(dict(item,_closing_orgs=known),pages,memo,log,index,known=known,ready=enough)
        from evidence818 import passages
        pool=ranked(q,pages,rows,skip,whole=True)
        trace_pairs(q,'supplement',pool)
        possible=len(known|{institution(u) for u,t in list(pending.values())+pool})>=3
        report.update(restoration(q,pages,memo,rows,old),independent=len(pool),
                      raw_leads=sum(1 for u,p in pages.items() if institution(u) not in known for _ in passages(p)),
                      supplement='audit_required' if possible else 'no_new_independent_guidance')
        trail('conversion',guide=guide,verified=len(rows),institutions=len(known),
              reason='audit_required' if possible else 'no_new_independent_guidance')
        if not possible:
            return pages,dict(report,blocked='independent_supply')
        # Count actual restored units separately from the retrieval estimate.
        return pages,dict(report,restored=len(rows))
    if report['hosts']==2 and report['potential']>=15:
        expanded,updated=third(item,pages,memo,log,replacement_index(load(INDEX),item['category']))
        updated.update(restoration(q,expanded,memo,rows,old))
        return expanded,updated
    return pages,report


def fingerprint(term,examples,pages):
    key=identity(' '.join(sorted(signature(term))))
    from intelligence8242 import canonical
    signals={identity(json.dumps([pages[i][1][0],signature(' '.join(canonical(t)))])) for i,t in examples}
    return key,signals


def rotate(term,profile,history):
    key,signals=profile
    # A fallback unigram can refer to the same instructions as a rejected
    # two-word group. A different task or condition must still be eligible.
    tokens=set(signature(term))
    relevant=[record for k,record in history.items()
              if k==key or (tokens and tokens<=set(record.get('terms',[])))]
    if signals and any(signals<=set(record['signals']) for record in relevant):
        trail('proposal_skip',group=identity(term)[:16],reason='unchanged_duplicate_intent')
        return False
    return True


def remember(groups,pages,ideas,decisions,path,fingerprints):
    from topic814 import load
    history=load(path)
    for term,examples in groups.items():
        if any(d.get('guide') and d.get('reason')=='discovered'
               and identity(term)[:16] in d.get('groups',[]) for d in decisions):
            continue
        for idea,d in zip(ideas,decisions):
            ids=idea.get('ids',[])
            if d['reason'] not in ('intent_overlap','existing_identity','prior_intent','core_overlap'):
                continue
            if not isinstance(ids,list) or len({pages[i][1][0] for i in ids if type(i) is int and i in examples})<3:
                continue
            key,signals=fingerprints[term]
            history[key]=dict(terms=signature(term),signals=sorted(signals),reason=d['reason'],guide=d.get('guide'))
            break
    atomic(path,dict(list(history.items())[-256:]))


def photo_pool(item,candidates):
    import photos
    from ready815 import ROOT
    from topic814 import load
    from feasibility85 import refresh_shortfall
    folder=ROOT/identity(item['question'])
    path=folder/'commons-hints.json'
    saved=load(path)
    old=saved.get('sources',[])
    denied=set(load(folder/'visual.json').get('rejected',[]))
    merged=refresh_shortfall(dict(item,photo_sources=list(dict.fromkeys(
        list(item.get('photo_sources',[]))+old))),candidates)
    sources=[]
    prior=saved.get('files',{})
    kept=[]
    for query,p in merged:
        m=photos.metadata(p)
        if m:
            source=m['source']
            if not urlsplit(source).query and not urlsplit(source).fragment:
                sources.append(source)
            if prior.get(source,{}).get('digest') in denied:
                trail('photo_refresh',guide=item['guide'],reason='previous_rejection')
                continue
        kept.append((query,p))
    if sources:
        hints=list(dict.fromkeys(sources+old))[:25]
        atomic(path,dict(sources=hints,files={s:prior[s] for s in hints if s in prior}))
    merged=kept
    trail('photo_merge',guide=item['guide'],prior=len(old),current=len(candidates),
          matched=len(set(old)&set(sources)),merged=len(merged))
    return merged,denied


def photo_receipt(item,checked):
    # Do not persist binary assets as approvals. Recheck live rights and bytes
    # every run; this receipt is diagnostic and can only exclude rejected files.
    import photos, hashlib
    from ready815 import ROOT
    from topic814 import load
    path=ROOT/identity(item['question'])/'commons-hints.json'
    saved=load(path)
    for _,p in checked:
        m=photos.metadata(p)
        if not m or m['source'] not in saved.get('sources',[]):
            continue
        data=photos.prechecked.get(m['url'])
        if not data:
            continue
        old=saved['files'].get(m['source'])
        new=dict(digest=hashlib.sha256(data).hexdigest(),
                 rights=identity(json.dumps([m['author'],m['license'],m['url']])))
        if old:
            reason=('file_changed' if old['digest']!=new['digest'] else
                    'rights_or_url_changed' if old['rights']!=new['rights'] else 'rechecked')
            trail('photo_receipt',guide=item['guide'],reason=reason)
        saved['files'][m['source']]=new
    if saved:
        atomic(path,saved)


def intake_order(items,categories):
    """Use dated hints only to order scarce bridge fetches, never for admission."""
    import time
    from sources81 import REGISTRY
    from topic814 import load
    from collections import defaultdict
    hints=defaultdict(set)
    providers=defaultdict(set)
    for record in load(REGISTRY).values():
        if record.get('excerpts') and 0<=time.time()-record['time']<7*86400:
            q=record['question']
            hints[q].update(map(signature,record['excerpts']))
            providers[q].add(institution(record['url']))
    def key(item):
        q=item['question']
        return not (len(hints[q])>=15 and len(providers[q])==2)
    ordered=[i for category in categories for i in items if i['category']==category]
    return sorted(ordered,key=key)
