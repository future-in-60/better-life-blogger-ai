"""Question-scoped research. Only a second, independent audit promotes excerpts."""
import pipeline8244 as flow
import review822
import inventory820
import audit895
import evidence818
from resilience import ServicePaused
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
from batch841 import batches, AUDIT
from evidence_gate import eligible
from source_first import institution
import research893 as metrics

ROOT = Path('checkpoint/targeted884')
NAV = re.compile(r'\b(?:skip navigation|all rights reserved|cookie settings|subscribe to|site map|back to top|terms of use|toggle navigation|read more|share on)\b', re.I)


def priorities():
    """Hints for ordering only. Never approve from this index."""
    waiting=set()
    for path in ROOT.glob('*/current.json'):
        row=json.loads(path.read_text())
        if (0<=time.time()-row['created']<7*86400 and
                (row['pending'] or row['verified'] or (not row['seen'] and not row['calls'])
                 or (row.get('events') or [{}])[-1].get('status')=='interrupted')):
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


def remaining(q, *, protect=False):
    state = budget.read()
    run = os.getenv('GITHUB_RUN_ID','local')+'/'+os.getenv('GITHUB_RUN_ATTEMPT','1')
    total,research = state.get('runs',{}).get(run,[0,0])
    used = state.get('manuscripts',{}).get(budget.identity(q),{}).get('total',0)
    headroom=min(22-total,32-used,min(400,int(os.getenv('GEMINI_DAILY_CAP') or '400'))-sum(state['stages'].values()))
    if os.getenv('RESEARCH_STOCK')=='true':
        headroom=min(headroom,budget.stock_slots(state,q))
        protect=False
    # One photo screen + the existing eight-call writing/review floor.
    return research,max(0,min(12-research,headroom-(budget.WRITE_FLOOR if protect else 0)))


# Exclude broad matches such as "time" in a page about planners. These are
# retrieval terms only; both semantic passes must still approve each excerpt.
FOCUS = {
    'coupletalk': r'communicat|listen|understand|partner|conversat|feeling|express|ask|reflect|attent|clarif|respond|interrupt',
    'proteinchoices': r'protein|lentil|legume|bean|nut[s ]|seed|dairy|tofu|soy|chickpea|fish|meat|egg',
    'familymeals': r'family meal|eat together|meal.?time|dinner|conversation|table|shared meal|eating together',
    'mediaplan': r'screen|family media|device|digital|media use|tech.free|online|phone',
    'roommates': r'roommate|chore|clean|guest|quiet|visitor|noise|shared space',
    'notesmethod': r'notes?|cornell|cue column|summari|recall|recite',
    'houseplants': r'water|drain|moist|soil|dry|root rot',
    'shoppinglist': r'grocery|list|wast|plan|pantry|leftover|buy|shop',
    'partneranxiety': r'partner|someone|loved one|listen|support (?:them|a friend)|ask (?:them|how)|reassur|pressure|their (?:choice|decision)|help (?:them|someone)',
    'bullytalk': r'bull(?:y|ied|ies)|listen|report|child tells|take .*seriously|blame',
    'speaking': r'speech|speak|presentation|rehears|audience|practise|practice',
    'fishing': r'release|fish|hook|tackle|angler|gills',
    'produce': r'produce|vegetable|fruit|rinse|pre.?washed|scrub',
    'breaks': r'distract|breaks?\b|focus|concentrat|interrupt|attention|notification|multitask|pomodoro|rest period',
    'outdoorwalk': r'walk|stroll|pedometer|footpath|hiking|hike|trail|outdoor',
    'goals': r'goal|habit|setback|relaps|routine|motivat|progress|barrier|obstacle|action plan',
    'sleepdiary': r'insomnia|symptom|diary|doctor|provider|daytime|tired|fatigue|drows|trouble sleeping|sleep disorder|sleep problem',
    'timeaudit': r'time log|track|priorit|record|monitor|delegat|urgent|time audit|spend|spent',
    'bodylanguage': r'non.?verbal|gesture|facial|posture|tone|body language|eye contact|expression|signal|cue|clarif|misunderstand|assum',
    'needs': r'communicat|listen|blam|request|partner|discuss|express|conversat|critici|conflict',
}


def balanced_limit(unique,limit=24):
    """Reserve space for institutions arriving late without changing source IDs in-place."""
    if len(unique)<=limit:
        return unique
    groups=defaultdict(list)
    for i,row in enumerate(unique):
        groups[institution(row['url'])].append(i)
    order=sorted((rank,i) for group in groups.values() for rank,i in enumerate(group))
    return [unique[i] for i in sorted(i for _,i in order[:limit])]


def ranked(q,pages,accepted,skip,*,whole=False):
    from engine8 import tokens
    from precision822 import score as precision, intent, local_signal
    terms = set(tokens(q))
    anchors={w[:5] for w in terms if len(w)>=5 and w not in ('their','about','without','every','through','during','first')}
    focus=None
    thematic=None
    from topic814 import tasks
    profile=dict(question=q)
    for task in json.loads(Path(__file__).with_name('tasks82.json').read_text())+tasks():
        if task['question']==q:
            profile=task
            terms.update(task.get('terms85') or [])
            if task['guide'].startswith('auto'):
                # A retrieval vocabulary is not an ordered phrase.
                thematic={w.lower().rstrip('s') for w in task['terms85'] if len(w)>=4}
                # On a page devoted to this subject, practical steps often omit
                # the heading noun. Retain full context for both semantic checks.
            if task.get('guide') in FOCUS:
                focus=re.compile(r'\b(?:'+FOCUS[task['guide']]+')',re.I)
            break
    terms -= set('your they that them have this will more keep putting through'.split())
    terms.update(w[:5] for w in list(terms) if len(w)>=7)
    match = re.compile(r'\b(?:'+ '|'.join(map(re.escape,sorted(terms, key=len,reverse=True))) +')', re.I)
    counts = Counter(institution(x['url']) for x in accepted)
    pool = []
    previous=[' '.join(t.casefold().split()) for _,t in skip]
    dialogue=whole and thematic and intent(q)[1]
    for url,page in pages.items():
        dedicated=False
        if thematic:
            from supply819 import topical
            if (whole and not topical(page,anchors,thematic)
                    and not any(r['url']==url for r in accepted)
                    and not (dialogue and any(precision(q,t)>=2 for t in evidence818.passages(page)))):
                continue
            hits=[w.rstrip('s') for w in re.findall('[a-z]{4,}',page[:1400].lower()) if w.rstrip('s') in thematic]
            dedicated=len(hits)>=4 and len(set(hits))>=2 and any(w[:5] in anchors for w in hits)
        for t in (evidence818.passages(page) if whole else metrics.passages(page)):
            if not eligible(t) or NAV.search(t) or (url,t) in skip:
                continue
            score=metrics.score(t,match,anchors) if terms else 0
            if dialogue:
                # Require a local conversational action or relevant context. Never
                # credit surrounding paragraphs as part of the candidate.
                level=precision(q,t)
                if not level:
                    continue
                score=max(score,level)
            elif whole and thematic and accepted and not dedicated and not any(metrics.anchor_pattern(a).search(t.lower()) for a in anchors):
                continue
            if whole and thematic and not dialogue:
                # A page-wide match is not a local instruction. Deprioritize
                # generic prose but retain contextual exceptions and short steps.
                level=local_signal(q,t,dedicated)
                if not level:
                    continue
                if score or level>=2:
                    score+=level*4
            if dedicated and not score and metrics.practical(t) and len(t.split())>=12:
                score=1
            if focus:
                direct=focus.findall(t)
                if not direct:
                    continue
                score+=4*len(set(w.lower() for w in direct))
            if whole and not score and os.getenv('RESEARCH_STOCK')=='true':
                from relevance823 import contextual
                if contextual(profile,t):
                    score=1
            if score and not metrics.overlaps(t,previous):
                pool.append((-score,not 12<=len(t.split())<=60,url,t))
    seen = {re.sub(r'\W+',' ',t.lower()) for _,t in skip}
    groups = defaultdict(list)
    for _,_,u,t in sorted(pool):
        key = re.sub(r'\W+',' ',t.lower())
        if key not in seen:
            groups[institution(u)].append((u,t))
            seen.add(key)
    result = []
    import supply819
    history=supply819.history() if whole else {}
    while groups:
        # Favor missing institutions without excluding high-relevance material.
        for org in sorted(groups,key=lambda k:(counts[k],-supply819.quality(history,k))):
            take=2 if accepted and counts[org]==0 and len(counts)<3 else 1
            result.extend(groups[org][:take])
            del groups[org][:take]
            if not groups[org]:
                del groups[org]
    if whole and os.getenv('RESEARCH_STOCK')=='true':
        from intelligence8242 import select
        flow.rank(q,pages,result,accepted,skip)
        result=select(profile,result,accepted,skip,pages)
    if len(accepted)>=15 and len(counts)<3:
        if whole and os.getenv('RESEARCH_STOCK')=='true':
            from conversion8233 import fresh
            import hybrid816
            spent_path=hybrid816.ROOT/budget.identity(q)/'spent.json'
            spent=set(json.loads(spent_path.read_text())) if spent_path.exists() else set()
            leads=list(fresh(profile,result,accepted,skip))
            remaining=[(u,t) for u,t in leads if not hybrid816.spent_text(t,spent)]
            known_orgs={institution(x['url']) for x in accepted}
            independent=[pair for pair in result if institution(pair[0]) not in known_orgs]
            flow.cut(q,'institution',result,independent,pages,'existing_provider')
            flow.cut(q,'provider',independent,leads,pages,'syndication_or_near_duplicate')
            flow.cut(q,'novel',leads,remaining,pages,'spent_duplicate')
            return remaining
        return [(u,t) for u,t in result if institution(u) not in counts]
    return inventory820.high_signal(q,result,accepted) if whole else result


def key_is_context_checked(key):
    return (ROOT/'context894'/key).is_file()


def original_paragraphs(pages,entries):
    contexts={}
    for k,(u,t) in entries.items():
        matches={line.strip() for line in pages[u].splitlines() if t in line}
        if t in matches:
            continue
        if len(matches)!=1:
            raise ServicePaused('Ambiguous or missing excerpt context')
        contexts[k]=matches.pop()
    return contexts


class CheckpointConflict(ServicePaused):
    """A local research conflict must not suppress independent candidates."""


def restore(q,pages):
    pages = {u:p for u,p in pages.items() if r.allowed(u)}
    model = os.getenv('GEMINI_MODEL','default')
    keys, cached = {}, []
    registry=json.loads(db.REGISTRY.read_text()) if db.REGISTRY.exists() else {}
    for url,page in pages.items():
        key,texts = db.lookup(q,url,page,model)
        if not texts and key not in registry and registry:
            for record in sorted(registry.values(),key=lambda v:-v.get('time',0)):
                if record.get('url')==url:
                    texts=inventory820.unchanged(record,q,url,page,model)
                    if texts:
                        break
        keys[url] = key
        live = {line.strip() for line in page.splitlines()} | (set(metrics.passages(page)) if key_is_context_checked(key) else set())
        cached.extend(dict(url=url,excerpt=t,checked=datetime.date.today().isoformat())
                      for t in texts if t in live and eligible(t) and not NAV.search(t))
    rows = balanced_limit(r.dedupe(cached))
    path = ROOT/budget.identity(q)/'current.json'
    revalidate=path.with_name('revalidation.json').exists()
    if revalidate:
        path=path.with_name('revalidation.json')
        # Only entries independently recorded on this branch can be reused.
        prior=json.loads(path.read_text())
        permitted={(x['url'],x['excerpt']) for x in prior['verified']}
        cached=[x for x in cached if (x['url'],x['excerpt']) in permitted]
        rows=balanced_limit(r.dedupe(cached))
    old = json.loads(path.read_text()) if path.exists() else {}
    seen, pending = set(), {}
    if (old.get('question')==q and (old.get('keys')==keys or old.get('pending_sha256'))
            and 0<=time.time()-old['created']<7*86400):
        try:
            if 'pending_sha256' in old and old['pending_sha256'] != audit895.pending_digest(old):
                raise CheckpointConflict('Research checkpoint digest mismatch')
            # Page keys cover the question, URL, full text, model and audit policy.
            # Preserve a pending batch only as a whole. Changed inputs must go
            # back through selection; never suppress them using stale seen IDs.
            stable = {u for u,key in keys.items() if old['keys'].get(u)==key}
            approved = {(x['url'],x['excerpt']) for x in cached}
            saved = {(x['url'],x['excerpt']) for x in old.get('verified',[]) if x['url'] in stable}
            if not saved <= approved:
                if revalidate or 'verified_sha256' in old:
                    raise CheckpointConflict('Research checkpoint missing verified registry entries')
                # Preserve a pre-8.9.7 conflict intact. Quarantine all its
                # decisions; restart selection from live pages, same ledger.
                branch=path.with_name('revalidation.json')
                return pages,keys,[],[],branch,dict(created=time.time()),set(),{}
            if 'verified_sha256' in old and old['verified_sha256'] != audit895.digest(old['verified']):
                raise CheckpointConflict('Verified research digest mismatch')
            seen = {(u,t) for u,t in old['seen'] if u in stable}
            if old['keys']!=keys and any(u not in stable for u,t in old['pending'].values()):
                seen.difference_update(map(tuple,old['pending'].values()))
                return pages,keys,cached,rows,path,old,seen,{}
            for k,(u,t) in old['pending'].items():
                if (u,t) in approved or (u,t) in pending.values():
                    raise CheckpointConflict('Repeated or already verified pending excerpt')
                if (not k.isdecimal() or not 1<=int(k)<=48 or str(int(k))!=k or (u,t) not in seen or u not in pages
                        or not eligible(t) or NAV.search(t)
                        or t not in set(metrics.passages(pages[u])) | set(map(str.strip,pages[u].splitlines()))):
                    raise CheckpointConflict('Invalid pending excerpt or lost context')
                pending[k]=(u,t)
            original_paragraphs(pages,pending)
        except (KeyError,ValueError,TypeError,AttributeError):
            raise CheckpointConflict('Malformed research checkpoint') from None
    else:
        old = dict(created=time.time())
    return pages,keys,cached,rows,path,old,seen,pending


AUDIT_LIMIT=18


def audit_window(pending,rows,limit=AUDIT_LIMIT):
    """Preserve sparse IDs and favor institutions absent from verified evidence."""
    if len(pending)<=limit:
        return pending.copy()
    counts=Counter(institution(row['url']) for row in rows)
    groups=defaultdict(list)
    for key,(url,text) in pending.items():
        groups[institution(url)].append(key)
    chosen={}
    while groups and len(chosen)<limit:
        host=min(groups,key=lambda name:counts[name])
        key=groups[host].pop(0)
        chosen[key]=pending[key]
        counts[host]+=1
        if not groups[host]:
            del groups[host]
    return chosen


def diversity_pool(pool,rows):
    """Once volume is sufficient, spend screening calls on missing institutions."""
    known=orgs(rows)
    if rows and len(rows)<15 and len(known)<3 and len(pool)>32:
        missing=[(u,t) for u,t in pool if institution(u) not in known]
        if missing:
            # Reserve half of the next screen for as-yet unrepresented institutions.
            priority=missing[:min(24,max(1,len(pool)//2))]
            return priority+[item for item in pool if item not in priority]
    if len(rows)>=15 and len(known)<3 and sum(len(e['excerpt'].split()) for e in rows)>=180:
        return [(u,t) for u,t in pool if institution(u) not in known]
    return pool


def local_instruction(q,text):
    """Only corroborate imperative guidance in one screened sentence."""
    from intelligence8242 import answer
    from precision822 import different_audience, intent, NAV
    from relevance823 import VERB, concepts
    if NAV.search(text) or intent(q)[1]:
        return False
    focus=intent(q)[0] & concepts(q)
    for line in re.split(r'(?<=[.!?])\s+',text):
        if not VERB.match(line) or len(focus & concepts(line))<2 or different_audience(q,line):
            continue
        signal=answer(dict(question=q),line)
        if signal and signal['action']==VERB.match(line).group().lower():
            return True
    return False


def trial_pairs(direct,old,rows):
    import hybrid816
    from intelligence8242 import key
    past={key(t) for _,t in old.get('seen',[])}
    return [(u,t) for u,t in hybrid816.independent_pairs(direct,old,rows) if key(t) not in past]


def trial_leads(q,pool,rows):
    """Same forecast and submission criteria on already screened stock."""
    stock=os.getenv('RESEARCH_STOCK')=='true'
    if stock and len(rows)>=15 and len(orgs(rows))<3 and sum(len(x['excerpt'].split()) for x in rows)>=180:
        return pool
    direct=set(review822.direct(q,pool))
    from relevance823 import contextual
    return [(u,t) for u,t in pool if (u,t) in direct or (stock and (contextual(dict(question=q),t) or local_instruction(q,t)))]


def first_screen(q,pages,pool,rows,reserve):
    need = max(0,15-len(rows))
    instruction = audit895.VERDICT_PREFIX+review822.POLICY+'Shortlist for independent audit. '
    entries = {str(i):pair for i,pair in enumerate(pool[:min(48,max(32,need*4))],1)}
    return next(batches(q,entries,instruction,
        prior=review822.comparison_set(entries,rows) if reserve else (),contexts=original_paragraphs(pages,entries),
        nearby=review822.surroundings(pages,entries) if reserve else None))


def capacity(pool,rows):
    # Reserve space for restored rows under balanced_limit.
    if (os.getenv('RESEARCH_STOCK')=='true' and 15<=len(rows)<24
            and len(orgs(rows))<3 and sum(len(x['excerpt'].split()) for x in rows)>=180):
        return pool[:24-len(rows)]
    return pool


def potential(q,pages):
    pages,keys,cached,rows,_,old,seen,pending=restore(q,pages)
    rows=evidence818.trusted(rows,pages)
    ranked_pairs=ranked(q,pages,rows,seen|{(x['url'],x['excerpt']) for x in cached+rows},whole=True)
    if os.getenv('RESEARCH_STOCK')=='true':
        ranked_pairs=diversity_pool(ranked_pairs,rows)
    pool=list(evidence818.distinct(ranked_pairs))
    flow.cut(q,'potential',ranked_pairs,pool,pages,'near_duplicate')
    slots=remaining(q,protect=os.getenv('GITHUB_ACTIONS')=='true')[1]
    unbounded=pool
    limited=capacity(pool,rows)
    if len(limited)!=len(pool):
        flow.cut(q,'capacity',pool,limited,pages,'restored_row_limit')
        pool=limited
    waiting=[dict(url=u,excerpt=t) for u,t in pending.values()]
    untested=[dict(url=u,excerpt=t) for u,t in pool]
    audits=(len(waiting)+AUDIT_LIMIT-1)//AUDIT_LIMIT
    reach_waiting=[dict(url=u,excerpt=t) for u,t in audit_window(pending,rows,slots*AUDIT_LIMIT).values()]
    reachable=untested[:max(0,slots-audits)//2*48]
    # A candidate may share a near-identical fact with a different institution.
    # Count the first instance only. None of these forecasts modifies verified rows.
    possible=r.dedupe(rows+reach_waiting+reachable)
    feasible=len(orgs(possible))>=3 and len(possible)>=15 and sum(len(x['excerpt'].split()) for x in possible)>=180
    if not (r.sufficient(rows) and len(orgs(rows))>=3):
        feasible=feasible and slots>0 and (bool(pending) or bool(pool) and slots>=2)
    stalled=old.get('keys')==keys and metrics.stalled(old.get('events',[]))
    # Upper bound only: a pending item is never inserted into verified rows.
    first=rows+[dict(url=u,excerpt=t) for u,t in audit_window(pending,rows).values()]
    first=r.dedupe(first)
    one=bool(slots and pending and len(first)>=15 and len(orgs(first))>=3
             and sum(len(x['excerpt'].split()) for x in first)>=180)
    # Interrupted batches have unknown yield. Count only completed screens.
    # Page keys govern evidence validity, not the cost history of this question.
    previous=old.get('events',[]) if old.get('question')==q else []
    screened=sum(e.get('items',0) for e in previous
                 if e.get('stage')=='source_check' and e.get('status')=='response')
    interrupted=(old.get('events') or [{}])[-1].get('status')=='interrupted'
    weak=(screened>=32 or metrics.stalled(previous)) and not pending and not interrupted and not any(
        e.get('new') for e in previous)
    # Conversion pairs already passed local guidance, mirror, history and
    # independent-provider checks in ranked(). Do not discard them by using
    # a second generic keyword heuristic for the forecast or trial.
    closing=(os.getenv('RESEARCH_STOCK')=='true' and len(rows)>=15 and len(orgs(rows))<3
             and sum(len(x['excerpt'].split()) for x in rows)>=180)
    stock=os.getenv('RESEARCH_STOCK')=='true'
    direct_supply=trial_leads(q,pool,rows)
    flow.cut(q,'direct',pool,direct_supply,pages,'legacy_score')
    if closing:
        from admission8234 import trace_pairs
        trace_pairs(q,'potential',pool)
    # A previously barren run needs a real new, relevant supply, not a changed URL.
    if weak and not r.sufficient(rows) and len(direct_supply)<max(1,15-len(rows)):
        feasible=False
    useful=[x for x in reachable if metrics.practical(x['excerpt'])]
    screen=metrics.distribution(rows+reach_waiting+[x for x in reachable[:48] if metrics.practical(x["excerpt"])])
    prior=metrics.prior_yield(previous)
    import math
    minimum=0 if r.sufficient(rows) and len(orgs(rows))>=3 else (1 if one else 2)
    # Used for stock admission, never for evidence approval.
    rate=None if closing else prior['per_response']
    estimate=max(minimum,math.ceil(max(0,15-len(rows))/rate)) if rate else minimum
    focus_terms={w[:5] for w in re.findall('[a-z]{5,}',q.lower()) if w not in
                 ('which','where','there','their','should','every','before','after','about','without','through','while','adults')}
    direct=metrics.distribution([x for x in useful if sum(bool(metrics.anchor_pattern(t).search(x['excerpt'].lower())) for t in focus_terms)>=2])
    import hybrid816 as hybrid
    complete=r.sufficient(rows) and len(orgs(rows))>=3
    from precision822 import intent
    supply=([dict(url=u,excerpt=t) for u,t in direct_supply] if intent(q)[1] else
            [x for x in untested if metrics.practical(x["excerpt"])])
    # After an empty funnel, only fresh direct passages may reopen the topic.
    leads=[dict(url=u,excerpt=t) for u,t in direct_supply] if weak else supply
    if stock and not closing:
        # Preserve corroborated contextual instructions through the practical gate.
        direct_set=set(direct_supply)
        dialogue=intent(q)[1]
        leads=[dict(url=u,excerpt=t) for u,t in pool if (u,t) in direct_set or
               (not weak and not dialogue and metrics.practical(t))]
        supply=leads
    fresh=hybrid.fresh_supply(q,leads,len(rows),pending,interrupted)
    trial_input=direct_supply if unbounded is pool else trial_leads(q,unbounded,rows)
    trials=trial_pairs(trial_input,old,rows)
    if stock:
        flow.cut(q,'novelty_gate',trial_input,trials,pages,'prior_provider_or_duplicate')
        if trials:
            # A trial buys exactly one first-pass batch. Include the same
            # byte, context and document boundaries as collect().
            from resilience import ServicePaused
            try:
                batch,_=first_screen(q,pages,capacity(trials,rows),rows,True)
            except ServicePaused:
                batch={}
            flow.cut(q,'trial_window',trials,batch.values(),pages,'row_or_screen_limit')
            trials=list(batch.values())
    if closing:
        # One unseen instruction can close the last institution gap. The
        # normal feasibility, budget, trial, and two audit gates still apply.
        fresh=bool(pool or pending)
        supply=untested
    feasible=feasible and (complete or fresh)
    fresh_direct,fresh_orgs=len(trials),len({institution(u) for u,_ in trials})
    trial_rows=r.dedupe(rows+[dict(url=u,excerpt=t) for u,t in trials])
    trial_complete=(len(trial_rows)>=15 and len(orgs(trial_rows))>=3
                    and sum(len(x['excerpt'].split()) for x in trial_rows)>=180)
    last=next((e for e in reversed(previous) if e.get('status')=='response'),{})
    empty_batch=(last.get('stage')=='source_check' and last.get('selected')==0
                 and last.get('items',0)>=24)
    conversion_leads=0
    if os.getenv('RESEARCH_STOCK')=='true' and len(rows)>=15 and len(orgs(rows))<3:
        conversion_leads=len(orgs(reachable)-orgs(rows))
    stop=('budget' if slots<(1 if pending else 2) else 'spent_or_no_new_supply' if not fresh else
          'institution_gap' if len(orgs(possible))<3 else 'evidence_gap' if len(possible)<15 else
          'word_gap' if sum(len(r['excerpt'].split()) for r in possible)<180 else 'low_yield_or_capacity')
    return dict(trial_complete=trial_complete if stock else True,verified_words=sum(len(x['excerpt'].split()) for x in rows),stop=stop if not feasible else None,conversion_leads=conversion_leads,fresh_direct=fresh_direct,fresh_orgs=fresh_orgs,empty_batch=empty_batch,
                high_signal=len(direct_supply),signal_by_org=dict(Counter(institution(u) for u,_ in direct_supply)),
                sufficient=complete,interrupted=interrupted,direct_candidates=sum(direct.values()),
                supply_hashes=sorted({h for x in supply for h in hybrid.supply_keys(x['excerpt'])}),
                direct_orgs=sum(n>=2 for n in direct.values()),accessible_orgs=len({institution(u) for u in pages}),live_pages=len(pages),
                distinct_potential=len(possible),estimated_requests=estimate,
                estimate_basis='prior_yield' if rate else 'minimum',screen_depth=sum(n>=2 for n in screen.values()),prior=prior,practical_orgs=len(orgs(useful)),
                explainable=sum(len(x['excerpt'].split())>=15 for x in useful),
                practical_candidates=len(useful),low_yield=weak,verified=len(rows),institutions=len(orgs(rows)),remaining=len(pool),
                stalled=stalled,one_audit_possible=one,
                slots=slots,verified_by_org=metrics.distribution(rows),
                waiting_by_org=metrics.distribution(waiting),untested_by_org=metrics.distribution(untested),
                reachable=len(reachable),potential_orgs=len(orgs(possible)),pending=len(pending),possible=feasible)


def depth_budget(q,*,outlined=False):
    # After the first plan: one extension, three chunks, two reviews, three photo calls and one spare.
    reserve=10 if outlined else 12
    state=budget.read()
    run=os.getenv('GITHUB_RUN_ID','local')+'/'+os.getenv('GITHUB_RUN_ATTEMPT','1')
    used=state.get('manuscripts',{}).get(budget.identity(q),{}).get('total',0)
    daily=min(400,int(os.getenv('GEMINI_DAILY_CAP') or 400))
    return min(22-state.get('runs',{}).get(run,[0])[0],32-used,daily-sum(state['stages'].values()))>=reserve


def candidate_slots(cap, logical, start, usage):
    # Retries debit the ledger inside generate(). Re-read it after screening.
    spent, available = usage
    return min(available, cap-max(logical,spent-start))


def candidate_cap(initial,available,verified,institutions,pending):
    # A pending screen earns one audit, never an unlimited new search.
    if institutions>=2 and verified>=12:
        return available
    if verified+pending>=15 and pending:
        return min(available,initial+1)
    return initial


def productive_cap(initial,left,verified,org_count,pending,reused,events):
    cap=candidate_cap(initial,left,verified,org_count,pending)
    # One more screen/audit pair only after substantial gains and lost transport.
    # The original request count and the writing reserve still bound both calls.
    if (9<=verified<12 and org_count>=3 and verified-reused>=6 and
            any(e.get('status')=='interrupted' for e in events)):
        return max(cap,min(left,initial+2))
    return cap


def collect(q,pages,generate,log,reserve=False,*,mode=None):
    depth_audited=False
    pages,keys,cached,rows,path,old,seen,pending=restore(q,pages)
    if reserve:
        rows=evidence818.trusted(rows,pages)
    initial_pairs={(x['url'],x['excerpt']) for x in rows}
    loss=Counter()
    for x in old.get('verified',[]):
        u=x['url']
        if (u,x['excerpt']) not in initial_pairs:
            loss['page_missing' if u not in pages else 'page_changed' if keys[u]!=old['keys'].get(u) else 'filtered']+=1
    screened_text=set()
    potential_count=0
    restored=len(pending)
    start,left = remaining(q,protect=reserve)
    if os.getenv('GITHUB_ACTIONS')=='true':
        Path('output').mkdir(exist_ok=True)
    reused = len(rows)
    initial = cap = min(left,6 if reused or pending else 4)
    events=[]
    requests = 0
    run = os.getenv('GITHUB_RUN_ID','local')+'-'+os.getenv('GITHUB_RUN_ATTEMPT','1')
    def save():
        payload = dict(question=q,created=old['created'],keys=keys,seen=sorted(seen),
                       pending=pending,verified=rows,events=events,calls=remaining(q)[0]-start,run=run)
        payload['verified_sha256']=audit895.digest(rows)
        payload['pending_sha256']=audit895.pending_digest(payload)
        budget.atomic(path.with_name(run+'.json'),payload)
        budget.atomic(path,payload)
    def ask(group,prompt,stage):
        nonlocal requests
        requests += 1
        if os.getenv('GITHUB_ACTIONS')=='true':
            with Path('output/batches.jsonl').open('a') as f:
                print(json.dumps(dict(stage=stage,items=len(group),prompt_bytes=len(prompt.encode()))),file=f)
        distribution=metrics.distribution([dict(url=u) for u,_ in group.values()])
        before=remaining(q)[0]
        flow.observe(q,stage,group.values(),pages,'interrupted')
        try:
            result=generate(prompt,stage)
        finally:
            after=remaining(q)[0]
            from admission8234 import batch
            batch(q,stage,group,after-before)
            for n in range(before+1,after+1):
                events.append(dict(request=n,stage=stage,items=len(group),submitted_by_org=distribution,new=0,status='interrupted'))
        record=dict(attempts=after-before,stage=stage,items=len(group),submitted_by_org=distribution,new=0,status='response',request=after if after>before else None)
        if after>before:
            events[-1]=record
        else:
            events.append(record)
        if os.getenv('RESEARCH_STOCK')=='true' and os.getenv('GITHUB_RUN_ID'):
            from intelligence8242 import record as log_screen
            log_screen(q,pages,group,stage,result)
            from focus822 import archive
            archive(prompt,result,stage,pages)
        record.update(review822.diagnostics(group,result,group.keys() & set(result['excerpts']),stage=='excerpts',q))
        return result
    try:
        from writing811 import needs_depth
        while True:
            if mode=='trial' and requests>=2:
                break
            if r.sufficient(rows) and len(orgs(rows))>=3:
                if reserve and os.getenv('RESEARCH_STOCK')=='true' and reused>=15:
                    break
                # A single supplemental pass over already downloaded material.
                # Prefer pending IDs, never resubmit previously screened excerpts.
                from runtime812 import retry_pressure
                if retry_pressure() or (remaining(q)[0]>start and (len(rows)>=18 or not pending)):
                    break
                if depth_audited or (reused>=15 and not requests) or not depth_budget(q):
                    break
                if reserve:
                    if len(rows)>=21 or remaining(q)[1]<(1 if pending else 2):
                        break
                elif not pending or not needs_depth(rows):
                    break
                depth_audited=True
            if reserve:
                slots=evidence818.opportunities(rows,reused,pending,events,remaining(q,protect=True)[1])
                cap=requests+slots
            else:
                cap=productive_cap(initial,left,len(rows),len(orgs(rows)),len(pending),reused,events)
                slots = candidate_slots(cap,requests,start,remaining(q))
            if slots<1:
                break
            if not pending:
                # A budget exception buys only one screen and its independent audit.
                if mode=='audit' or (mode=='trial' and requests):
                    break
                # On a resumed low-yield topic stop after one completed empty
                # audit instead of paying for a second screen of weaker matches.
                if reused and len(rows)==reused and any(
                        e.get('stage')=='excerpts' and e.get('status')=='response'
                        and e.get('new')==0 for e in events):
                    break
                if not rows and not pending and metrics.prior_yield(events)['audited'] and any(
                    e.get('stage')=='source_check' and e.get('status')=='response'
                    and e.get('items',0)>=32 and e.get('selected',2)<=1 for e in events):
                    break
                if metrics.stalled(events):
                    break
                if slots<2:
                    break
                skip = seen | {(x['url'],x['excerpt']) for x in cached+rows}
                pool = diversity_pool(ranked(q,pages,rows,skip,whole=reserve),rows)
                if reserve:
                    pool=list(evidence818.distinct(pool))
                    if mode=='trial':
                        before_trial=pool
                        pool=trial_pairs(trial_leads(q,pool,rows),old,rows)
                        flow.cut(q,"trial",before_trial,pool,pages,"prior_provider_or_duplicate")
                    pool=capacity(pool,rows)
                    potential_count=max(potential_count,len(pool))
                    slots=evidence818.opportunities(rows,reused,pending,events,slots,pool)
                    if slots<2:
                        break
                possible = r.dedupe(rows+[dict(url=u,excerpt=t) for u,t in pool[:(slots//2)*48]])
                if requests>=4 and len(rows)-reused<=1:
                    break
                if (not pool or len(possible)<15 or len(orgs(possible))<3
                        or sum(len(x['excerpt'].split()) for x in possible)<180):
                    break
                group,prompt = first_screen(q,pages,pool,rows,reserve)
                result = ask(group,prompt,'source_check')
                seen.update(group.values())
                screened_text.update(t for _,t in group.values())
                if result['status']=='READY FOR REVIEW' and not result.get('blockers'):
                    pending = {k:v for k,v in group.items() if k in result['excerpts']}
                flow.verdict(q,'source_check',group,pending,result,pages)
                if os.getenv('GITHUB_ACTIONS')=='true':
                    import supply819
                    supply819.record(group,'source_check',events[-1]['attempts'],pending,
                                     reasons=review822.reasons(result))
                events[-1].update(selected=len(pending),rejections=metrics.rejection_counts(result,group,set(pending)))
                save()
                if not pending:
                    if reused and reserve and len(group)>=24 and not events[-1]['selected']:
                        # No actionable leads in the strongest batch of a previously
                        # researched topic. Do not charge for its weaker tail.
                        break
                    continue
            prior=[x['excerpt'] for x in rows]
            instruction=audit895.VERDICT_PREFIX+review822.POLICY+'Independently audit each entry. '
            window=audit_window(pending,rows)
            contexts=original_paragraphs(pages,window)
            instruction+=(' Compare split excerpts to original_paragraphs by ID. Reject an excerpt if it omits '
                          'a qualification, exception, intended audience, timing or prerequisite from the original. '
                          'Only the excerpt itself may support the advice. ')
            group,prompt = next(batches(q,window,instruction,prior=prior,contexts=contexts,
                nearby=review822.surroundings(pages,window) if reserve else None))
            audit_room=remaining(q,protect=True)[1] if reserve else candidate_slots(cap,requests,start,remaining(q))
            if audit_room<1:
                break
            result=ask(group,prompt,'excerpts')
            ids=group.keys() & set(result['excerpts'])
            ids.difference_update(x.get('id') for x in result.get('rejections',[])
                                  if isinstance(x,dict) and isinstance(x.get('id'),str))
            audited=[group[i] for i in ids]
            flow.verdict(q,'excerpts',group,ids,result,pages)
            before=len(rows)
            prior_pairs={(x["url"],x["excerpt"]) for x in rows}
            print('::notice::'+json.dumps(dict(shortlist=len(group),accepted=len(ids & group.keys()))))
            prior_text=[' '.join(x['excerpt'].casefold().split()) for x in rows]
            for k,(url,t) in group.items():
                del pending[k]
                if k in ids and not metrics.overlaps(t,prior_text):
                    prior_text.append(' '.join(t.casefold().split()))
                    rows.append(dict(url=url,excerpt=t,checked=datetime.date.today().isoformat()))
            unique=r.dedupe(rows)
            rows=balanced_limit(evidence818.trusted(unique,pages) if reserve else unique)
            if os.getenv('GITHUB_ACTIONS')=='true':
                import supply819
                fresh={(x['url'],x['excerpt']) for x in rows}-prior_pairs
                flow.cut(q,'registered',audited,set(audited)&fresh,pages,'duplicate_or_integrity')
                kept={k for k,pair in group.items() if pair in fresh}
                dup={x.get('id') for x in result.get('rejections',[]) if isinstance(x,dict)
                     and x.get('reason')=='duplicate' and isinstance(x.get('id'),str)}
                supply819.record(group,'excerpts',events[-1]['attempts'],kept,dup,review822.reasons(result))
            events[-1].update(context_checks=len(group.keys() & contexts.keys()),accepted=len(ids),distribution=metrics.distribution(rows),duplicates=before+len(ids)-len(unique),
                              overflow=len(unique)-len(rows),new=sum((x["url"],x["excerpt"]) not in prior_pairs for x in rows),
                              rejections=metrics.rejection_counts(result,group,ids))
            for u,key in keys.items():
                texts = list(dict.fromkeys(x['excerpt'] for x in cached+rows if x['url']==u))
                if any((u,t) in group.values() for t in texts):
                    db.store(key,q,u,texts,page=pages[u],model=os.getenv('GEMINI_MODEL','default'))
                    budget.atomic(ROOT/'context894'/key,True)
            save()
    finally:
        save()
        stats = dict(targeted=budget.identity(q)[:10],reused=reused,cap=cap,
                     calls=remaining(q)[0]-start,verified=len(rows),institutions=len(orgs(rows)),
                     words=sum(len(x['excerpt'].split()) for x in rows))
        stats.update(logical_responses=sum(e['status']=='response' for e in events),
                     interrupted_attempts=sum(e['status']=='interrupted' for e in events))
        stats.update(pending_count=len(pending),yield_summary=metrics.prior_yield(events),restored_pending=restored,distribution=metrics.distribution(rows),pages=len(pages))
        for record in events:
            metrics.event(dict(targeted=stats['targeted'],**{k:v for k,v in record.items() if k not in ('decisions','review_ids')}))
        if os.getenv('GITHUB_ACTIONS')=='true':
            inventory820.log(q,events,rows,initial_pairs,potential_count,loss)
        print('::notice::'+json.dumps(stats))
        if reserve:
            from hybrid816 import supply_keys
            stats['_screened']=sorted({h for t in screened_text for h in supply_keys(t)})
        log.append(stats)
    return rows
