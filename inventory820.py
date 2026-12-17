"""Passage inventory. Potential supply cannot enter the verified registry."""
import json, re, time
from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import audit895
from budget82 import atomic, identity
from source_first import institution
from research893 import ACTION, DETAIL, practical

ROOT=Path('checkpoint/inventory820')
KINDS={'action':ACTION, 'condition':DETAIL,
       'exception':re.compile(r'\b(except|unless|instead|however)\b',re.I),
       'caution':re.compile(r'\b(avoid|never|risk|warning|danger)\b',re.I),
       'limit':re.compile(r'\b(only|limit|cannot|not all|at most)\b',re.I)}


def classify(text):
    return [k for k,p in KINDS.items() if p.search(text)]


def context(page,text):
    lines=[' '.join(x.split()) for x in page.splitlines() if x.strip()]
    hits=[i for i,t in enumerate(lines) if ' '.join(text.split())==t]
    if len(hits)!=1:
        return None
    i=hits[0]
    # Include the opening, nearest section labels and both adjacent paragraphs.
    labels=[x for x in lines[:i] if len(x.split())<=8 and not x.endswith(('.', '!', '?'))]
    return audit895.digest([lines[:2],labels[-2:],lines[max(0,i-2):i+3],i<2])


def bind(page, texts, model):
    return dict(model=model,policy='whole820',page=sha256(page.encode()).hexdigest(),
                contexts={t:h for t in texts if (h:=context(page,t))})


def unchanged(record,q,url,page,model):
    bound=record.get('binding',{})
    if (record.get('question')!=q or record.get('url')!=url or
        not 0<=time.time()-record.get('time',0)<604800 or
        bound.get('model')!=model or bound.get('policy')!='whole820' or
        record.get('seal')!=audit895.digest([q,url,bound])):
        return []
    return [t for t in record['excerpts'] if bound['contexts'].get(t)
            and bound['contexts'][t]==context(page,t)]


def inventory(pages,subject,terms):
    from evidence818 import passages,distinct
    import research
    stems={t[:5] for t in terms}
    entries=[]
    for u,page in pages.items():
        if not isinstance(page,str) or not research.allowed(u):
            continue
        for text in passages(page):
            hits=stems & {t[:5] for t in re.findall('[a-z]{4,}',text.lower())}
            if len(hits)>=2 and classify(text):
                entries.append((u,text))
    result=defaultdict(list)
    for u,text in distinct(entries):
        result[u].append(text)
    return result


def high_signal(q, pairs, accepted):
    """Prefer pages that answer the actual question, then diversify within tiers."""
    from engine8 import tokens
    import review822, supply819
    stats=supply819.history()
    from precision822 import score,novel
    pairs=list(novel(pairs,accepted))
    focus={w[:6] for w in tokens(q) if len(w)>=5 and w not in
           ('their','people','using','small','tasks','individuals','should','other','while','avoid')}
    owners=Counter(institution(r['url']) for r in accepted)
    by_url=Counter()
    scores={}
    for u,t in pairs:
        hits=sum(bool(re.search(r'\b'+re.escape(w),t,re.I)) for w in focus)
        by_url[u]+=int(bool(hits))
        scores[u,t]=(hits,bool(classify(t)),score(q,t))
    def tier(pair):
        u,t=pair
        hits,action,level=scores[pair]
        org=institution(u)
        return (level<2,owners[org]>=5,-level,-review822.expected(stats,org),
                not action,-min(2,hits),-min(by_url[u],3))
    # Keep the strongest tier first without giving a single host the full window.
    groups=defaultdict(list)
    for u,t in sorted(pairs,key=tier):
        groups[institution(u)].append((u,t))
    ranked=[(tier(pair)[:2],i,tier(pair),pair) for group in groups.values()
            for i,pair in enumerate(group)]
    return [pair for _,_,_,pair in sorted(ranked)]


def log(q,events,rows,initial,potential,loss):
    completed=[e for e in events if e['status']=='response']
    gained=len({(r['url'],r['excerpt']) for r in rows}-initial)
    report=dict(candidate=identity(q)[:12],potential=potential,verified=len(rows),
                reused=len(initial),lost=dict(loss),added=gained,calls=len(events),
                normal=len(completed),per_normal=gained/len(completed) if completed else None,
                per_attempt=gained/len(events) if events else None)
    for stage in ('source_check','excerpts'):
        group=[e for e in completed if e['stage']==stage]
        report[stage]=dict(items=sum(e['items'] for e in group),
                           rejected=dict(sum((Counter(e.get('rejections',{})) for e in group),Counter())))
    report['review_count']=sum(e.get('review_count',0) for e in completed)
    report['verifier_disagreement']=sum(e.get('verifier_disagreement',0) for e in completed)
    path=Path('output/inventory820.json')
    data=json.loads(path.read_text()) if path.exists() else []
    atomic(path,data+[report])


def profiles(subject, pages, terms):
    """Record counts and hashes only. Each credit remains a whole paragraph."""
    groups=inventory(pages,subject,terms)
    tags=Counter()
    sources={}
    for u,lines in groups.items():
        tags.update(k for t in lines for k in classify(t))
        sources[identity(u)]=dict(owner=institution(u),page=identity(pages[u]),
                                  potential=[identity(t) for t in lines])
    atomic(ROOT/'profiles'/(identity(subject)+'.json'),dict(kinds=tags,sources=sources))
    return groups,tags


def summary():
    path=Path('output/inventory820.json')
    if path.exists():
        print('::notice::'+json.dumps(dict(inventory820=json.loads(path.read_text()))))


def prior_sources(task,index):
    """Include trusted registry leads from related catalogues, never their verdicts."""
    from topic814 import words
    root=Path(__file__).parent
    guides=json.loads((root/'guides82.json').read_text())
    focus={w[:6] for w in words(task['question']) if len(w)>=5}
    from precision822 import dialogue_lead
    for other in json.loads((root/'tasks82.json').read_text()):
        if other['category']!=task['category']:
            continue
        label=other['question'].lower()
        matches=focus & {w[:6] for w in words(label)}
        if dialogue_lead(task['question'],label) or len(matches)>=2 or any(w[:6] in matches and len(w)>=10 for w in words(label)):
            for u in guides.get(other['guide'],[]):
                index.setdefault(u,label)
