"""Rank answerable reader tasks and retain an independent publication history."""
import os
import json
import re
from collections import Counter
from pathlib import Path
from quality import similar
from source_first import institution

ROOT = Path(__file__).parent
PRIOR = [
    'What can and cannot go into a home compost pile?',
    'How can beginners start seeds indoors and transplant seedlings outdoors?',
    'How can beginners plan the layout and planting schedule for their first vegetable garden?',
]
# Metadata review of run 48951624496 identified an existing Blogger article.
KNOWN_OVERLAP = ['What belongs in a household emergency supply kit and how should you store drinking water?']
OVERLAPS = Path('checkpoint/overlap-questions.json')


def excluded():
    return KNOWN_OVERLAP + (json.loads(OVERLAPS.read_text()) if OVERLAPS.exists() else [])


def exclude(question):
    from budget82 import atomic
    from resume82 import FILE
    atomic(OVERLAPS,list(dict.fromkeys(excluded()+[question]))[-500:])
    FILE.unlink(missing_ok=True)


FAMILIES = {
    'application skills': r'(?=.*\b(?:cover letters?|resumes?|cvs?)\b)(?=.*\b(?:strengths?|skills?|qualifications?|experience|abilities)\b)',
    'outage food': r'(power outage|blackout|power cut).*(food|fridge|refrigerat)|(food|fridge|refrigerat).*(power outage|blackout|power cut)',
    'sleep environment': r'bedtime|wind.down|sleep.friendly|evening routine.*sleep',
    'pollinators': r'pollinator|bees and butterflies',
    'compost': r'compost',
    'seed starting': r'start.*seed|seed.*indoors|transplant.*seedling',
    'garden planning': r'(vegetable garden|garden layout|planting schedule)',
    'birdbath water care': r'(?=.*\bbird[ -]?baths?\b)(?=.*\b(?:fresh water|clean water|water clean|water fresh)\b)',
    'bird feeding': r'bird.*feed|feed.*bird',
    'studying': r'study|studying|exam prep|flashcard',
    'family communication': r'active listen|listen.*child|communicat.*child|parent.child communication',
    'emergency supplies': r'emergency.*(kit|suppl)|disaster.*kit',
    'water conservation': r'sav.*water|water.*sav|water.*conserv|reduc.*water',
}

def family(text):
    return next((k for k,v in FAMILIES.items() if re.search(v,text or '',re.I)), None)

def duplicate(question, existing):
    group = family(question)
    for post in existing:
        for title in (post.get('title'), post.get('question')):
            if title and (similar(question,title) or (group and group==family(title))):
                return True
    return False

def terms(text):
    return {w.rstrip('s') for w in re.findall('[a-z]{4,}',text.lower())} - set('with from your what when should that about have make family'.split())

def rank(items, existing, signals, state, now):
    catalogue = json.loads((ROOT/'tasks82.json').read_text())
    guides = json.loads((ROOT/'guides82.json').read_text())
    prior = existing + [{'title':q} for q in PRIOR+excluded()]
    categories = [p['category'] for p in existing if p.get('category')][-20:]
    counts = Counter(categories)
    queries = [terms(row['keys'][0]) for row in signals.get('queries',[]) if row.get('keys')]
    candidates = []
    for task in catalogue:
        urls = guides[task['guide']]
        candidates.append(dict(task,urls=urls,curated=True))
    candidates.extend(items)
    groups = {}
    for item in candidates:
        q = item['question']
        cooling=state.get(q,{}).get('retry_after',0)>now
        if cooling or duplicate(q,prior):
            if os.getenv('RESEARCH_STOCK')=='true':
                from integrity8243 import note
                note(q,'rank',guide=item.get('guide'),category=item.get('category'),
                     decision='rank:cooldown' if cooling else 'rank:prior_intent')
            continue
        category = item.get('category','Lifestyle')
        matches = sum(len(terms(q)&words)>=2 for words in queries)
        capacity = len({institution(url) for url in item['urls']})
        score = (bool(item.get('intent')) and capacity>=3, min(matches,3), min(capacity,3))
        groups.setdefault(category,[]).append((score,dict(item, query_matches=matches)))
    for rows in groups.values():
        rows.sort(key=lambda row:row[0], reverse=True)
    order = sorted(groups, key=lambda c:(counts[c],bool(categories and c==categories[-1]),tuple(-x for x in groups[c][0][0])))
    # Try alternative well-supported tasks in the least represented category first.
    ranked = [row for c in order for _,row in groups[c] if row.get('intent')]
    ranked += [groups[c][i][1] for i in range(max(map(len,groups.values()),default=0))
               for c in order if i<len(groups[c]) and not groups[c][i][1].get('intent')]
    from resume82 import load
    pending=load().get('question') if os.getenv('RESUME_REVIEW')=='true' else None
    if pending:
        ranked.sort(key=lambda x:x['question']!=pending)
    preferred=os.getenv('NEW_CATEGORY')
    if preferred in ('Default','Relationships','Personal Growth','Hobbies','Lifestyle'):
        from pipeline84 import held
        blocked=held()
        unavailable=[dict(question=q) for q in blocked]
        allowed=[]
        for x in ranked:
            if not duplicate(x['question'],unavailable):
                allowed.append(x)
            elif os.getenv('RESEARCH_STOCK')=='true':
                from integrity8243 import note
                note(x['question'],'rank',guide=x.get('guide'),category=x.get('category'),decision='rank:hold')
        ranked=allowed
        ranked.sort(key=lambda x:(not x.get('curated'),x.get('category')!=preferred))
    return ranked
