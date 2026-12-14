"""Report state continuity without exposing prompts, manuscript text or credentials."""
import hashlib
import json
import os
import sys
from pathlib import Path
import budget82
import queue87


def snapshot():
    if not budget82.LEDGER.is_file():
        raise ValueError('Missing usage ledger')
    ledger=json.loads(budget82.LEDGER.read_text())
    rows=queue87.approvals()
    counts=ledger.get('manuscripts',{})
    return dict(day=ledger['day'],total=sum(ledger['stages'].values()),
                ledger_sha=hashlib.sha256(budget82.LEDGER.read_bytes()).hexdigest(),
                manuscripts=len(counts),tracked_calls=sum(r['total'] for r in counts.values()),
                history=[r['category'] for r in rows if r['kind']=='new'][-12:],
                approvals=len(rows))


def receipt(root, path):
    row=json.loads(path.read_text())
    if (row['status']!='READY' or row['digest']!=queue87.digest(root)
            or row['run']!=os.environ['GITHUB_RUN_ID'] or row!=queue87.approvals()[-1]):
        raise ValueError('Approval or digest mismatch')
    return dict(verified_digest=row['digest'],kind=row['kind'],category=row['category'])


def model_totals(rows):
    # Transport success is distinct from a semantic or editorial approval.
    counts={}
    seen=set()
    for row in rows:
        number=row['attempt']
        if number in seen:
            raise ValueError('Duplicate usage record')
        seen.add(number)
        item=counts.setdefault(row['model_id'],dict(requests=0,responses=0,tokens=0,
            missing_tokens=0,errors={},retries=0,retry_responses=0,fallback_calls=0))
        item['requests']+=1
        error=row.get('error')
        if error:
            item['errors'][error]=item['errors'].get(error,0)+1
        else:
            item['responses']+=1
        if row.get('switch'):
            item['fallback_calls']+=1
        elif row.get('retry_index'):
            item['retries']+=1
            item['retry_responses']+=int(not error)
        if row.get('actual_total') is None:
            item['missing_tokens']+=1
        else:
            item['tokens']+=row['actual_total']
    return counts


if __name__=='__main__':
    phase=sys.argv[1]
    report=dict(phase=phase,**snapshot())
    if phase=='start':
        report['cache']=os.environ['MATCHED_CACHE']
        if not report['cache']:
            raise ValueError('Cache not restored')
    if phase=='end':
        # Emit the ledger before per-batch notices consume GitHub's display limit.
        print('::notice::'+json.dumps(report))
        for name in ('usage','research-yield','batches'):
            path=Path('output')/(name+'.jsonl')
            if path.exists():
                rows=[json.loads(line) for line in path.read_text().splitlines()]
                if name=='usage':
                    totals=model_totals(rows)
                    budget82.atomic(Path('checkpoint/models812')/(os.getenv('GITHUB_RUN_ID','local')+'-'+os.getenv('GITHUB_RUN_ATTEMPT','1')+'.json'),totals)
                    print('::notice::'+json.dumps(dict(model_totals=totals)))
                for i in range(0,len(rows),6):
                    print('::notice::'+json.dumps({name+'_records':rows[i:i+6]}))
    if phase=='approved':
        report.update(receipt(Path('exported'),Path('verdict/approval.json')))
        from runtime812 import mark
        mark('INSPECT',digest=report['verified_digest'])
        mark('APPROVE',digest=report['verified_digest'])
        mark('READY_FOR_REVIEW',digest=report['verified_digest'])
    if phase!='end':
        print('::notice::'+json.dumps(report))
