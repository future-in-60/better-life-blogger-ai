"""Classify AUTO attempts separately from the independent artifact verdict."""
import json
from pathlib import Path

from budget82 import atomic
from quality import history
from resume82 import load

LIFESTYLE='How can households keep refrigerated food safe before, during and after a power outage?'


def held():
    rows=(json.loads(p.read_text()) for p in Path('checkpoint/held').glob('*/pending-auto.json'))
    return {row['question'] for row in rows if row.get('stage')!='research' or row.get('draft')}


def archive_pending(run):
    from resume82 import FILE
    if not FILE.exists():
        return
    folder=Path('checkpoint/held')/run
    folder.mkdir(parents=True,exist_ok=False)
    detail=Path('checkpoint/last-hold84.json')
    if detail.exists():
        atomic(folder/detail.name,json.loads(detail.read_text()))
    FILE.rename(folder/FILE.name)


def begin():
    import os
    if os.getenv('RESUME_REVIEW')=='true' or os.getenv('DELIVERY','preview')!='preview':
        raise ValueError('Fresh runs require preview without recovery')
    from queue87 import enqueue
    from resume82 import FILE
    if FILE.exists():
        run=os.getenv('GITHUB_RUN_ID','local')+'-'+os.getenv('GITHUB_RUN_ATTEMPT','1')
        enqueue(json.loads(FILE.read_text()),run,'archived')
        archive_pending(run)
    rows=history()
    pending=load()
    state=dict(archived=sorted(held()),pending=pending.get('question'),stage=pending.get('stage'),
               history=[p.get('question') or p.get('title') for p in rows])
    atomic(Path('output/start.json'),state)
    return state


def classify(start,selection,calls,resumed):
    q=selection['question']
    transport=start.get('transport_resume') is True and start.get('pending')==q and start.get('stage')=='writing'
    if (q in start.get('archived',[]) and not transport) or not selection.get('automatic') or not q or q in start['history'] or q==LIFESTYLE:
        raise ValueError('Not a unique automatic selection')
    if resumed or start.get('pending')==q:
        return 'recovery'
    if 'prose89' in calls:
        if not all(calls.get(stage,0)>0 for stage in ('metadata','outline89','prose89','claim_audit','block_review')):
            return 'cached'
    elif not all(calls.get(stage,0)>0 for stage in ('metadata','body','block_review')):
        return 'cached'
    return 'new'


def inspect_result(root):
    from verify_preview import verify
    report=verify(root)
    def read(name):
        return json.loads((root/(name+'.json')).read_text())
    selection=read('selection')
    kind=classify(read('start'),selection,read('model-calls') if (root/'model-calls.json').exists() else {},
                  (root/'resumed.json').exists())
    if (root/'resumed.json').exists() and read('resumed').get('preserved'):
        before=read('resumed')['preserved']
        if len(set(before))!=len(before) or not set(before)<={m['sha256'] for m in read('photo-diagnostics')['photos']}:
            raise ValueError('Lost original approved photos')
        report['preserved']=len(before)
    attempts=read('research-diagnostics')
    if not attempts or attempts[-1].get('question')!=selection['question'] or not attempts[-1].get('sufficient'):
        raise ValueError('Missing successful research record')
    if (kind=='new' or read('start').get('transport_resume')) and read('delivery').get('pending_inspect'):
        last=attempts[-1]
        if not last.get('preflight') or last.get('pictures',0)<6 or last.get('usable',0)<3:
            raise ValueError('Missing photo preflight')
    return dict(report,category=selection['category'],kind=kind,
                successes={key:int(key==kind) for key in ('new','recovery','cached')})


def hold(root):
    def read(name):
        path=root/(name+'.json')
        return json.loads(path.read_text()) if path.exists() else {}
    from runtime812 import mark
    if read('pause').get('kind') not in ('server','quota'):
        mark('HOLD')
    info=read('run-info')
    # Keep failure details alongside the existing stage-specific recovery data.
    if not info or not (root/'start.json').exists():
        return
    state=read('resumed') or load()
    record=dict(run=info,stage=state.get('stage','selection'),question=state.get('question'),
                review=read('review'),pause=read('pause'),delivery=read('delivery'),
                blockers=read('write').get('blockers',[]),error=read('execution-error'))
    from queue87 import enqueue
    enqueue(state, info['run_id'], read('pause').get('reason','HOLD'))
    atomic(Path('checkpoint/last-hold84.json'),record)
    atomic(root/'hold84.json',record)
    if record['question']:
        from continuity821 import decide
        kind=record['pause'].get('kind')
        if kind in ('server','quota'):
            decide(record['question'],'RETRY_WAIT' if kind=='server' else 'WAIT_BUDGET',
                   stage=record['stage'],operation=record['pause'].get('operation'))


if __name__=='__main__':
    import sys
    if sys.argv[1]=='hold':
        hold(Path('output'))
    else:
        import os
        from queue87 import digest
        print('::notice::'+json.dumps(inspect_result(Path('exported'))))
        print('::notice::'+json.dumps(dict(state='INSPECT',digest=digest(Path('exported')))))
        if os.getenv('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'],'a') as f:
                print('digest='+digest(Path('exported')),file=f)
