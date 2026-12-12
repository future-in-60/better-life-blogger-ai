"""Resume only against a fresh match of the selected sources and duplicate checks."""
import hashlib
import json
import os
import time
from pathlib import Path
from budget82 import atomic

FILE = Path('checkpoint/pending-auto.json')
TTL = 7*86400


def load():
    if FILE.exists():
        row = json.loads(FILE.read_text())
        if 0 <= time.time()-row['saved'] < TTL and row['model']==os.getenv('GEMINI_MODEL'):
            return row
    return {}


def signature(evidence):
    pairs = sorted((e['url'],e['excerpt']) for e in evidence)
    return hashlib.sha256(json.dumps(pairs).encode()).hexdigest()


def record(question, stage, evidence=(), draft=None, review=None, rules=''):
    state = dict(question=question,stage=stage,saved=time.time(),model=os.getenv('GEMINI_MODEL'),
                 sources=signature(evidence),draft=draft,review=review,
                 policy=hashlib.sha256(rules.encode()).hexdigest())
    atomic(FILE,state)


def matching(question, evidence, rules):
    state=load()
    if (state.get('question')==question and state['sources']==signature(evidence)
            and state['policy']==hashlib.sha256(rules.encode()).hexdigest()):
        return state
    return {}


def import_previous(folder):
    # One-time migration from the failed photo verification, never a new brief.
    def read(name):
        return json.loads((folder/(name+'.json')).read_text())
    selection=read('selection')
    draft=read('write')
    review=read('review')
    evidence=read('evidence-checked')
    if (not selection.get('automatic') or selection['question']!=draft['question']
            or any(row.get('status')!='READY FOR REVIEW' or row.get('blockers') for row in (review,draft))
            or read('quality')['blockers'] or read('run-info')['run_id']!='48909398360'):
        raise ValueError('Prior draft not eligible')
    record(selection['question'],'photos',evidence,draft,review,policy(selection))
    print('::notice::Recovered approved manuscript awaiting photos')


def policy(selection):
    return Path('editorial_prompt.txt').read_text()+'\nEditorial category: '+selection['category']+'. Reader task: '+(selection.get('intent') or selection['question'])+'. Begin with a concise, standalone answer. Use descriptive heading questions, local citations and a labeled hypothetical example. Reject duplicate search intent in previous previews.'


if __name__=='__main__':
    if not FILE.exists():
        import_previous(Path('prior'))
