"""Read-only offline audit of saved annotation arrays or targeted884 snapshots.

Only counts are printed. A matched passage is not proof that its parent page
or its surrounding qualifications were preserved.
"""
from collections import Counter
from pathlib import Path
import json
import sys

import audit895
import precision822


def report(records):
    counts=Counter()
    for row in records:
        if row.get('held')=='checkpoint_conflict':
            counts['conflicts']+=1
        for c in row.get('inventory820',[]):
            counts['flags']+=c['review_count']
            counts['added']+=c['added']
            counts['attempts']+=c['calls']
            for stage in ('source_check','excerpts'):
                counts[stage]+=c[stage]['items']
                counts.update({stage+'_'+k:v for k,v in c[stage]['rejected'].items()})
    return dict(counts)


def snapshot(data):
    if data.get('pending_sha256')!=audit895.pending_digest(data):
        raise ValueError('Unbound research inputs')
    if data.get('verified_sha256')!=audit895.digest(data['verified']):
        raise ValueError('Changed verification registry snapshot')
    pairs={audit895.digest(pair):pair for pair in data['seen']}
    counts=Counter()
    for event in data['events']:
        if event.get('status')!='response':
            continue
        flags=set(event.get('review_ids',[]))
        for key,decision in event.get('decisions',{}).items():
            if key not in pairs:
                counts['unmatched']+=1
                continue
            _,text=pairs[key]
            high=precision822.score(data['question'],text)>=2
            if key in flags:
                counts['flag_'+decision]+=1
                counts['flag_still_high']+=int(high)
            if event['stage']=='excerpts' and decision=='supported':
                counts['audited_supported']+=1
                counts['supported_lower_rank_risk']+=int(not high)
    return dict(counts)


if __name__=='__main__':
    for path in sys.argv[1:]:
        data=json.loads(Path(path).read_text())
        print(json.dumps(report(data) if isinstance(data,list) else snapshot(data),sort_keys=True))
