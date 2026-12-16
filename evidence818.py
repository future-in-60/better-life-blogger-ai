"""Public pages -> independent passage clusters -> provisional reader tasks.

Catalogue labels and local scores are search hints only. The only evidence
accepted at the writing boundary comes from the existing two-pass verifier.
"""
from collections import Counter, defaultdict
import hashlib
import json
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
    for url,page in pages.items():
        if not isinstance(page,str) or not research.allowed(url):
            continue
        for line in passages(page):
            tokens={w[:5] for w in re.findall('[a-z]{4,}',line.lower())}
            if practical(line) and len(tokens & stems)>=2:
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
                urls=urls,shared=shared)
    if sum(owners.values())<15 or sum(n>=2 for n in owners.values())<3 or len(shared)<2:
        return report,None
    # Only propose a caution angle when several institutions discuss limits.
    q=(f'What should you avoid when {subject}?' if len(warnings)>=3 else
       f"How can you {row['action']}?" if 'action' in row else f'What matters when {subject}?')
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
    missing=[u for u in urls if u not in memo]
    with ThreadPoolExecutor(max_workers=4) as workers:
        memo.update(zip(missing,workers.map(research.fetch,missing)))
    checked_at=time.time()
    for u in urls:
        ages[u]=dict(at=checked_at,institution=institution(u),accessible=bool(memo[u]),
                     intact_passages=len(list(passages(memo[u]))))
    atomic(ROOT/'access.json',ages)
    tasks=[]
    results={}
    for subject,row in chosen:
        report,task=cluster(subject,row,memo)
        if task:
            report['duplicate']=related(task['question'],avoid+tasks)
            if not report['duplicate']:
                tasks.append(task)
        results[subject]=dict(checked=len(row['urls']),
            accessible=sum(bool(memo.get(u)) for u in row['urls']),
            relevant=len(set(row['urls']) & set(report['urls'])),
            proposed=bool(task),novel=bool(task and not report['duplicate']))
        atomic(ROOT/'supply'/(identity(subject)+'.json'),report)
    if inventory_run:
        summary=dict(catalog=digest(index),full=full,checked=len(urls),
                     accessible=sum(bool(memo[u]) for u in urls),families=results)
        atomic(Path('output/catalog818.json'),dict(summary,urls={u:ages[u] for u in urls}))
        print('::notice::'+json.dumps(dict(catalog818=summary)))
        if full and summary['accessible'] and len(chosen)==len(index):
            atomic(receipt,summary)
    return tasks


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


def enqueue(item,rows,prior):
    """Queue only registry-backed evidence and real photo file preflight.
    Image suitability still requires ready815.reserve and final visual review.
    """
    import photos
    from targeted884 import restore
    from topic814 import related
    from auto82 import PRIOR,excluded
    import queue87
    q=item['question']
    if item['category'] not in queue87.CATEGORIES or related(q,prior+[dict(question=x) for x in PRIOR+excluded()]):
        return False
    pages=item['live85']
    _,keys,_,verified,_,_,_,_=restore(q,pages)
    known={(r['url'],r['excerpt']) for r in verified}
    rows=trusted(rows,pages)
    counts=Counter(institution(r['url']) for r in rows)
    if (len(counts)<3 or not research.sufficient(rows) or
            any((r['url'],r['excerpt']) not in known for r in rows)):
        return False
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
        return False
    task={k:item[k] for k in ('guide','category','question','terms85','photos85','intent') if k in item}
    task['urls']=list(pages)
    payload=dict(task=task,keys=keys,verified=rows,distribution=dict(counts),files=images,
                 created=time.time(),visual_pending=True)
    path=ROOT/'ready'/(identity(q)+'.json')
    if (ROOT/'claimed'/path.name).exists():
        return False
    atomic(path,dict(payload=payload,sha256=digest(payload)))
    return True


def suspend(question,reason):
    path=ROOT/'ready'/(identity(question)+'.json')
    if path.exists():
        atomic(ROOT/'hold'/path.name,dict(at=time.time(),reason=reason))


def queue(categories,prior):
    """Queue entries are scheduling hints until refetched and verified."""
    from topic814 import related
    for path in sorted((ROOT/'ready').glob('*.json')):
        try:
            saved=json.loads(path.read_text())
            payload=saved['payload']
            task=payload['task']
            hold=ROOT/'hold'/path.name
            if hold.exists() and json.loads(hold.read_text())['at']>=payload['created']:
                continue
            if (digest(payload)==saved['sha256'] and identity(task['question'])==path.stem
                    and 0<=time.time()-payload['created']<7*86400
                    and task['category'] in categories and not related(task['question'],prior)
                    and not (ROOT/'claimed'/path.name).exists()):
                yield task
        except (ValueError,KeyError,TypeError):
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
        if counts[cat]>=target or related(q,prior+active):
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
