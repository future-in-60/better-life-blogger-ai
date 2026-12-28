"""Public pages -> independent passage clusters -> provisional reader tasks.

Catalogue labels and local scores are search hints only. The only evidence
accepted at the writing boundary comes from the existing two-pass verifier.
"""
from collections import Counter, defaultdict
import hashlib
import json
import os
import re
import time
from pathlib import Path

import research
from budget82 import atomic, identity
from evidence_gate import eligible
from research893 import practical
from source_first import institution

ROOT = Path('checkpoint/evidence818')
CATALOG = Path(__file__).with_name('catalog818.json')
BOILER = re.compile(r'cookie settings|subscribe to|site map|all rights reserved|'
                    r'back to top|click here|skip navigation|related articles', re.I)


def passages(page):
    # Preserve the complete original paragraph, including trailing exceptions.
    for line in dict.fromkeys(t.strip() for t in page.splitlines()):
        if len(line)<=2400 and eligible(line) and not BOILER.search(line):
            yield line


def distinct(entries):
    """Reject mirrors and simple reordering before the two semantic checks."""
    seen=[]
    for url,text in entries:
        key=frozenset(re.findall(r"[a-z0-9']+",text.casefold()))
        if not key or any(len(key & old)>=.88*len(key | old) for old in seen):
            continue
        seen.append(key)
        yield url,text


def cluster(subject,row,pages):
    stems={w[:5] for w in row['terms']}
    hits=defaultdict(list)
    anchors={w[:5] for w in re.findall('[a-z]{4,}',subject)} | {row['terms'][0][:5]}
    support=defaultdict(set)
    from inventory820 import profiles
    from supply823 import article
    documents={u:p for u,p in pages.items() if isinstance(p,str) and article(u)}
    groups,tags=profiles(subject,documents,row['terms'])
    for url,lines in groups.items():
        for line in lines:
            tokens={w[:5] for w in re.findall('[a-z]{4,}',line.lower())}
            hits[url].append((line,tokens))
    hits={u:lines for u,lines in hits.items() if any(anchors & tokens for _,tokens in lines)}
    owners=Counter()
    urls=[]
    # A matching heading or a solitary incidental sentence is insufficient.
    pairs=((u,t) for u,lines in hits.items() if len(lines)>=2 for t,_ in lines)
    warnings=set()
    for u,text in distinct(pairs):
        org=institution(u)
        if re.search(r'\b(?:avoid|never|instead|unless|except)\b',text,re.I):
            warnings.add(org)
        owners[org]+=1
        if u not in urls:
            urls.append(u)
        for term in stems & {w[:5] for w in re.findall('[a-z]{4,}',text.lower())}:
            support[term].add(org)
    shared=[w for w in row['terms'] if len(support[w[:5]])>=3]
    report=dict(subject=subject,category=row['category'],potential_by_org=dict(owners),
                urls=urls,shared=shared,information_types=dict(tags))
    if sum(owners.values())<15 or sum(n>=2 for n in owners.values())<3 or len(shared)<2:
        return report,None
    # Only propose a caution angle when several institutions discuss limits.
    q=(f"How can you {row['action']}?" if 'action' in row else
       f'What should you avoid when {subject}?' if len(warnings)>=3 and tags['caution']>=15
       else f'What matters when {subject}?')
    return report,dict(question=q,guide='supply'+identity(q)[:16],category=row['category'],
                       urls=research.diverse(urls)[:16],terms85=shared,photos85=row['photos'],
                       intent=q,origin='passages818')


def supply(categories,memo,prior,*,inventory_run=False):
    from topic814 import related,load
    from auto82 import PRIOR,excluded
    from concurrent.futures import ThreadPoolExecutor
    index=json.loads(CATALOG.read_text())
    ages=load(ROOT/'access.json')
    avoid=prior+[dict(question=q) for q in PRIOR+excluded()]
    # Rotate one family per category per run. Reuse HTTP results in the
    # same process, never assume yesterday's transport success still holds.
    receipt=ROOT/'catalog-check.json'
    previous=load(receipt)
    full=inventory_run and previous.get('catalog')!=digest(index)
    chosen=[]
    for category in categories:
        families=[(s,r) for s,r in index.items() if r['category']==category]
        if full:
            chosen.extend(families)
        elif families:
            chosen.append(min(families,key=lambda pair:max(
                (ages.get(u,{}).get('at',0) for u in pair[1]['urls']),default=0)))
    urls=list(dict.fromkeys(u for _,r in chosen for u in r['urls'] if research.allowed(u)))
    from intelligence8242 import due
    deferred={u for u in urls if inventory_run and u not in memo and not due(ages.get(u,{}),time.time())}
    missing=[u for u in urls if u not in memo and u not in deferred]
    with ThreadPoolExecutor(max_workers=4) as workers:
        memo.update(zip(missing,workers.map(research.fetch,missing)))
    extra=[]
    if inventory_run:
        from itertools import islice
        for subject,row in sorted(chosen,key=lambda pair:pair[1]['category'] not in ('Relationships','Lifestyle')):
            if len(extra)>=6:
                continue
            report,task=cluster(subject,row,memo)
            if task:
                continue
            for url in islice(alternatives(row,report,memo,ages),min(3,6-len(extra))):
                memo[url]=research.fetch(url)
                extra.append(url)
    records=research.cache_load()
    checked_at=time.time()
    for u in urls+extra:
        if u in deferred and u not in memo:
            continue
        record=records.get(u,{})
        from supply823 import reason
        ages[u]=dict(failures=0 if memo[u] else ages.get(u,{}).get('failures',0)+1,outcome=transport(memo[u],record),diagnosis=reason(memo[u],record),
                     http=record.get('http'),structure_changed=record.get('structure_changed'),redirects=record.get('redirects',0),at=checked_at,institution=institution(u),accessible=bool(memo[u]),
                     intact_passages=len(list(passages(memo[u]))))
    atomic(ROOT/'access.json',ages)
    tasks=[]
    results={}
    reports=[]
    for subject,row in chosen:
        report,task=cluster(subject,row,memo)
        reports.append(report)
        if task:
            report['duplicate']=related(task['question'],avoid+tasks)
            if not report['duplicate']:
                tasks.append(task)
        results[subject]=dict(category=row['category'],checked=sum(u not in deferred for u in row['urls']),
            accessible=sum(bool(memo.get(u)) for u in row['urls']),
            relevant=len(set(row['urls']) & set(report['urls'])),
            proposed=bool(task),novel=bool(task and not report['duplicate']))
        atomic(ROOT/'supply'/(identity(subject)+'.json'),report)
    if inventory_run:
        summary=dict(catalog=digest(index),full=full,deferred=len(deferred),checked=len(urls)-len(deferred),
                     accessible=sum(bool(memo.get(u)) for u in urls),families=results,
                     outcomes=dict(Counter(ages[u]['outcome'] for u in urls if u not in deferred)),
                     latest_known=dict(Counter(ages.get(u,{}).get('diagnosis','not_observed')
                         for u in {u for row in index.values() for u in row['urls']})),
                     replacements=dict(checked=len(extra),accessible=sum(bool(memo[u]) for u in extra),
                         relevant=sum(any(u in report['urls'] for report in reports) for u in extra)))
        atomic(Path('output/catalog818.json'),dict(summary,urls={u:ages[u] for u in urls+extra}))
        print('::notice::'+json.dumps(dict(catalog818=summary)))
        if full and summary['accessible'] and len(chosen)==len(index):
            atomic(receipt,summary)
    import review822, supply819
    stats=supply819.history()
    def conversion(task):
        owners={institution(u) for u in task['urls']}
        rates=sorted((review822.expected(stats,o) for o in owners),reverse=True)
        return sum(rates[:3])/3
    return sorted(tasks,key=conversion,reverse=True)


def trusted(rows,pages):
    """At most one credit per original passage, including legacy split caches."""
    lookup={(r['url'],r['excerpt']):r for r in rows}
    parents=set()
    result=[]
    for u,t in distinct(lookup):
        if not research.allowed(u) or not eligible(t):
            continue
        matches={line for line in passages(pages.get(u,'')) if t in line}
        if len(matches)!=1:
            continue
        parent=identity(matches.pop())
        if parent not in parents:
            parents.add(parent)
            result.append(lookup[u,t])
    return research.dedupe(result)


def opportunities(rows,reused,pending,events,slots,supply=None):
    """Return logical operations still justified, clipped to real headroom.

    'slots' already charges every provider attempt and reserves downstream
    work. Interrupted transport has no semantic yield observation.
    """
    completed=[e for e in events if e['status']=='response']
    audits=[e for e in completed if e['stage']=='excerpts']
    gained=len(rows)-reused
    missing=max(0,3-len({institution(r['url']) for r in rows}))
    if pending:
        return min(slots,1)
    if slots<2 or (len(completed)>=4 and gained<=1):
        return 0
    if audits and not audits[-1].get('new') and (reused or len(audits)>1):
        return 0
    if supply is not None:
        orgs={institution(r['url']) for r in rows}
        if len(supply)+len(rows)<15 or len({institution(u) for u,_ in supply}-orgs)<missing:
            return 0
    if not audits:
        return min(slots,4 if len(completed)<2 else 0)
    rate=gained/len(audits)
    if len(rows)<12 and rate<2 and len(completed)>=3:
        return 0
    # Budget one screen/audit pair per expected shortfall, including the
    # missing-publisher case. Re-evaluate after every response.
    import math
    pairs=max(1,missing,math.ceil((15-len(rows))/max(1,rate)))
    return min(slots,2*pairs)


def digest(payload):
    return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()


class ResearchMiss(dict):
    """Internal marker. External history records cannot opt out of deduplication."""


def ready_prior(q, prior):
    return [row for row in prior if not (isinstance(row,ResearchMiss)
                                         and row.get('question') == q)]


def enqueue(item,rows,prior,*,persist=True):
    """Queue only registry-backed evidence and real photo file preflight.
    Image suitability still requires ready815.reserve and final visual review.
    """
    import photos
    from targeted884 import restore
    from topic814 import related
    from auto82 import PRIOR,excluded
    import queue87
    q=item['question']
    import budget82
    from lifecycle82412 import decision
    def reject(reason):
        decision(q,reason,verified=len(rows))
        return False
    if budget82.stock_slots(budget82.read(),q)<0:
        from continuity821 import decide
        decide(q,'WAIT_BUDGET',stage='stock')
        return reject('writing_budget')
    if item['category'] not in queue87.CATEGORIES:
        return reject('invalid_category')
    if related(q,prior+[dict(question=x) for x in PRIOR+excluded()]):
        return reject('prior_intent')
    pages=item['live85']
    _,keys,_,verified,_,_,_,_=restore(q,pages)
    known={(r['url'],r['excerpt']) for r in verified}
    rows=trusted(rows,pages)
    counts=Counter(institution(r['url']) for r in rows)
    if len(counts)<3:
        return reject('institution_gap')
    if not research.sufficient(rows):
        unique=research.dedupe(rows)
        if len(unique)<15:
            return reject('evidence_count')
        return reject('evidence_words' if sum(len(r['excerpt'].split()) for r in unique)<180 else 'source_domains')
    if any((r['url'],r['excerpt']) not in known for r in rows):
        return reject('registry_mismatch')
    from feasibility85 import usable
    images={}
    for query,page in item.get('candidates85',[]):
        m=photos.metadata(page)
        if not m or not photos.relevant(query,m) or not (m.get('author') or m.get('attribution')):
            continue
        data=photos.prechecked.get(m['url'])
        if data and m['source'] not in images.values() and m.get('license') and usable([(query,page)]):
            images[hashlib.sha256(data).hexdigest()]=m['source']
    if len(images)<3 or item.get('usable',0)<3 or len(item['candidates85'])<6:
        return reject('photo_files_or_metadata' if len(images)<3 else 'photo_preflight')
    task={k:item[k] for k in ('guide','category','question','terms85','photos85','intent') if k in item}
    task['urls']=list(pages)
    task['photo_sources']=[m['source'] for _,p in item['candidates85']
                           if (m:=photos.metadata(p))][:25]
    payload=dict(task=task,keys=keys,verified=rows,distribution=dict(counts),files=images,
                 created=time.time(),visual_pending=True)
    path=ROOT/'ready'/(identity(q)+'.json')
    from continuity821 import photo_gap
    if photo_gap(q) and not item.get('_refill821'):
        return reject('photo_hold')
    if (ROOT/'claimed'/path.name).exists():
        return reject('claimed')
    if persist:
        atomic(path,dict(payload=payload,sha256=digest(payload)))
        if os.getenv('RESEARCH_STOCK')=='true':
            from lifecycle82412 import notice
            notice('enqueue',key=path.stem,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                   count=len(rows),status='stored')
    return True


def suspend(question,reason):
    path=ROOT/'ready'/(identity(question)+'.json')
    if path.exists():
        atomic(ROOT/'hold'/path.name,dict(at=time.time(),reason=reason))


def queue(categories,prior,*,refills=False):
    """Queue entries are scheduling hints until refetched and verified."""
    from topic814 import related
    import budget82
    from lifecycle82412 import decision, notice
    state=budget82.read()
    paths=sorted((ROOT/'ready').glob('*.json'))
    if not paths and os.getenv('READY_ONLY')=='true':
        notice('empty_directory')
    for path in paths:
        try:
            saved=json.loads(path.read_text())
            payload=saved['payload']
            task=payload['task']
            q=task['question']
            hold=ROOT/'hold'/path.name
            from continuity821 import photo_retry
            if digest(payload)!=saved['sha256']:
                reason='digest_mismatch'
            elif identity(q)!=path.stem:
                reason='identity_mismatch'
            elif budget82.stock_slots(state,q)<0:
                reason='writing_budget'
            elif hold.exists()!=refills:
                reason='photo_hold' if not refills else 'not_refill'
            elif refills and not photo_retry(task):
                reason='photo_retry_blocked'
            elif not 0<=time.time()-payload['created']<7*86400:
                reason='expired_or_future'
            elif task['category'] not in categories:
                reason='category'
            elif (ROOT/'claimed'/path.name).exists():
                reason='claimed'
            elif related(q,ready_prior(q,prior)):
                if any(r.get('question')==q for r in ready_prior(q,prior)):
                    import queue87
                    reason='approved_question' if any(r['question']==q for r in queue87.approvals()) else 'blocked_question'
                else:
                    reason='related_intent'
            else:
                item=dict(task,_refill821=refills,photo_sources=task.get('photo_sources') or list(payload['files'].values()))
                decision(q,'queued',self_history=len(prior)!=len(ready_prior(q,prior)))
                yield item
                continue
            decision(q,reason)
        except (ValueError,KeyError,TypeError,AttributeError,OSError):
            if os.getenv('READY_ONLY')=='true':
                notice('invalid_record',key=path.stem if re.fullmatch('[a-f0-9]{64}',path.stem) else None)
            continue


def claim(question):
    key=identity(question)+'.json'
    if (ROOT/'ready'/key).exists():
        atomic(ROOT/'claimed'/key,dict(question=question,at=time.time()))


def stock(available,prior,target=3,*,ready_questions=None):
    """Rebuild ready inventory from live files + verified registry, zero model calls.

    Queue records never convey permission to write. On a later run the same
    source, overlap, image and manuscript checks must pass again.
    """
    from targeted884 import restore,CheckpointConflict
    from queue87 import CATEGORIES
    from topic814 import related
    # Count only records re-established from this run's live inputs.
    active=[]
    counts=Counter()
    for item in available:
        cat=item['category']
        q=item['question']
        from ready815 import photo_blocked
        if counts[cat]>=target or photo_blocked(item) or related(q,prior+active):
            continue
        try:
            rows=restore(q,item['live85'])[3]
            if research.sufficient(rows) and enqueue(item,rows,prior+active):
                counts[cat]+=1
                active.append(dict(question=q))
                if ready_questions is not None:
                    ready_questions.add(q)
        except CheckpointConflict:
            continue
    return {c:counts[c] for c in CATEGORIES}


def transport(page, record):
    if page:
        return 'accessible'
    reason=record.get('reason','')
    if reason.startswith(('HTTP 401 ','HTTP 403 ','HTTP 429 ','host not allowed')):
        return 'restricted'
    if reason.startswith('redirect'):
        return 'redirect'
    if reason.startswith('HTTP 200'):
        return 'unsupported_type'
    if reason.startswith('HTTP '):
        return reason.split(' or ')[0]
    if reason.startswith('PDF extraction') or (record.get('status')=='failed' and not reason and 'reason' in record):
        return 'extraction'
    return reason or 'unknown'


def alternatives(row,report,memo,ages):
    """Bounded search of already indexed public links, never retry a blocked URL."""
    from topic814 import load,INDEX
    from urllib.parse import urlsplit
    from supply819 import history,quality
    stats=history()
    from supply823 import article
    known=set(report['potential_by_org'])
    need_owner=sum(n>=2 for n in report['potential_by_org'].values())<3
    stems={w[:5] for w in row['terms']}
    ranked=[]
    from review822 import replacement_index
    for url,label in replacement_index(load(INDEX),row.get('category')).items():
        if (url in memo or not article(url) or (need_owner and institution(url) in known)
                or time.time()-ages.get(url,{}).get('at',0)<86400):
            continue
        words={w[:5] for w in re.findall('[a-z]{4,}',(label+' '+urlsplit(url).path).lower())}
        if len(words & stems)>=2:
            ranked.append((len(words & stems),url))
    def priority(pair):
        overlap,url=pair
        owner=institution(url)
        return (owner not in known,overlap,quality(stats,owner),-ages.get(url,{}).get('at',0))
    offered=set()
    for _,url in sorted(ranked,key=priority,reverse=True):
        if institution(url) not in offered:
            offered.add(institution(url))
            yield url


def route(item):
    guide=item.get('guide','')
    return 'passages' if guide.startswith('supply') else 'autonomous' if guide.startswith('auto') else 'catalogue'


def outcome(item, verified, calls):
    from topic814 import load
    from research893 import event
    path=ROOT/'routes.json'
    data=load(path)
    key=route(item)
    row=data.setdefault(key,dict(attempts=0,ready=0,research_calls=0))
    row['attempts']+=1
    row['ready']+=int(verified)
    row['research_calls']+=calls
    atomic(path,data)
    event(dict(route=key,research_calls=calls,queue_ready=verified,route_totals=row))


def preference(item,data):
    # Only break ties between comparably feasible, non-stalled candidates.
    if any(data.get(key,{}).get('attempts',0)<20 for key in ('passages','autonomous')):
        return 0
    row=data.get(route(item),{})
    if row.get('attempts',0)<20:
        return 0
    return round(row['ready']/row['attempts'],1)
