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


def record(question, stage, evidence=(), draft=None, review=None, rules='', findings=None):
    state = dict(question=question,stage=stage,saved=time.time(),model=os.getenv('GEMINI_MODEL'),
                 sources=signature(evidence),draft=draft,review=review,
                 policy=hashlib.sha256(rules.encode()).hexdigest())
    if findings and findings.get('status')!='READY FOR REVIEW' and findings.get('blockers'):
        state['findings']=findings
    atomic(FILE,state)


def matching(question, evidence, rules):
    state=load()
    if (state.get('question')==question and state['sources']==signature(evidence)
            and state['policy']==hashlib.sha256(rules.encode()).hexdigest()):
        return state
    return {}


def policy(selection):
    return Path('editorial_prompt.txt').read_text()+'\nEditorial category: '+selection['category']+'. Reader task: '+(selection.get('intent') or selection['question'])+'. Begin with a concise, standalone answer. Use descriptive heading questions and local citations. Examples are optional. Label any fictional scenario explicitly as Hypothetical example. Never predict outcomes. Cite all advice separately. Reject duplicate search intent in previous previews.'
