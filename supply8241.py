"""Bounded photo search and recovery planning. Metadata cannot grant approval."""
import json
import os
import re
from collections import Counter
from contextvars import ContextVar
from pathlib import Path

from resilience import ServicePaused

PLAN = ContextVar('writing_photo_plan', default=None)


def report(guide, function, **facts):
    guide = str(guide or '')
    message = dict(guide=guide if re.fullmatch('[a-zA-Z0-9_-]{1,48}',guide) else 'unknown',
                   function=function, **facts)
    line = json.dumps(message)
    print('::notice::'+line)
    summary = os.getenv('GITHUB_STEP_SUMMARY')
    if summary:
        with Path(summary).open('a') as out:
            print('    '+line, file=out)


def required(pending):
    # Same conservative downstream reserve as sections811 and repair824:
    # one correction replaces the failed chunk; one final batch plus two
    # protected photo contingencies. Revision and outage costs are not free.
    if not 1 <= pending <= 3:
        raise ServicePaused('writing_checkpoint_mismatch')
    return dict(correction=1, unfinished=pending-1, claims=1, editor=1,
                final_visual=1, photo_contingency=2)


def inspect(item, indexed, rules, restored):
    from grounded89 import compose
    from ready815 import room
    from blocks864 import require
    meta,plan=restored
    result=compose(None,rules,dict(brief=item['question']),indexed,meta,restored=plan,inspect_only=True)
    cost=required(result['pending'])
    floor=sum(cost.values())
    report(item.get('guide'),'inspect_correction',**result,protected=cost,
           available=room(),visual_slack=room()-floor,next_stage='photo_preflight')
    require(room()>=floor,'mandatory_validation_budget_insufficient')
    return floor


STOP=set('what which where about that with from should could would their there when during have your keep they into this these those using need some more take will seems help make than while before after does'.split())
SYNONYMS={'talk':'talking','conversation':'discussion','listen':'listening',
          'teenager':'adolescent','cycling':'bicycle','walking':'walk','studying':'study',
          'cooking':'cook','gardening':'garden','birding':'birdwatching'}


def terms(question, evidence, used, reasons):
    """Derive alternatives from local text only. Preserve short provider queries."""
    def words(text):
        return [w for w in re.findall('[a-z]{4,}',text.lower()) if w not in STOP]
    anchors=list(dict.fromkeys(words(question)))
    focus=set(anchors)
    scores=Counter()
    strict=any(r in ('wrong_subject','off_topic') for r in reasons)
    for row in evidence:
        for clause in re.split('[.,;!?]',row['excerpt']):
            tokens=words(clause)
            for a,b in zip(tokens,tokens[1:]):
                if a==b or not {a,b}&focus:
                    continue
                scores[a+' '+b]+=1+len({a,b}&focus)
    variants=[]
    for word in anchors:
        if word in SYNONYMS:
            variants.append(SYNONYMS[word])
        elif word.endswith('s') and not word.endswith(('ss','is','us')):
            variants.append(word[:-1])
        else:
            variants.append(word)
    if len(variants)>1:
        for pair in ((variants[0],variants[-1]),*zip(variants,variants[1:])):
            if pair[0]!=pair[1]:
                scores[' '.join(pair)]+=3 if strict else 1
    known={' '.join(q.lower().split()) for q in used}
    return [p for p,_ in scores.most_common() if p not in known and len(p)<=50][:6]


def batch_size(missing, strong, slack):
    if slack<=1 or missing>=2:
        return 6
    return 3 if strong else 5
