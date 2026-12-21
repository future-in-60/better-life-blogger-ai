"""Retrieval signals only. Never rewrite an excerpt or grant a verdict."""
import re
from functools import lru_cache

from research893 import ACTION, DETAIL

# Require a domain cue in the question before expanding its vocabulary.
DIALOGUE=re.compile(r'\b(?:communicat\w*|conversations?|body language|nonverbal|listen\w*|conflicts?|disagreements?)\b',re.I)
CUES=re.compile(r'\b(?:eye contact|facial expressions?|body language|non[- ]?verbal|gestures?|posture|tone of voice|vocal tone)\b',re.I)
EXCHANGE=re.compile(r'\b(?:speakers?|listeners?|other person|partner|dialogue|what you heard|words|feelings|interrupt\w*|open-ended questions?|clarif\w*|discuss\w*)\b',re.I)
CONTEXT=re.compile(r'\b(?:cultur\w*|individual differences|personal space|conflict\w*|tense|disagreements?|distress\w*|assum\w*|misinterpret\w*|angry|upset)\b',re.I)
DO=re.compile(r'\b(?:paraphras\w*|reflect\w*|clarify|summari[sz]e|acknowledge|repeat|listen|pause|interrupt|speak|respond|express|wait|observe|notice|assume|interpret|vary|varies|differ|differs|depend|depends|nod|plant|water|mix|space|harvest|prune|tie|sow|stake|transplant)\b',re.I)
NAV=re.compile(r'^(?:related (?:resources|links|posts)|also in this section|table of contents|jump to|previous article|next article|browse topics|print this page|on this page)\b|(?:\s[|›»]\s.*){2}',re.I)
STOP=set('their people using should other while adults help when what which about with have individuals during before after maintain proper properly healthy better support match individual'.split())


@lru_cache(maxsize=128)
def intent(question):
    from engine8 import tokens
    focus={w[:5] for w in tokens(question) if w not in STOP}
    talk=bool(DIALOGUE.search(question))
    if re.search(r'\blisten\w* to (?:music|podcasts?|audiobooks?|recordings?)\b',question,re.I):
        talk=False
    return focus,talk


def score(question,text):
    """3 concrete action with scope, 2 direct action, 1 topical context, 0 weak."""
    if NAV.search(text):
        return 0
    focus,talk=intent(question)
    # A condition or generic verb in an unrelated sentence is not an action.
    best=0
    for sentence in re.split(r'(?<=[.!?])\s+',text):
        if talk and different_audience(question,sentence):
            continue
        hits=focus & {w[:5] for w in re.findall('[a-z]{4,}',sentence.lower())}
        topic=len(hits)>=min(2,max(1,len(focus)))
        action=bool(ACTION.search(sentence) or DO.search(sentence))
        limit=bool(DETAIL.search(sentence))
        if talk:
            cue=bool(CUES.search(sentence))
            exchange=bool(EXCHANGE.search(sentence) or DIALOGUE.search(sentence))
            topic=cue or exchange or bool(CONTEXT.search(sentence) and DO.search(sentence))
            limit=limit or bool(CONTEXT.search(sentence))
            if not (cue or topic and (hits or limit or DO.search(sentence))):
                continue
        if topic:
            best=max(best,2+int(limit) if action else 1)
    return best


def signature(text):
    """Collapse only conservative wording variants, retaining order and qualifiers."""
    text=re.sub(r'\b(?:in order to|so as to)\b','to',text.casefold())
    text=re.sub(r'\b(?:restate|put) (?:what (?:you|they) (?:heard|said)|their words) in your own words\b',
                'paraphrase their words',text)
    return tuple(re.findall(r"[a-z]+(?:'[a-z]+)?|\d+(?:[.,]\d+)?|[%°<>+−-]",text))


def novel(pairs,accepted):
    seen={signature(r['excerpt']) for r in accepted}
    for u,text in pairs:
        key=signature(text)
        if key and key not in seen and not NAV.search(text):
            seen.add(key)
            yield u,text


SPECIAL=re.compile(r'\b(?:child\w*|kids?|pediatric\w*|toddlers?|teens?|teenagers?|adolescen\w*|dementia|alzheimers?|hearing loss|patients|the patient|a patient|caregiv\w*|parenting)\b',re.I)


def different_audience(q,label):
    return bool(intent(q)[1] and not SPECIAL.search(q) and SPECIAL.search(label))


def dialogue_lead(q,label):
    return bool(intent(q)[1] and not different_audience(q,label) and (DIALOGUE.search(label) or CUES.search(label)))


def supplemental(task,pages,previous):
    """Rank new communication pages by intact, previously unseen useful actions."""
    from evidence818 import passages,distinct
    from source_first import institution
    import review822
    import supply819
    q=task['question']
    seen={signature(t) for _,t in previous.get('seen',[])}
    accepted=previous.get('verified',[])
    known={institution(r['url']) for r in accepted}
    stats=supply819.history()
    by_url={}
    for u,page in pages.items():
        if different_audience(q,u.replace('-',' ')):
            continue
        lines=[(u,t) for t in passages(page) if score(q,t)>=2 and signature(t) not in seen]
        fresh=list(novel(lines,accepted))
        if fresh:
            by_url[u]=fresh
    order=sorted(by_url,key=lambda u:(institution(u) in known,
        -max(score(q,t) for _,t in by_url[u]),-review822.expected(stats,institution(u))))
    unique=list(distinct(novel((pair for u in order for pair in by_url[u]),accepted)))
    return list(dict.fromkeys(u for u,_ in unique)),len(unique)


def local_signal(question, text, dedicated):
    """Rank the intact paragraph. Preserve steps that rely on the page heading."""
    if NAV.search(text):
        return 0
    level = score(question, text)
    if level:
        return level
    focus, _ = intent(question)
    hits = focus & {w[:5] for w in re.findall('[a-z]{4,}', text.lower())}
    if hits or dedicated and (ACTION.search(text) or DO.search(text) or DETAIL.search(text)):
        return 1
    return 0
