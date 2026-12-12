"""Classify AUTO attempts separately from the independent artifact verdict."""
import json
from pathlib import Path

from budget82 import atomic
from quality import history
from resume82 import load

LIFESTYLE='How can households keep refrigerated food safe before, during and after a power outage?'


def begin():
    rows=history()
    pending=load()
    state=dict(pending=pending.get('question'),stage=pending.get('stage'),
               history=[p.get('question') or p.get('title') for p in rows])
    atomic(Path('output/start.json'),state)
    return state


def classify(start,selection,calls,resumed):
    q=selection['question']
    if not selection.get('automatic') or not q or q in start['history'] or q==LIFESTYLE:
        raise ValueError('Not a unique automatic selection')
    if resumed or start.get('pending')==q:
        return 'recovery'
    if not all(calls.get(stage,0)>0 for stage in ('metadata','body','block_review')):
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
    attempts=read('research-diagnostics')
    if not attempts or attempts[-1].get('question')!=selection['question'] or not attempts[-1].get('sufficient'):
        raise ValueError('Missing successful research record')
    return dict(report,category=selection['category'],kind=kind,
                successes={key:int(key==kind) for key in ('new','recovery','cached')})


def hold(root):
    def read(name):
        path=root/(name+'.json')
        return json.loads(path.read_text()) if path.exists() else {}
    info=read('run-info')
    # Keep failure details alongside the existing stage-specific recovery data.
    if not info or not (root/'start.json').exists():
        return
    state=load()
    record=dict(run=info,stage=state.get('stage','selection'),question=state.get('question'),
                review=read('review'),pause=read('pause'),delivery=read('delivery'),
                blockers=read('write').get('blockers',[]),error=read('execution-error'))
    atomic(Path('checkpoint/last-hold84.json'),record)
    atomic(root/'hold84.json',record)


if __name__=='__main__':
    import sys
    if sys.argv[1]=='hold':
        hold(Path('output'))
    else:
        print('::notice::'+json.dumps(inspect_result(Path('exported'))))
