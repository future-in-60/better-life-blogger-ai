"""Per-publisher outcomes. Counters influence scheduling, never factual acceptance."""
from collections import Counter
from pathlib import Path
import json
from budget82 import atomic
from source_first import institution

FILE=Path('checkpoint/supply819.json')


def history():
    return json.loads(FILE.read_text()) if FILE.exists() else {}


def quality(data,org):
    row=data.get(org,{})
    # Smoothed audited yield, so an unknown publisher still gets a turn.
    return (row.get('new',0)+1)/(row.get('audited',0)+4)


def record(group, stage, attempts, accepted, duplicates=(), reasons=None):
    data=history()
    stats={}
    for key,(url,_) in group.items():
        org=institution(url)
        row=stats.setdefault(org,Counter())
        row['screened' if stage=='source_check' else 'audited']+=1
        row['selected' if stage=='source_check' else 'new']+=int(key in accepted)
        row['duplicates']+=int(key in duplicates)
        if reasons and key not in accepted:
            from review822 import REASONS
            cause=reasons.get(key)
            row['reject_'+(cause if cause in REASONS else 'unknown')]+=1
    for org,row in stats.items():
        # Shared calls are allocated by input count, not billed once per host.
        row['request_share']=attempts*(row['screened']+row['audited'])/len(group)
        total=Counter(data.get(org,{}))
        total.update(row)
        data[org]=dict(total)
    atomic(FILE,data)
    print('::notice::'+json.dumps(dict(supply819=stats,stage=stage)))


def emit():
    rows=history()
    if rows:
        print('::notice::'+json.dumps(dict(publisher_totals={
            org:[r.get(k,0) for k in ('screened','selected','audited','new','duplicates')]+[round(r['request_share'],3)]
            for org,r in sorted(rows.items(),key=lambda pair:-pair[1].get('new',0))[:30]})))


def shared_pages(memo,prior):
    """Look for an uncovered hands-on task in university extension guides.
    Probe seed URLs once. Only live independent passages can produce a question.
    """
    from evidence818 import cluster
    from topic814 import related,load,INDEX
    import research
    from concurrent.futures import ThreadPoolExecutor
    from urllib.parse import urlsplit
    import re
    path=FILE.with_name('extension819.json')
    tried=load(path)
    # Common extension guide slugs are discovery hints only.
    for crop in ('garlic','onions','carrots','cucumbers','potatoes','peppers','peas','broccoli'):
        subject='growing '+crop+' in a home garden'
        if crop in tried or any(re.search(r'\b'+crop.rstrip('s')+r's?\b',str(row.get('question') or row.get('title') or ''),re.I) for row in prior):
            continue
        urls=[u for u in load(INDEX) if research.allowed(u) and crop in urlsplit(u).path.lower()]
        urls.extend(['https://extension.umn.edu/vegetables/growing-'+crop,
                     'https://extension.usu.edu/yardandgarden/research/'+crop+'-in-the-garden',
                     'https://extension.umd.edu/resource/growing-'+crop+'-home-garden/',
                     'https://extension.psu.edu/growing-'+crop,
                     'https://hort.extension.wisc.edu/articles/'+crop+'/',
                     'https://content.ces.ncsu.edu/growing-'+crop+'-in-the-home-garden'])
        urls=research.diverse(urls)[:10]
        missing=[u for u in urls if u not in memo]
        with ThreadPoolExecutor(max_workers=3) as workers:
            memo.update(zip(missing,workers.map(research.fetch,missing)))
        row=dict(category='Hobbies',terms=[crop.rstrip('s'),'soil','plant','harvest','water','garden','grow','seed','mulch'],
                 photos=[crop,crop+' plant',crop+' harvest','vegetable garden','garden soil'],action='grow and harvest '+crop+' in a home garden')
        # Do not pull in pages about different crops simply because they mention soil.
        pages={u:p for u,p in memo.items() if isinstance(p,str) and research.allowed(u)
               and len(re.findall(r'\b'+crop.rstrip('s')+r's?\b',p,re.I))>=5}
        report,task=cluster(subject,row,pages)
        tried[crop]=dict(checked=urls,accessible=[u for u in urls if memo[u]],potential=report['potential_by_org'])
        atomic(path,tried)
        if task and not related(task['question'],prior):
            return [task]
        break
    return []


def providers(question):
    """Historical locations only. Never use cached text as a live citation."""
    import time
    from sources81 import REGISTRY
    from research import allowed
    if not REGISTRY.exists():
        return []
    records=json.loads(REGISTRY.read_text()).values()
    return list(dict.fromkeys(r['url'] for r in sorted(records,key=lambda r:-r['time'])
        if r['question']==question and r['excerpts'] and allowed(r['url'])
        and 0<=time.time()-r['time']<7*86400))


def topical(page, anchors, thematic):
    """Require question-specific coverage before scoring generic action words."""
    import re
    stems=[w[:5] for w in re.findall('[a-z]{4,}',page.lower())]
    counts=Counter(stems)
    shared=anchors & {w[:5] for w in thematic}
    return (len(anchors & counts.keys())>=2 or
            any(len(w)>=5 and counts[w]>=3 for w in shared))
