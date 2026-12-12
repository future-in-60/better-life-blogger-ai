"""Restore only negative editorial feedback matching a pending manuscript."""
import json
from pathlib import Path
from resume82 import FILE, load, signature
from budget82 import atomic


def restore(root):
    state=load()
    if state.get('stage')!='review':
        return
    previous=json.loads((root/'write.json').read_text())
    findings=json.loads((root/'review.json').read_text())
    evidence=json.loads((root/'evidence-checked.json').read_text())
    if (findings.get('status')!='READY FOR REVIEW' and findings.get('blockers')
            and previous['body']==state['draft']['body'] and previous['question']==state['question']
            and signature(evidence)==state['sources']):
        state['findings']=findings
        atomic(FILE,state)
        print('::notice::Restored rejection findings for matching manuscript')


if __name__=='__main__':
    restore(Path('prior'))
