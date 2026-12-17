"""A single existing research task, never a new question or a fallback."""
import json
import os
from pathlib import Path

import audit895
import budget82 as budget
import evidence818 as evidence
import research
import targeted884 as targeted
import topic814
from source_first import institution


def notice(**fields):
    print('::notice::'+json.dumps(dict(focus822=fields)))


def select(key,category,prior,priority,memo):
    from feasibility85 import shortlist
    from ready815 import exhausted
    from continuity821 import photo_gap
    from precision822 import supplemental
    from supply819 import providers
    row=topic814.load(topic814.POOL).get(key,{})
    task=row.get('task',{})
    q=task.get('question','')
    if (not q or key!='auto'+budget.identity(q)[:16] or task.get('guide')!=key
            or task['category']!=category or q not in priority or topic814.related(q,prior)
            or row['state'] in ('APPROVED','DUPLICATE','HOLD','WRITABLE')
            or exhausted(q) or photo_gap(q)):
        notice(stop='not eligible')
        return []
    base=targeted.ROOT/budget.identity(q)
    saved=topic814.load(base/'current.json')
    state=budget.read()
    ledger=state['manuscripts'].get(budget.identity(q),{})
    if (saved.get('question')!=q or not saved.get('verified')
            or saved.get('verified_sha256')!=audit895.digest(saved['verified'])
            or saved.get('pending_sha256')!=audit895.pending_digest(saved)
            or not ledger.get('total') or ledger.get('rounds') or ledger.get('recovery')):
        raise targeted.CheckpointConflict('Focused research checkpoint or ledger mismatch')
    notice(verified=len(saved['verified']),used=ledger['total'],slots=targeted.remaining(q,protect=True)[1])
    if targeted.remaining(q,protect=True)[1]<2:
        return []
    # Use the same bounded index probe and cached access policy as normal stock.
    topic814.resumable(memo,prior,{q})
    retained=list(dict.fromkeys(r['url'] for r in saved['verified']))
    additions={u:t for u,t in memo.items() if isinstance(t,str) and t and research.allowed(u)}
    extra,count=supplemental(task,additions,saved)
    notice(probes={institution(u):bool(t) for u,t in memo.items() if isinstance(t,str)},
           extra_passages=count)
    urls=list(dict.fromkeys(retained+extra+providers(q)+task['urls']))[:16]
    live=shortlist([dict(task,urls=urls)],memo,category)
    if not live:
        notice(stop='source or photo preflight')
        return []
    item=live[0]
    pages=item['live85']
    rows=evidence.trusted(targeted.restore(q,pages)[3],pages)
    missing={(x['url'],x['excerpt']) for x in saved['verified']}-{(x['url'],x['excerpt']) for x in rows}
    counts=targeted.potential(q,pages)
    notice(restored=len(rows),missing=len(missing),direct=counts['signal_by_org'],
           files=item['usable'],photos=len(item['candidates85']),possible=counts['possible'])
    if missing or not counts['possible'] or counts['pending']+counts['high_signal']<15-len(rows):
        return []
    return [dict(item,research893=counts)]


def archive(prompt,result,stage,pages):
    """Save the exact submitted data and source paragraphs in checkpoint storage only."""
    payload=audit895.payload(prompt)
    docs=payload['documents']
    source={u:pages[u] for u in docs}
    data=dict(inputs=payload,stage=stage,decision=result,source=source)
    digest=audit895.digest(data)
    budget.atomic(Path('checkpoint/replay822')/os.environ['GITHUB_RUN_ID']/(digest+'.json'),
                  dict(data=data,sha256=digest))
