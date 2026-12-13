"""Question-scoped research. Only a second, independent audit promotes excerpts."""
import datetime
import json
import os
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

import budget82 as budget
import research as r
import sources81 as db
from batch841 import batches, SELECT, AUDIT
from evidence_gate import eligible
from source_first import institution

ROOT = Path('checkpoint/targeted884')
NAV = re.compile(r'\b(?:skip navigation|all rights reserved|cookie settings|subscribe to|site map|back to top|terms of use|toggle navigation|read more|share on)\b', re.I)


def priorities():
    """Hints for ordering only. Never approve from this index."""
    waiting=set()
    for path in ROOT.glob('*/current.json'):
        row=json.loads(path.read_text())
        if not row['seen'] and not row['verified'] and not row['calls']:
            waiting.add(row['question'])
    if not db.REGISTRY.exists():
        return waiting
    by_question = defaultdict(list)
    for row in json.loads(db.REGISTRY.read_text()).values():
        if 0 <= time.time()-row['time'] < 7*86400:
            by_question[row['question']].extend(dict(url=row['url'],excerpt=t) for t in row['excerpts'])
    return waiting | {q for q,rows in by_question.items() if len(orgs(rows))>=3 and len(r.dedupe(rows))>=13}


def orgs(rows):
    return {institution(x['url']) for x in rows}


def remaining(q):
    state = budget.read()
    run = os.getenv('GITHUB_RUN_ID','local')+'/'+os.getenv('GITHUB_RUN_ATTEMPT','1')
    total,research = state.get('runs',{}).get(run,[0,0])
    used = state.get('manuscripts',{}).get(budget.identity(q),{}).get('total',0)
    return research, max(0,min(12-research,22-total,32-used,400-sum(state['stages'].values())))


def ranked(q,pages,accepted,skip):
    from engine8 import tokens
    terms = set(tokens(q))
    for task in json.loads(Path(__file__).with_name('tasks82.json').read_text()):
        if task['question']==q:
            terms.update(task.get('terms85') or [])
    terms -= set('your they that them have this will more keep putting through'.split())
    terms.update(w[:5] for w in list(terms) if len(w)>=7)
    match = re.compile(r'\b(?:'+ '|'.join(map(re.escape,sorted(terms, key=len,reverse=True))) +')', re.I)
    counts = Counter(institution(x['url']) for x in accepted)
    pool = []
    for url,page in pages.items():
        for t in r.units(page):
            if not eligible(t) or NAV.search(t) or (url,t) in skip:
                continue
            score = len(set(match.findall(t.lower()))) if terms else 0
            if score:
                if re.search(r'\b(you|your|try|choose|start|avoid|ask|plan|make|help|use|set|take|consider|find|keep)\b',t,re.I):
                    score+=2
                pool.append((-score,not 12<=len(t.split())<=60,url,t))
    seen = {re.sub(r'\W+',' ',t.lower()) for _,t in skip}
    groups = defaultdict(list)
    for _,_,u,t in sorted(pool):
        key = re.sub(r'\W+',' ',t.lower())
        if key not in seen:
            groups[institution(u)].append((u,t))
            seen.add(key)
    result = []
    while groups:
        for org in sorted(groups,key=lambda k:counts[k]):
            result.append(groups[org].pop(0))
            if not groups[org]:
                del groups[org]
    return result


def collect(q,pages,generate,log):
    pages = {u:p for u,p in pages.items() if r.allowed(u)}
    model = os.getenv('GEMINI_MODEL','default')
    keys, cached = {}, []
    for url,page in pages.items():
        key,texts = db.lookup(q,url,page,model)
        keys[url] = key
        live = set(r.units(page))
        cached.extend(dict(url=url,excerpt=t,checked=datetime.date.today().isoformat())
                      for t in texts if t in live and eligible(t) and not NAV.search(t))
    rows = r.dedupe(cached)[:24]
    path = ROOT/budget.identity(q)/'current.json'
    old = json.loads(path.read_text()) if path.exists() else {}
    seen, pending = set(), {}
    if (old.get('question')==q and old.get('keys')==keys
            and 0<=time.time()-old['created']<7*86400):
        seen = set(map(tuple,old['seen']))
        pending = {k:tuple(v) for k,v in old['pending'].items()}
    else:
        old = dict(created=time.time())
    start,left = remaining(q)
    reused = len(rows)
    cap = min(left,4)
    requests = 0
    run = os.getenv('GITHUB_RUN_ID','local')+'-'+os.getenv('GITHUB_RUN_ATTEMPT','1')
    def save():
        payload = dict(question=q,created=old['created'],keys=keys,seen=sorted(seen),
                       pending=pending,verified=rows,calls=remaining(q)[0]-start,run=run)
        budget.atomic(path.with_name(run+'.json'),payload)
        budget.atomic(path,payload)
    def ask(group,prompt,stage):
        nonlocal requests
        requests += 1
        if os.getenv('GITHUB_ACTIONS')=='true':
            with Path('output/batches.jsonl').open('a') as f:
                print(json.dumps(dict(stage=stage,items=len(group),prompt_bytes=len(prompt.encode()))),file=f)
        return generate(prompt,stage)
    try:
        while not (r.sufficient(rows) and len(orgs(rows))>=3):
            if len(rows)>=5 and len(orgs(rows))>=2:
                cap=min(left,10)
            slots = min(cap-max(requests,remaining(q)[0]-start),remaining(q)[1])
            if slots<1:
                break
            if not pending:
                if slots<2:
                    break
                skip = seen | {(x['url'],x['excerpt']) for x in cached+rows}
                pool = ranked(q,pages,rows,skip)
                possible = rows+[dict(url=u,excerpt=t) for u,t in pool[:(slots//2)*48]]
                if (not pool or len(possible)<15 or len(orgs(possible))<3
                        or sum(len(x['excerpt'].split()) for x in possible)<180):
                    break
                need = max(0,15-len(rows))
                instruction = SELECT+f'Already audited {len(rows)} facts. Seek at least {need} additional facts only if directly supported. '
                entries = {str(i):pair for i,pair in enumerate(pool[:min(48,max(32,need*4))],1)}
                group,prompt = next(batches(q,entries,instruction))
                result = ask(group,prompt,'source_check')
                seen.update(group.values())
                if result['status']=='READY FOR REVIEW' and not result.get('blockers'):
                    pending = {k:v for k,v in group.items() if k in result['excerpts']}
                save()
                if not pending:
                    continue
            group,prompt = next(batches(q,pending,AUDIT))
            ids = set(ask(group,prompt,'excerpts')['excerpts'])
            print('::notice::'+json.dumps(dict(shortlist=len(group),accepted=len(ids & group.keys()))))
            for k,(url,t) in group.items():
                del pending[k]
                if k in ids:
                    rows.append(dict(url=url,excerpt=t,checked=datetime.date.today().isoformat()))
            rows = r.dedupe(rows)[:24]
            for u,key in keys.items():
                texts = [x['excerpt'] for x in rows if x['url']==u]
                if any((u,t) in group.values() for t in texts):
                    db.store(key,q,u,texts)
            save()
    finally:
        save()
        stats = dict(targeted=budget.identity(q)[:10],reused=reused,cap=cap,
                     calls=remaining(q)[0]-start,verified=len(rows),institutions=len(orgs(rows)),
                     words=sum(len(x['excerpt'].split()) for x in rows))
        log.append(stats)
        print('::notice::'+json.dumps(stats))
    return rows
