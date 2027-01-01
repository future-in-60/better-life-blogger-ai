"""Pending manuscripts, independent approval receipts and fair category selection."""
import json
import os
import hashlib
from pathlib import Path
from budget82 import atomic, identity
from resilience import ServicePaused

CATEGORIES = ('Relationships', 'Personal Growth', 'Hobbies', 'Lifestyle')
ROOT = Path('checkpoint')
APPROVALS = ROOT/'approved87.json'
LEGACY = {'49012316787':'sleepenvironment', '49011903493':'routine', '49012612942':'dayhike'}


def approvals():
    return json.loads(APPROVALS.read_text()) if APPROVALS.exists() else []


def order(rows, preferred=None):
    recent = [r['category'] for r in rows if r['kind']=='new'][-12:]
    categories = sorted(CATEGORIES, key=lambda c: (
        recent.count(c), max((i for i,v in enumerate(recent) if v==c), default=-1)))
    if preferred in categories:
        categories.remove(preferred)
        categories.insert(0,preferred)
    return categories


def enqueue(state, run, reason):
    if not state.get('question'):
        return
    key = identity(state['question'])
    atomic(ROOT/'queue87'/key/(str(run)+'.json'),
           dict(question=state['question'], run=run, stage=state['stage'], reason=reason))


def blocked(research=(), *, research_history=None, trace=None):
    rows = approvals()
    items = {r['question'] for r in rows}
    if trace is not None:
        for i, row in enumerate(rows):
            trace(row['question'], APPROVALS, i, row, 'approved')
    for pattern in ('queue87/*/*.json','held/*/pending-auto.json','pending-auto.json',
                    'recovery86/*/progress.json'):
        for path in ROOT.glob(pattern):
            row = json.loads(path.read_text())
            question = row.get('question') or row.get('draft',{}).get('question')
            # Only an exact, prior pre-draft research miss can be superseded
            # by a sealed lease. Any separate protection still takes precedence.
            if (research_history is not None and pattern.startswith('queue87/')
                    and question and row.get('stage')=='research' and not row.get('draft')
                    and row.get('reason')=='insufficient evidence' and path.parent.name==identity(question)):
                if trace is not None:
                    trace(question, path, None, row, 'research_miss')
                research_history.add(question)
                continue
            if (question in research and row.get("stage")=="research" and not row.get("draft")
                    and not pattern.startswith("recovery")):
                continue
            if question:
                if trace is not None:
                    trace(question, path, None, row, 'protected')
                items.add(question)
    tasks=json.loads(Path(__file__).with_name('tasks82.json').read_text())
    items.update(t['question'] for t in tasks if t['guide'] in LEGACY.values())
    if trace is not None:
        for i, row in enumerate(tasks):
            if row['guide'] in LEGACY.values():
                trace(row['question'], Path('tasks82.json'), i, row, 'legacy_guide')
    return items


def stage(root):
    """An article can only propose a preview. Approval requires the two completed jobs."""
    path=root/'delivery.json'
    info=json.loads(path.read_text())
    info.update(status='HOLD',pending_inspect=True)
    atomic(path,info)


def digest(root):
    h=hashlib.sha256()
    for p in sorted(root.iterdir()):
        if p.is_file():
            h.update(p.name.encode()+b'\0'+hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def approve(root, expected):
    from pipeline84 import inspect_result
    from quality import remember
    from resume82 import FILE
    if json.loads((root/'delivery.json').read_text()).get('pending_inspect') is not True:
        raise ServicePaused('Missing pending inspection')
    if not expected or digest(root)!=expected:
        raise ServicePaused('Inspection digest mismatch')
    report=inspect_result(root)
    run=json.loads((root/'run-info.json').read_text())['run_id']
    if run!=os.environ['GITHUB_RUN_ID']:
        raise ServicePaused('Wrong inspected run')
    q=json.loads((root/'selection.json').read_text())['question']
    rows=approvals()
    if any(r['run']==run for r in rows):
        return
    rows.append(dict(question=q,run=run,digest=expected,kind=report['kind'],
                     category=report['category'],status='READY'))
    remember(q,report['category'],report['title'])
    if FILE.exists() and json.loads(FILE.read_text())['question']==q:
        FILE.rename(ROOT/('completed-'+run+'.json'))
    atomic(APPROVALS,rows)
    queue=ROOT/'queue87'/identity(q)
    if queue.exists():
        queue.rename(ROOT/('resolved-'+run))
    atomic(Path('verdict/approval.json'),rows[-1])


if __name__=='__main__':
    approve(Path('exported'),os.environ['INSPECTED_DIGEST'])
