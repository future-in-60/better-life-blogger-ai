"""Per-publisher outcomes. Counters influence scheduling, never factual acceptance."""
from collections import Counter
from pathlib import Path
import json
from budget82 import atomic
from source_first import institution

FILE=Path('checkpoint/supply819.json')


def history():
    return json.loads(FILE.read_text()) if FILE.exists() else {}


def quality(data,org):
    row=data.get(org,{})
    # Smoothed audited yield, so an unknown publisher still gets a turn.
    return (row.get('new',0)+1)/(row.get('audited',0)+4)


def record(group, stage, attempts, accepted, duplicates=()):
    data=history()
    stats={}
    for key,(url,_) in group.items():
        org=institution(url)
        row=stats.setdefault(org,Counter())
        row['screened' if stage=='source_check' else 'audited']+=1
        row['selected' if stage=='source_check' else 'new']+=int(key in accepted)
        row['duplicates']+=int(key in duplicates)
    for org,row in stats.items():
        # Shared calls are allocated by input count, not billed once per host.
        row['request_share']=attempts*(row['screened']+row['audited'])/len(group)
        total=Counter(data.get(org,{}))
        total.update(row)
        data[org]=dict(total)
    atomic(FILE,data)
    print('::notice::'+json.dumps(dict(supply819=stats,stage=stage)))
