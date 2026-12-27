"""Bounded scheduling decisions. These records never grant approval."""
import hashlib
import io
import json
import os
import re
from collections import Counter
from pathlib import Path
from PIL import Image
from budget82 import atomic, identity

ROOT=Path('checkpoint/operations821')


def decide(question, action, **facts):
    key=identity(question)
    path=ROOT/key/'next.json'
    row=dict(run=os.getenv('GITHUB_RUN_ID','local'),action=action,**facts)
    atomic(path,row)
    atomic(path.parent/(row['run']+'-'+action+'.json'),row)


def sketch(data):
    # Suppress resized or lightly recompressed copies, including colour checks.
    with Image.open(io.BytesIO(data)) as im:
        return list(im.convert('RGB').resize((8,8)).tobytes())


def near(sample, prior):
    return any(len(x)==len(sample) and sum(abs(a-b) for a,b in zip(x,sample))
               <=3*len(sample) for x in prior)


def alternatives(question, evidence, used, reasons):
    """Find recurring concrete phrases without a generative planning request."""
    stop=set('that their about when this have from your they these with what make will more should some other also them after into which than there people those could would'.split())
    def words(s):
        return re.findall('[a-z]+',s.lower())
    focus=set(words(question))-stop
    counts=Counter()
    for row in evidence:
        w=words(row['excerpt'])
        counts.update(set(' '.join((a,b)) for a,b in zip(w,w[1:])
                          if min(len(a),len(b))>=4 and not {a,b}&stop))
    # Topic mismatches require a question anchor. Nonphotos need new subjects.
    return [p for p,n in counts.most_common() if p not in used and
            (focus.intersection(p.split()) or (n>=2 and 'off_topic' not in reasons))][:3]


def photo_gap(question):
    from evidence818 import ROOT as queue
    return (queue/'hold'/(identity(question)+'.json')).exists()


def photo_retry(task):
    """Only allow another pre-writing pass when no draft has ever started."""
    import budget82 as b
    from queue87 import ROOT as queue, approvals
    q=task['question']
    key=identity(q)
    entry=b.read().get('manuscripts',{}).get(key)
    if not entry or 'total' not in entry:
        return False
    if (not photo_gap(q) or entry.get('rounds') or entry.get('recovery')
            or 32-entry['total']<9 or any(a['question']==q for a in approvals())):
        return False
    rows=[json.loads(p.read_text()) for p in (queue/'queue87'/key).glob('*.json')]
    return bool(rows) and all(r.get('stage')=='research' and not r.get('draft') for r in rows)


def interrupted(root, eligible):
    """Recover an archived pre-draft outage only while its original lease is valid."""
    import time
    import resume82
    seen=set()
    folders=[root]+sorted((root/'held').glob('*'),reverse=True)
    for folder in folders:
        path=folder/'pending-auto.json'
        if not path.exists():
            continue
        state=json.loads(path.read_text())
        q=state.get('question')
        if not q or q in seen:
            continue
        seen.add(q)
        if (not 0<=time.time()-state['saved']<resume82.TTL or state['model']!=os.getenv('GEMINI_MODEL')
                or state.get('findings') or state.get('review')):
            continue
        detail=folder/'last-hold84.json'
        if detail.exists() and eligible(state,json.loads(detail.read_text())):
            yield state,detail


def stock_rank(item,resumed,inventory):
    from supply819 import history
    from review822 import expected
    from source_first import institution
    c=item.get('research893',{})
    stats=history()
    orgs=set(c.get('signal_by_org',{})) or {institution(u) for u in item.get('live85',{})}
    yield_score=sum(sorted((expected(stats,o) for o in orgs),reverse=True)[:3])
    from hybrid816 import admission, closing_trial
    trial = item.get('usable',0)>=3 and closing_trial(c)
    closing=trial or (c.get('conversion_leads',0)>=max(1,3-c.get('institutions',0))
             and c.get('verified',0)>=15 and item.get('usable',0)>=3
             and admission(c)=='research')
    from intelligence8242 import tier,read,ROOT as supply_root
    from queue87 import CATEGORIES
    recent=read(supply_root/'categories.json').get(item['category'],{})
    last=recent.get('run')
    return (not trial and bool(c.get('stalled') or c.get('low_yield')),
            not c.get('one_audit_possible'),not closing,
            tier(c),c.get('estimated_requests',2),
            inventory.get(item['category'],0),
            -min(3,len(c.get('signal_by_org',{}))),-min(15,c.get('verified',0)),
            # Break otherwise equivalent supply/cost ties before a live lease expires.
            -item.get('expiring_24h',0) if closing else 0,
            int(last) if str(last).isdigit() else 0,
            CATEGORIES.index(item['category']) if item['category'] in CATEGORIES else len(CATEGORIES),
            item['question'] not in resumed,-yield_score)
