"""Stock selection signals only. A local match never authorizes publication."""
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from functools import lru_cache
import json
import os
import re
import budget82 as budget
from source_first import institution

ROOT=Path('checkpoint/supply8242')


def read(path):
    return json.loads(path.read_text()) if path.exists() else {}


def canonical(text):
    from precision822 import signature
    # Keep order within clauses, numbers, polarity and conditions.
    return sorted(' '.join(signature(s)) for s in re.split(r'(?<=[.!?])\s+',text) if signature(s))


@lru_cache(maxsize=8192)
def key(text):
    return budget.identity(json.dumps(canonical(text)))


def summary(event, **fields):
    line=json.dumps(dict(event=event,**fields),ensure_ascii=True)
    path=os.getenv('GITHUB_STEP_SUMMARY')
    if path:
        with open(path,'a') as f:
            print('    '+line,file=f)


def answer(item,text):
    from relevance823 import direct,linked_guidance,concepts,VERB,TEEN,EXCHANGE
    from precision822 import DO,NAV
    from research893 import ACTION,DETAIL
    from inventory820 import classify
    q=item['question']
    if NAV.search(text):
        return None
    from relevance823 import contextual
    context=contextual(item,text)
    if context:
        return context
    # A location alone ("on a walk", "in a container") is not the reader's task.
    primary=re.split(r'\b(?:on your|during|in a|in containers|for better|while)\b',q,1,flags=re.I)[0]
    if re.search(r'\bidentify\b',primary,re.I) and not (concepts(primary)-{'ident','your'}) & concepts(text):
        return None
    if len(concepts(primary))>=2 and not concepts(primary)&concepts(text) and not item.get('terms85'):
        return None
    profile=direct(item,[text])
    if profile==[]:
        return None
    for line in re.split(r'(?<=[.!?])\s+',text):
        cue=ACTION.search(line) or DO.search(line) or VERB.search(line)
        condition=DETAIL.search(line)
        hits=concepts(q)&concepts(line)
        if TEEN.search(q) and EXCHANGE.search(q):
            if not (TEEN.search(line) and EXCHANGE.search(line)):
                continue
            if cue:
                return dict(target=['teen'],action=cue.group().lower(),kind=['communication'],conditional=bool(condition))
        if re.search(r'\b(identify|recognise|recognize|distinguish)\b',q,re.I):
            identification=re.search(r'\b(identif\w*|recogni[sz]\w*|distinguish|compare|notice|look for|listen for|observe|markings?|colou?rs?|patterns?|shapes?|sounds?|features?|differences?)\b',line,re.I)
            if not identification:
                continue
            if hits and (cue or condition) and concepts(primary)&concepts(line):
                return dict(target=sorted(hits),action=identification.group().lower(),kind=['criterion'],conditional=bool(condition))
        method=re.search(r'\b(by \w+ing|can [a-z]+|should|such as|to \w+|while|in an? |with an? |between|before|after|when|unless|if)\b',line,re.I)
        imperative=re.match(r'^(study|practice|practise|prepare|exercise|train|compare|organize|organise|review|observe|read|walk)\b',line,re.I)
        if imperative and imperative.group().lower()[:5] in hits and (method or cue):
            return dict(target=sorted(hits),action=imperative.group().lower(),kind=['method'],conditional=bool(condition))
        if not (cue or condition or re.search(r'\b(distinguish|indicates?|identified by|must|should|requires?|instead of)\b',line,re.I)):
            continue
        if profile or linked_guidance(item,[line]) or (len(hits)>=2 and (cue or condition)):
            return dict(target=sorted(hits),action=cue.group().lower() if cue else 'criterion',
                        kind=classify(line) or ['instruction'],conditional=bool(condition))
    return None


def select(item,pairs,rows,skip,pages):
    from admission8234 import mark
    from targeted884 import ROOT as targeted
    q=item['question']
    history=read(ROOT/budget.identity(q)/'screen.json')
    import pipeline8244 as flow
    verified={key(r['excerpt']) for r in rows}
    rejected={k for k,d in history.items() if d['decision']!='selected'}
    known={key(t) for _,t in skip}|verified
    known.update(k for k,d in history.items() if d['decision']!='selected')
    if len(rows)>=15:
        known.update(key(line) for r in rows for line in pages.get(r['url'],'').splitlines())
    # Read legacy decisions across URL revisions without restoring stale evidence.
    for name in ('current.json','revalidation.json'):
        saved=read(targeted/budget.identity(q)/name)
        if saved.get('question')==q:
            known.update(key(t) for u,t in saved.get('seen',[]))
    def byline(page):
        author=re.search(r'(?im)^(?:written by|author:|by)\s+([a-z .\x27-]{4,75})$',page[:1000])
        return key(author.group(1)) if author else None
    existing={institution(r['url']) for r in rows}
    owners={byline(pages.get(r['url'],'')):institution(r['url']) for r in rows}
    excluded=Counter()
    kept=[]
    for u,t in pairs:
        k=key(t)
        why=answer(item,t)
        reason=None
        author=byline(pages[u])
        if author and author in owners and institution(u)!=owners[author] and institution(u) not in existing:
            reason='shared_byline'
        elif k in known:
            reason='already_screened'
        elif not why:
            reason='no_local_answer'
        elif re.search(r'(?im)^\s*(?:republished from|reprinted (?:from|with permission)|originally published by|syndicated from)\b',pages[u]):
            reason='syndication'
        elif any(t!=s.strip() and t in s and re.search(r'\b(?:not|never|unless|except|only if|avoid)\b',s,re.I)
                 for s in pages[u].splitlines()):
            reason='scope_fragment'
        outcome=reason or 'pass'
        if reason=='already_screened':
            outcome=('verified_duplicate' if k in verified else 'rejected_duplicate' if k in rejected
                     else 'seen_or_reordered_duplicate')
        flow.observe(q,'select',[(u,t)],pages,outcome)
        if reason:
            excluded[reason]+=1
            if excluded[reason]<=3:
                summary('screen_drop',question_id=budget.identity(q)[:12],document=budget.identity(u),
                        org=institution(u),signal=why,reason=reason,claim=k)
            continue
        if author:
            owners.setdefault(author,institution(u))
        known.add(k)
        kept.append((u,t))
    prior=Counter((d['org'],d['type'],d['decision']) for d in history.values())
    mark(q,new_orgs=len({institution(u) for u,_ in kept}-existing),screen_excluded=dict(excluded),direct_count=len(kept),
         accessible_orgs=sorted({institution(u) for u in pages if pages[u]}),
         direct_org_ids=sorted({institution(u) for u,_ in kept}),history_count=len(history),
         provider_results=[[*k,v] for k,v in prior.items()][:20])
    return kept


def record(q,pages,group,stage,result):
    from review822 import reasons,surroundings
    from inventory820 import context,classify
    from hashlib import sha256
    digest=lambda s:sha256(s.encode()).hexdigest()
    path=ROOT/budget.identity(q)/'screen.json'
    history=read(path)
    nearby=surroundings(pages,group)
    for i,(u,t) in group.items():
        verdict='selected' if i in result['excerpts'] else reasons(result).get(i,'unknown')
        k=key(t)
        info=dict(org=institution(u),type='+'.join(classify(t)) or 'instruction',decision=verdict,stage=stage,
                  first=verdict if stage=='source_check' else history.get(k,{}).get('first','unavailable'))
        history[k]=info
        parsed=urlsplit(u)
        summary('passage',question_id=budget.identity(q)[:12],document=digest(u),
                url=(parsed.hostname or '')+parsed.path if not re.search(r'[A-Za-z0-9_-]{32,}',parsed.path) else parsed.hostname,excerpt=digest(t),page=digest(pages[u]),
                context=context(pages[u],t) or digest(json.dumps([t,nearby.get(i)])),adjacent=list(nearby.get(i,{})),
                signal=answer(dict(question=q),t),**info)
    budget.atomic(path,history)


def tier(c):
    if not c.get('possible') or c.get('estimated_requests',2)>c.get('slots',12):
        return 'C'
    if c.get('sufficient') or c.get('one_audit_possible'):
        return 'A'
    return 'A' if c.get('verified',0)>=12 and c.get('institutions',0)>=2 and c.get('estimated_requests',2)<=3 else 'B'


def portfolio(rows):
    from queue87 import CATEGORIES
    preflight=read(Path('output/preflight.json'))
    catalog=read(Path('output/catalog818.json'))
    path=ROOT/'categories.json'
    last=read(path)
    for cat in CATEGORIES:
        current=[r for r in rows if r.get('category')==cat]
        picks=[r for r in current if r['calls']]
        if picks:
            last[cat]=dict(run=os.getenv('GITHUB_RUN_ID'),calls=sum(r['charged'] for r in picks),
                           added=sum(max(0,r.get('final',0)-(r['restored'] or 0)) for r in picks))
        summary('portfolio',category=cat,eligible=sum(bool(r['possible']) for r in current),
                restored=sum(r['restored'] or 0 for r in current),
                direct=sum(r.get('direct_count',0) for r in current),
                missing_org=sum((r['verified_orgs'] or 0)<3 for r in current),
                photo_gap=len({r['guide'] for r in preflight if r.get('category')==cat
                               and r.get('screen_reason','').startswith('photo')}),
                new_groups=sum(bool(r.get('novel')) for r in catalog.get('families',{}).values()
                               if r.get('category')==cat),
                tiers=dict(Counter(r.get('tier','C') for r in current)),last=last.get(cat))
    if last:
        budget.atomic(path,last)


def due(row,now):
    if row.get('failures',0)<2:
        return True
    delay=86400 if row.get('diagnosis') in ('missing','restricted') else 3600
    return now-row['at']>=delay


def link(groups,pages,pool,prior):
    from topic814 import related
    from relevance823 import concepts
    from precision822 import signature
    from queue87 import blocked
    protected=blocked()
    result={}
    reused=0
    for term,examples in groups.items():
        urls={pages[i][0] for i in examples}
        matched=None
        for guide,row in pool.items():
            task=row['task']
            q=task['question']
            shared=urls & set(task.get('urls',[]))
            terms=concepts(term)
            exact=set(signature(term))==set(signature(row.get('subject','')))
            if len(terms)<2 or not terms<=concepts(q) or not shared:
                continue
            # A reordered intent with one common source needs corroboration
            # across institutions, including the same action, not just nouns.
            linked={institution(pages[i][0]) for i,t in examples.items() if answer(task,t)}
            if not linked:
                continue
            if not (exact and len(shared)>=2):
                verbs=set(re.findall(r'\b(?:identif|compar|organis|organiz|prepar|repair|protect|clean|select|measur)\w*',term.lower()))
                if len(linked)<2 or not any(v[:5] in concepts(q) for v in verbs):
                    continue
                if not any(v[:5] in concepts(t) or (v.startswith('identif') and 'compa' in concepts(t)) for v in verbs for t in examples.values()):
                    continue
            matched=guide
            from integrity8243 import group_notice
            reuse=(row['state']=='DISCOVERED' and q not in protected and not related(q,prior)
                   and budget.stock_slots(budget.read(),q)>=2)
            group_notice(term,guide,reuse)
            if reuse:
                reused+=1
                row['linked_run']=os.getenv('GITHUB_RUN_ID','offline')
                task['urls']=list(dict.fromkeys(task['urls']+sorted(urls-set(task['urls']))[:max(0,24-len(task['urls']))]))
            break
        summary('group',group=key(term),linked=matched,eligible_for_model=not matched)
        if not matched:
            result[term]=examples
    from pipeline8244 import group
    group(evaluated=len(groups),linked=len(groups)-len(result),reused=reused,eligible=len(result))
    return result
