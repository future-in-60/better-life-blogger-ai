"""Stock admission regressions with synthetic pages only."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import budget82
import hybrid816 as hybrid
import intelligence8242 as intel
import integrity8243
import pipeline8244
import source_first
import targeted884 as target
import test_admission8234 as fixture

Q = 'How do you prepare for a career fair, talk with recruiters and follow up afterward?'
U = 'https://careerdevelopment.princeton.edu/fairfaqs'
T = 'Bring your resume to the career fair when you meet recruiters.'
V = 'Talk with recruiters at the career fair about the skills you can offer.'


@patch.dict(os.environ, RESEARCH_STOCK='true')
class Admission(unittest.TestCase):
    def test_local_instruction(self):
        pairs = [(U,T),(U,V)]
        selected = intel.select(dict(question=Q),pairs,[],[],{U:T+'\n'+V})
        self.assertEqual(selected,pairs)
        self.assertEqual(target.trial_leads(Q,selected,[]),pairs)

    def test_limits(self):
        for text in ('The career fair is an annual event for recruiters.',
                     'Bring lunch for the picnic. The career fair attracts recruiters.'):
            self.assertFalse(target.trial_leads(Q,[(U,text)],[]))
        self.assertFalse(intel.select(dict(question=Q),[(U,T)],[],[],{U:'Do not forget this exception. '+T}))

    def test_park_only_screened(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(hybrid,'ROOT',Path(tmp)):
            def keys(t):
                return list(hybrid.supply_keys(t))
            hybrid.park(Q,dict(supply_hashes=keys('old')))
            hybrid.park(Q,dict(supply_hashes=keys(T)+keys(V),submitted_hashes=keys(T)))
            spent=json.loads((Path(tmp)/budget82.identity(Q)/'spent.json').read_text())
            self.assertTrue(hybrid.spent_text('old',spent))
            self.assertTrue(hybrid.spent_text(T,spent))
            self.assertFalse(hybrid.spent_text(V,spent))
            self.assertTrue(hybrid.fresh_supply(Q,[dict(excerpt=V),dict(excerpt='another instruction')],13,{},False))
            self.assertFalse(hybrid.fresh_supply(Q,[dict(excerpt=V)],13,{},False))

    def test_trial_history(self):
        old=dict(seen=[('https://other.edu/a',T)])
        pairs=[(U,T),(U,V)]
        self.assertEqual(target.trial_pairs(pairs,old,[]),[(U,V)])
        self.assertFalse(target.trial_pairs(pairs,old,[dict(url=U,excerpt='existing')]))

    def test_partial_budget(self):
        counts=dict(possible=True,verified=5,institutions=2,slots=2,stalled=True,fresh_orgs=1,fresh_direct=4)
        self.assertEqual(hybrid.admission(counts),'spent')
        self.assertEqual(hybrid.admission(dict(counts,fresh_direct=10,slots=1)),'budget')
        self.assertEqual(hybrid.admission(dict(counts,fresh_direct=10)),'trial')
        self.assertEqual(hybrid.admission(dict(counts,fresh_direct=10,trial_complete=False)),
                         'trial_window_insufficient')

    def test_access(self):
        urls=json.loads(Path('guides82.json').read_text())['careerfair'][:3]
        row={}
        self.addCleanup(integrity8243.audit.reset,integrity8243.audit.set({Q:row}))
        def fetch(u,log):
            if u==urls[0]:
                log.append(dict(reason='ReadTimeout'))
            elif u==urls[1]:
                log.append(dict(http=200))
                return T
            else:
                log.append(dict(cached=True,reason='HTTP 403 or non-HTML'))
            return ''
        with patch('research.fetch',side_effect=fetch):
            source_first.collect(dict(question=Q,urls=urls),{},[])
        for stage in ('select','direct','source_check'):
            pipeline8244.observe(Q,stage,[(urls[1],T)],{urls[1]:T})
        docs=pipeline8244.document_counts(row['_access'],row['_flow'])
        a,b,c=[docs[budget82.identity(u)] for u in urls]
        self.assertEqual(a['outcome'],'ReadTimeout')
        self.assertEqual((b['selected'],b['direct'],b['submitted']),(1,1,1))
        self.assertTrue(b['extracted'])
        self.assertFalse(c['attempted'])
        self.assertEqual(c['cache'],'negative')
        self.assertNotIn(T,json.dumps(docs))


class Stock(unittest.TestCase):
    setUp=fixture.Admission.setUp
    simulate=fixture.Admission.simulate

    def test_screen_log(self):
        with patch.object(hybrid,'park',wraps=hybrid.park) as parked:
            self.simulate(case='source_check')
        q,forecast=parked.call_args.args
        rejected=json.loads((intel.ROOT/budget82.identity(q)/'screen.json').read_text())
        self.assertTrue(rejected)
        self.assertEqual({'claim:'+k for k in rejected},
                         {k for k in forecast['submitted_hashes'] if k.startswith('claim:')})

    def test_trial_window(self):
        import test_v8244
        import test_v8243
        from test_relevance823 import TASKS
        q=TASKS['birdwatch']['question']
        test_v8244.Transfer.history(self,q,'https://three.edu/c')
        predictions=[]
        original=target.potential
        def forecast(*args,**kwargs):
            result=original(*args,**kwargs)
            predictions.append(result['fresh_direct'])
            return result
        with patch('batch841.MAX_ITEMS',1),patch.object(target,'potential',side_effect=forecast):
            self.simulate('birdwatch',replacement=test_v8243.BIRD[:3])
        row,=json.loads(Path('output/pipeline8244.json').read_text())['candidates']
        self.assertEqual(row['mode'],'trial')
        self.assertEqual(row['delivered'],1)
        self.assertEqual(predictions,[1]*len(predictions))
        self.assertTrue(predictions)
        self.assertGreater(row['stages']['trial_window']['excluded'],0)
