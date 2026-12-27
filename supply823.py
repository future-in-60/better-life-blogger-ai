"""Stock-only discovery. A passage fingerprint is a lead, never a verdict."""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from hashlib import sha256
from urllib.parse import urlsplit
import json
import os
import re
import time

from budget82 import identity
from source_first import institution
from inventory820 import classify
import research


def digest(text):
    return sha256(text.encode()).hexdigest()


def article(url):
    if not research.allowed(url):
        return False
    u=urlsplit(url)
    path=u.path
    if path.endswith('/index.html') and len([part for part in path.split('/') if part])>=3:
        path=path[:-len('index.html')]
    return bool(path.strip('/') and not u.query and not u.fragment and
                not re.search(r'/(?:search|results|tags?|categories|index)(?:/|$|\.)',path,re.I))


def access_state(page,record):
    # Keep redirect information separate from the outcome of the final fetch.
    code=record.get('http')
    outcome=reason(page,record)
    if not page and (code in (500,502,503,504) or re.match(r'HTTP 5\d\d ',record.get('reason',''))):
        outcome='temporary_service'
    elif outcome in ('javascript_hint','size limit','unsupported_type'):
        outcome='extraction'
    return dict(outcome=outcome,http=code,redirected=bool(record.get('redirects')))


def reason(page,record):
    from evidence818 import transport
    if page:
        return 'extracted'
    code=record.get('reason','')
    if code.startswith(('HTTP 404 ','HTTP 410 ')):
        return 'missing'
    if code.startswith('HTTP 200 '):
        return 'unsupported_type'
    if code.startswith(('HTTP 401 ','HTTP 403 ','HTTP 429 ','HTTP 451 ')):
        return 'restricted'
    if code.startswith('HTTP '):
        return 'http_error'
    return transport(page,record)


def trail(stage, **fields):
    if os.getenv('GITHUB_ACTIONS')!='true' or os.getenv('RESEARCH_STOCK')!='true':
        return
    path=Path('output/source-funnel823.jsonl')
    path.parent.mkdir(exist_ok=True)
    with path.open('a') as f:
        print(json.dumps(dict(stage=stage,**fields)),file=f)


def trace_pages(pages):
    records=research.cache_load()
    totals=Counter()
    for u,p in pages.items():
        if not isinstance(p,str) or not research.allowed(u):
            continue
        r=records.get(u,{})
        outcome=access_state(p,r)['outcome']
        totals[outcome]+=1
        trail('fetch',url_id=identity(u),institution=institution(u),outcome=outcome,
              redirects=r.get('redirects',0),last_http=r.get('http'),downloaded=r.get('downloaded'),
              extraction=r.get('structure'),structure_changed=r.get("structure_changed"),digest=digest(p) if p else None)
    return dict(totals)


def anchors(item):
    from topic814 import words
    return {w[:5] for w in words(item['question'])+item.get('terms85',[])
            if len(w)>=4 and w not in ('first','beginner','beginners','adults','using','without','prepare','healthy')}


def bridge_article(url):
    # Keep the same article gate for topic mining and institutional refill.
    return article(url)


def third(item, pages, memo, log, index, *, known=None, ready=None):
    """Share a six-URL budget. Screen live memo first, including other categories."""
    from feasibility85 import screen
    from evidence818 import passages, distinct
    from topic814 import words
    if known is None:
        known={institution(u) for u in pages}
    used=memo.setdefault('_bridge817',set())
    from relevance823 import direct, facets, linked_guidance, concepts, TEEN, EXCHANGE
    pair=facets(item)
    terms=anchors(item)
    focus=concepts(item['question'])
    def hits(text):
        tokens=words(text)
        return {stem for stem in terms if any(w.startswith(stem) for w in tokens)}
    def qualify(u,p):
        if not p:
            return False
        scoped=direct(item,passages(p))
        if scoped is None:
            scoped=linked_guidance(item,passages(p))
        return len(list(distinct((u,t) for t in scoped)))>=(1 if ready and item.get('_closing_orgs') else 2)
    records=research.cache_load()
    leads=[]
    for u,label in index.items():
        if u in pages or u in memo or not bridge_article(u) or institution(u) in known:
            continue
        row=records.get(u,{})
        if row.get('status')=='failed' and time.time()-row['time']<row.get('ttl',3600):
            continue
        descriptor=label+' '+urlsplit(u).path.replace('-',' ')
        if TEEN.search(item['question']):
            # A catalogue label may be the originating question, not the title.
            # Do not spend the two URL slots on guidance for younger children.
            path=urlsplit(u).path.replace('-',' ')
            if re.search(r'\b(?:babies|infants?|toddlers?|preschool\w*)\b',path,re.I) and not TEEN.search(path):
                continue
        overlap=focus & concepts(descriptor)
        if not pair and not overlap:
            continue
        n=len(hits(descriptor))+2*len(overlap)
        if TEEN.search(item['question']) and TEEN.search(descriptor) and EXCHANGE.search(descriptor):
            n+=5
        if pair:
            # Curated question labels can be generic. Rank the actual path first.
            path=urlsplit(u).path.replace('-',' ')
            if not pair[0].search(path+' '+label):
                continue
            n+=3*bool(pair[0].search(path))+2*bool(pair[1].search(path))
        if pair or (n>=3 and len(hits(descriptor))>=2):
            leads.append((n,u))
    def candidates():
        for u,p in list(memo.items()):
            if u not in pages and isinstance(p,str) and bridge_article(u) and institution(u) not in known and qualify(u,p):
                yield u,p
        # Try separate owners before a second article from the same publisher.
        # On equal relevance, give untried and least recently fetched
        # documents a turn. Keep cooldowns, distinct owners and both caps.
        ranked=sorted(leads,key=lambda lead: (lead[0], -records.get(lead[1],{}).get('time',0),
                                             lead[1]),reverse=True)
        distinct_owners={}
        for _,url in ranked:
            distinct_owners.setdefault(institution(url),url)
        order=list(dict.fromkeys(list(distinct_owners.values())+[u for _,u in ranked]))
        for u in order[:2]:
            if len(used)>=6:
                break
            used.add(u)
            memo[u]=research.fetch(u,log)
            yield u,memo[u]
    for u,p in candidates():
        if qualify(u,p):
            expanded,report=screen(item,{**pages,u:p})
            if ready and u in expanded and not ready(expanded):
                trail('bridge',guide=item['guide'],url_id=identity(u),result='duplicate_or_seen_or_filtered')
                pages=expanded
                continue
            if u in expanded and report['hosts']>=3:
                lines=direct(item,passages(p))
                if lines is None:
                    lines=linked_guidance(item,passages(p))
                trail('bridge',guide=item['guide'],url_id=identity(u),url=u,
                      institution=institution(u),result='screened',body_sha=digest(p),
                      passages=[digest(t) for t in lines])
                return expanded,report
        trail('bridge',guide=item['guide'],url_id=identity(u),result='no_direct_supply' if p else 'inaccessible')
    return screen(item,pages)


def empty_group(profile):
    # Bind a no-idea result to one task and its actual instruction set.
    task,signals=profile
    return 'no_idea:'+identity(json.dumps([task,sorted(signals)]))


def action_queries(label,rows):
    """Short verb/object phrases from the same instruction as the subject."""
    from research893 import ACTION
    from relevance823 import VERB
    from precision822 import DO
    focus=set(label.lower().split())
    phrases=Counter()
    for _,text in rows:
        for sentence in re.split(r'[.!?;]',text.lower()):
            if not focus.intersection(re.findall('[a-z]+',sentence)):
                continue
            for clause in sentence.split(','):
                words=re.findall('[a-z]+',clause)
                for i,verb in enumerate(words):
                    if not any(pattern.fullmatch(verb) for pattern in (ACTION,VERB,DO)):
                        continue
                    objects=[]
                    for w in words[i+1:i+6]:
                        if w in ('if','unless','when','before','after','while','without','except','not'):
                            break
                        if len(w)>=4 and w not in ('your','their','that','with','from','this','they'):
                            objects.append(w)
                    if objects:
                        phrase=' '.join([verb]+objects[:2])
                        if len(phrase)<=48 and phrase!=label:
                            phrases[phrase]+=1
    return [q for q,_ in phrases.most_common(3)]


def bundles(pages,memo,pool,prior,misses,*,history=None,fingerprints=None):
    """Mine pairs of terms co-occurring INSIDE instructions, before choosing a question."""
    from evidence818 import passages,distinct
    from topic814 import words
    from precision822 import DO, signature
    from feasibility85 import pictures
    from research893 import event
    ignore=set('when before after their these those each must avoid using should choose always which only while than from they this have also other with very more some that into then need your will never make check'.split())
    def terms(text):
        return {w for w in words(text) if w not in ignore and len(w)>=4}
    pairs=defaultdict(list)
    instructions=defaultdict(list)
    prior_terms=[terms(row.get('question') or row.get('title') or '') for row in
                 list(prior)+[r['task'] for r in pool.values()]]
    for i,(u,info) in enumerate(pages):
        if not article(u):
            trail('actions',url_id=identity(u),reason='not_article')
            continue
        lines=list(passages(memo[u]))
        vocab=Counter(w for t in lines for w in terms(t))
        count=0
        for t in lines:
            kinds=set(classify(t))
            if DO.search(t):
                kinds.add('action')
            if not kinds or len(t.split())<10:
                continue
            cues=sorted((w for w in terms(t) if vocab[w]>=2),key=lambda w:(-vocab[w],w))[:6]
            instructions[i].append((t,kinds,set(cues)))
            if len(cues)>=2:
                count+=1
            for pair in combinations(sorted(cues),2):
                pairs[pair].append((i,t,kinds))
        trail('actions',url_id=identity(u),paragraphs=len(lines),qualified=count,
              reason='action_or_condition' if count else 'no_specific_instruction')
    # Prefer unfamiliar instructions even if their parent page has already
    # supplied an article. No verified or rejected status crosses questions.
    from targeted884 import ROOT
    from topic814 import load
    used=set()
    for task in list(prior)+[r['task'] for r in pool.values()]:
        question=task.get('question')
        if question:
            previous=load(ROOT/identity(question)/'current.json')
            if previous.get('question')==question:
                used.update(signature(row['excerpt']) for row in previous.get('verified',[]))
    viable=[]
    reject=Counter()
    for pair,rows in pairs.items():
        if len({pages[i][1][0] for i,_,_ in rows})<3:
            reject['institution_gap']+=1
            continue
        # Do not require an instruction to repeat both nouns from its heading.
        # Only extend a page with two explicit matches and a scoped paragraph.
        anchored=Counter(i for i,_,_ in rows)
        rows=rows+[(i,t,k) for i,n in anchored.items() if n>=2
                   for t,k,cues in instructions[i] if len(cues.intersection(pair))==1
                   and k-{'action'}]
        unique=list(distinct((i,t) for i,t,_ in rows))
        reused={r for r in unique if signature(r[1]) in used}
        if unique and len(reused)==len(unique):
            reject['already_covered']+=1
            continue
        by_org=Counter(pages[i][1][0] for i,_ in unique)
        kinds={(i,t):k for i,t,k in rows}
        actions={pages[i][1][0] for i,t in unique if 'action' in kinds[i,t]}
        if len(unique)<15 or sum(n>=2 for n in by_org.values())<3 or sum(len(t.split()) for _,t in unique)<180:
            reject['density']+=1
            continue
        if len(actions)<3 or not any(kinds[row]-{'action'} for row in unique):
            reject['scope_or_action']+=1
            continue
        # Shared vocabulary is a ranking signal only. Keep distinct instructions.
        overlap=sum(set(pair)<=old for old in prior_terms)
        key='group:'+identity(json.dumps(sorted((pages[i][1][0],text) for i,text in unique)))
        if key in misses:
            reject['unchanged']+=1
            continue
        viable.append(((overlap,len(reused)/len(unique),-len(actions),-sum(min(n,6) for n in by_org.values()),pair),key,unique))
    groups={}
    keys={}
    probes=0
    for rank,key,rows in sorted(viable):
        if len(groups)>=4 or probes>=6:
            break
        if key in keys.values():
            continue
        label=' '.join(rank[-1])
        from conversion8233 import fingerprint, rotate
        profile=fingerprint(label,rows,pages)
        if empty_group(profile) in misses:
            reject['unchanged_no_idea']+=1
            continue
        if fingerprints is not None:
            fingerprints[label]=profile
            if not rotate(label,fingerprints[label],history):
                reject['duplicate_intent']+=1
                continue
        examples={}
        # Take one action per institution first, then conditions and limits.
        for i,t in sorted(rows,key=lambda row:(signature(row[1]) in used,'action' not in classify(row[1]),len(row[1]))):
            org=pages[i][1][0]
            if org not in {pages[j][1][0] for j in examples} and len(t.split())<=70:
                examples[i]=t
            if len(examples)==6:
                break
        if len(examples)<3:
            reject['context']+=1
            continue
        probes+=1
        photos=pictures([label],actions=action_queries(label,rows),group=identity(label)[:16])
        if len(photos)<3:
            reject['photo_metadata']+=1
            continue
        groups[label]=examples
        keys[label]=key
        trace_group(label,rows,pages,memo,len(photos))
    for why,count in reject.items():
        trail('groups',reason=why,count=count)
    event(dict(stage='action_groups',examined=len(pairs),viable=len(viable),selected=len(groups),rejections=dict(reject)))
    return groups,keys


def trace_group(label,rows,pages,memo,leads):
    hashes={i:digest(memo[pages[i][0]]) for i,_ in rows}
    trail('potential',group=identity(label)[:16],count=len(rows),photo_leads=leads,
          sources=[dict(url=pages[i][0],page=hashes[i],paragraph=digest(t)) for i,t in rows])


def summary():
    path=Path('output/source-funnel823.jsonl')
    if not path.exists():
        return
    counts=defaultdict(Counter)
    for line in path.read_text().splitlines():
        row=json.loads(line)
        reason=row.get('reason') or row.get('result') or row.get('outcome') or 'observed'
        if row['stage']=='photo_probe':
            counts['photo_'+reason].update(results=row['results'],accepted=row['accepted'])
            counts['photo_'+reason].update(row['excluded'])
        counts[row['stage']][reason]+=row['count'] if row['stage']=='groups' else 1
    print('::notice::'+json.dumps(dict(supply823=counts)))
