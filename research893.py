"""Candidate feasibility, source-preserving extraction and research telemetry."""
from collections import Counter
import json
import os
from pathlib import Path
import re
from functools import lru_cache

from evidence_gate import eligible
from source_first import institution

# Keep pronouns, qualifications and exceptions with the surrounding paragraph.
DEPENDENT = re.compile(r'\b(if|unless|except|only|before|after|however|otherwise|instead|but|until|provided|when|although|despite|not|never|avoid|without|no|this|these|those|it|they|them|also|then|such)\b',re.I)
ACTION = re.compile(r'\b(choose|plan|make|consider|check|avoid|set|try|use|limit|ask|reduce|start|schedule|keep|take|find|select|look|record|review|compare|prioritize|remove|turn|allow|discuss|decide|remember|notice|arrange|write|prepare)\b',re.I)
DETAIL = re.compile(r'\b(unless|except|only if|when|before|after|avoid|warning|instead|rather than|depends|provided|caution|otherwise|should|must|never)\b',re.I)


def passages(page):
    for line in dict.fromkeys(x.strip() for x in page.splitlines() if x.strip()):
        parts=re.split(r'(?<=[.!?])\s+(?=[A-Z])',line)
        if (len(parts)>1 and not DEPENDENT.search(line)
                and all(eligible(s) and len(s)<=650 and ACTION.search(s) for s in parts)):
            yield from parts
        elif len(line)<=650:
            yield line
        elif len(line)<=2400:
            # Never cut a long qualification to fit the request.
            yield line


def overlaps(text,previous):
    norm=' '.join(text.casefold().split())
    return any(norm in old or old in norm for old in previous)


@lru_cache(maxsize=512)
def anchor_pattern(term):
    return re.compile(r'\b'+re.escape(term))


def practical(text):
    return bool(ACTION.search(text) or DETAIL.search(text))


def prior_yield(events):
    responses=[e for e in events if e.get('status')=='response' and e.get('request') is not None]
    audited=sum(e.get('items',0) for e in responses if e['stage']=='excerpts')
    verified=sum(e.get('new',0) for e in responses if e['stage']=='excerpts')
    return dict(completed=len(responses),audited=audited,verified=verified,
                conversion=verified/audited if audited else None,
                per_response=verified/len(responses) if responses else None)


def score(text,match,anchors):
    words=text.lower()
    hits=set(match.findall(words))
    if not hits:
        return 0
    direct=sum(bool(anchor_pattern(t).search(words)) for t in anchors)
    return 5*bool(direct and practical(words))+len(hits)+3*direct+2*bool(ACTION.search(words))+2*bool(DETAIL.search(words))


def distribution(rows):
    return dict(Counter(institution(x['url']) for x in rows))


def event(payload):
    if os.getenv('GITHUB_ACTIONS')=='true':
        path=Path('output/research-yield.jsonl')
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('a') as stream:
            print(json.dumps(payload),file=stream)
        print('::notice::'+json.dumps(payload))


REASONS = ('indirect','duplicate','incomplete','other')


def rejection_schema(schema):
    schema['properties']['rejections']=dict(type='array',items=dict(type='object',
        properties=dict(id=dict(type='string'),reason=dict(type='string',
            enum=list(REASONS))),required=['id','reason']))
    schema['required'].append('rejections')
    return schema


def rejection_counts(result,group,selected):
    import review822
    counts=Counter()
    reasons={}
    for item in result.get('rejections',[]):
        if (isinstance(item,dict) and isinstance(item.get('id'),str) and item['id'] in group
                and item['id'] not in selected and item.get('reason') in REASONS+review822.REASONS):
            reasons[item['id']]=item['reason']
    for k in group.keys()-selected:
        counts[reasons.get(k,'unspecified')]+=1
    return dict(counts)


def stalled(events):
    """Two consecutive completed, empty selection rounds. Ignore transport failures."""
    empty=0
    for event_row in reversed(events):
        if event_row.get('status')!='response':
            continue
        if event_row.get('stage')!='source_check' or event_row.get('selected')!=0:
            break
        empty+=1
        if empty>=2:
            return True
    return False


def portfolio(candidates):
    """Rank by live evidence, remaining supply, institutions and usable photos."""
    from targeted884 import potential, CheckpointConflict
    from budget82 import identity
    from discovery813 import replenish
    from evidence818 import preference,ROOT
    from topic814 import load
    routes=load(ROOT/'routes.json')
    session={}
    from admission8234 import mark
    scored=[]
    screened=[]
    for item in candidates:
        try:
            counts=potential(item['question'],item['live85'])
            screened.append((item,counts))
        except CheckpointConflict:
            mark(item['question'],'portfolio:checkpoint_conflict')
            event(dict(guide=item.get('guide'),held='checkpoint_conflict'))
    # One search opportunity goes to the closest viable evidence gap.
    def priority(pair):
        _,c=pair
        return (min(15,c['verified'])+2*min(3,c['institutions']),min(3,c['institutions']))
    for item,counts in sorted(screened,key=priority,reverse=True):
        try:
            counts=replenish(item,counts,session)
        except CheckpointConflict:
            mark(item['question'],'replenish:checkpoint_conflict')
            event(dict(guide=item.get('guide'),targeted=identity(item['question'])[:10],
                       held='checkpoint_conflict'))
            continue
        import hybrid816
        hybrid816.inventory(item,counts)
        item['research893']=counts
        event(dict(guide=item.get('guide'),targeted=identity(item['question'])[:10],
                   forecast={k:v for k,v in counts.items() if k!='supply_hashes'},usable=item.get('usable',0),photos=len(item.get('candidates85',[]))))
        from topic814 import update
        blocked_by_budget=counts.get('slots',12)<(1 if counts['pending'] else 2)
        update(item.get('guide'),'RESEARCHABLE' if counts['possible'] else
               ('TEMPORARY' if blocked_by_budget or counts['pending'] else 'EXHAUSTED'),
               usable=item.get('usable',0),estimate=counts.get('estimated_requests'),verified=counts['verified'])
        mark(item['question'],'choose:selection_limit' if counts['possible'] else 'potential:'+counts.get('stop','insufficient_supply'),
             possible=counts['possible'],restored=counts['verified'],verified_orgs=counts['institutions'],
             pool=counts.get('remaining'),pending=counts['pending'],estimated=counts.get('estimated_requests'),
             stalled=counts.get('stalled'),low_yield=counts.get('low_yield'),fresh=counts.get('fresh_direct'),
             fresh_orgs=counts.get('fresh_orgs'),trial_complete=counts.get('trial_complete'),
             slots=counts.get('slots'),signal_count=counts.get('high_signal'))
        from intelligence8242 import tier
        stock=os.getenv('RESEARCH_STOCK')=='true'
        level=tier(counts) if stock else 'B'
        mark(item['question'],tier=level,verified_words=counts.get('verified_words'),
             missing=max(0,15-counts['verified']),org_gap=max(0,3-counts['institutions']),
             providers=counts.get('verified_by_org'),prior=counts.get('prior'))
        if not counts['possible']:
            continue
        from ready815 import strength,evidence_rank
        depth=strength(item,counts)
        score=(hybrid816.priority(counts),{'A':2,'B':1,'C':0}[level],
               -counts.get('estimated_requests',2) if stock else 0,
               not counts.get('stalled',False),not counts.get('low_yield',False),
               counts.get('one_audit_possible',False),
               counts.get('screen_depth',3)>=3 or counts['institutions']>=3,
               min(3,depth[0]),evidence_rank(counts),preference(item,routes),min(4,item.get('query_diversity',0)),
               min(15,counts['verified'])+2*min(3,counts['institutions']),
               min(3,counts['institutions']),min(3,item.get('usable',0)),
               min(15,counts['pending']+counts.get('reachable',counts['remaining'])),
               min(4,counts.get('slots',12)),bool(counts['pending']),
               int(counts.get('practical_orgs',0)>=3),
               not bool(re.search(r'\b(anxiety|dementia|grief|bereavement|death|mental health|illness|bullying)\b',item['question'],re.I)),
               min(3,counts.get('direct_orgs',0)),
               min(3,sum(n>=4 for n in counts.get('untested_by_org',{}).values())),
               min(4,counts['potential_orgs']),-item.get('rotation',0),
               -counts.get('estimated_requests',2),
               min(4,sum(n>=5 for n in counts.get('untested_by_org',{}).values())),
               depth[1],
               min(18,counts.get('explainable',0)),
               sum(min(5,n) for n in counts.get('untested_by_org',{}).values()),
               min(90,counts['remaining']),
               item.get('usable',0),len(item.get('candidates85',[])))
        scored.append((score,item))
    return [item for _,item in sorted(scored,key=lambda x:x[0],reverse=True)]
