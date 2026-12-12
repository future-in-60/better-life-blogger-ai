import json
from pathlib import Path
from budget82 import atomic, LEDGER, today
from quality import history,remember
from resume82 import record,policy

def restore(root):
    def read(key): return json.loads((root/(key+'.json')).read_text())
    if LEDGER.exists(): return
    ledger=read('gemini-budget')
    if ledger['day']==today():
        assert ledger['run'][0]=='48958089134'
        ledger['models']={'gemini-3.5-flash-lite':sum(ledger['stages'].values())}
        atomic(LEDGER,ledger)
    selection=read('selection')
    draft=read('write')
    assert draft['question']==selection['question'] and draft['status']=='HOLD'
    record(draft['question'],'review',read('evidence-checked'),draft,rules=policy(selection),findings=read('review'))
    if not history():
        remember('How can parents build a stronger relationship with a young child through everyday conversation and play?', 'Relationships', 'How Caregivers Can Build Stronger Connections with Young Children Through Play and Active Listening')
        remember('How can students plan an effective study routine for an upcoming exam?', 'Personal Growth','How to Turn Your Course Syllabus Into a Realistic Exam Revision Schedule')
    print('::notice::'+json.dumps(dict(history=len(history()),sources=len(read('evidence-checked')),stage='review',previous_calls=sum(ledger['stages'].values()))))

restore(Path('prior'))
