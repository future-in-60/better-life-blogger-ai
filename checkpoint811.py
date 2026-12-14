"""Finish the interrupted, already charged example edit. Never grant another round."""
import json
from pathlib import Path
from bs4 import BeautifulSoup

import budget82
from checkpoint885 import fingerprint,validate_usage
from blocks864 import require
from editorial83 import blocks
from grounded89 import bindings,example_text
from integrity87 import protect
from quality import audit

ORIGIN='49221382563'
COMMIT='e2d8488cb3ebb5479daa5f5828d0d0f082287166'
LEDGER='a7242fa48496e56aad9c04aa2cf8e9e69ce1582b8e4c050e872bf865eb9977fc'


def validate(state,read):
    q=state['question']
    ev=read('evidence-checked')
    draft=read('write')
    review=read('review')
    hold=read('hold84')
    selection=read('selection')
    require(read('run-info')==dict(run_id=ORIGIN,commit=COMMIT,version='8.11.0')
            and selection['guide']=='dementiatalk' and state['stage']=='review'
            and q=='How can family members make conversation easier for a loved one with dementia?'
            and state['draft']==draft and draft.get('bound89') and draft['status']=='HOLD'
            and state.get('findings')==review==hold['review'] and review['rejected']==[20]
            and review['status']=='HOLD' and review['blockers']
            and hold['pause']==read('pause') and hold['pause']['kind']=='server'
            and hold['delivery']['status']=='HOLD' and not hold['delivery']['blogger_write_attempted'],
            'Unexpected interrupted example')
    root=Path('source86')
    key=budget82.identity(q)
    snapshot=root/'new89'/key/fingerprint([draft,review,ev])/'original.json'
    research=root/'targeted884'/key/(ORIGIN+'-1.json')
    require(json.loads(snapshot.read_text())==draft and json.loads(research.read_text())['verified']==ev
            and json.loads((root/'last-hold84.json').read_text())==hold
            and len(ev)==16 and audit(draft['body'],[])['words']==845
            and bindings(draft,ev)==read('bindings89') and bindings(draft,ev)['examples']==['20'],
            'Source snapshot mismatch')
    last,prior=validate_usage(ORIGIN,q,read,LEDGER)
    require(last['stage']=='example89' and last['error']=='503'
            and prior==dict(total=8,recovery=0,rounds=['new-0','new-1'])
            and budget82.read()['manuscripts'][key]['rounds']==prior['rounds'],
            'No interrupted example round')
    return draft,review


def finish_example(draft,ev):
    soup=BeautifulSoup(draft['body'],'html.parser')
    nodes=blocks(soup)
    require(bindings(draft,ev)['examples']==['20'] and nodes[20].name=='p','Misplaced example')
    nodes[20].string=example_text(
        'Imagine visiting your aunt and wondering what to talk about. You have a family album '
        'in your bag, but you would rather sit together and listen to a favorite song. '
        'You decide to leave the album in your bag and ask, “Would you like some music?”')
    result=dict(draft,body=str(soup))
    require(bindings(result,ev)==bindings(draft,ev),'Lost example bindings')
    return protect(draft,result,ev)
