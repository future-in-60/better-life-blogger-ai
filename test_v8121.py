import json
import unittest
import tempfile
from pathlib import Path
from unittest.mock import Mock,patch
import budget82 as b
import runtime812 as rt
import research893 as r
from resilience import ServicePaused


class Primary(unittest.TestCase):
    def test_free_without_backup(self):
        d=dict(model=b.PRIMARY,day=b.today(),project_free=True,billing_disabled=True,
               free_model_confirmed=True,rpd=500,rpm=15,tpm=250000)
        self.assertTrue(rt.primary_policy(d,False,b.today()))
        for k in d:
            self.assertFalse(rt.primary_policy({x:v for x,v in d.items() if x!=k},False,b.today()))
        self.assertFalse(rt.primary_policy(dict(d,model=b.BACKUP),True,b.today()))
        self.assertFalse(rt.primary_policy(dict(d,billing_disabled=False),True,b.today()))

    def test_no_backup_needed_for_retry(self):
        from test_v812 import Failure
        wait=Mock()
        send=Mock(side_effect=[Failure(503),42])
        self.addCleanup(rt.ATTEMPT.set,0)
        with patch.dict(rt.POLICY,free_primary=True,free_backup=False),patch.object(rt,'room'):
            self.assertEqual(rt.dispatch('prose89',send,wait),42)
        self.assertEqual([c.args for c in send.call_args_list],[(b.PRIMARY,)]*2)
        self.assertEqual(wait.call_count,1)


class Optional(unittest.TestCase):
    def test_no_example_and_no_lost_grounding(self):
        from test_v811 import fixture
        from grounded89 import bindings
        draft,ev=fixture()
        draft['body']=draft['body'].split('<p>Hypothetical')[0]
        result=bindings(draft,ev)
        self.assertEqual(result['examples'],[])
        self.assertEqual(len(result['sources']),15)
        draft['body']+='<p>Do this and your health will improve.</p>'
        with self.assertRaises(ServicePaused):
            bindings(draft,ev)

    def test_real_section_path(self):
        from sections811 import compose
        from writing811 import slots
        plan=[dict(heading='Which choice?',sources=list(range(i,i+4))) for i in range(0,16,4)]
        ev=[dict(url='https://example.edu',excerpt=chr(65+i)*20) for i in range(16)]
        fields=slots(plan,ev,include_example=False)
        self.assertEqual(sum(f['target_words'] for f in fields.values())+8+16*3,1000)
        def generate(prompt,stage):
            group=json.loads(prompt[prompt.index('{'):])['slots']
            self.assertNotIn('example',group)
            return {k:v['excerpt'] for k,v in group.items()}
        with tempfile.TemporaryDirectory() as d:
            args=Path(d),fields,plan,'question','title','rules'
            self.assertEqual(compose(generate,*args),compose(self.fail,*args))

    def test_historical_comparison(self):
        rows=[dict(status='response',stage='source_check',request=1,items=48,selected=20),
              dict(status='response',stage='excerpts',request=2,items=18,new=18)]
        self.assertEqual(r.prior_yield(rows)['per_response'],9)
        rows[1].update(items=1,new=0)
        rows.append(dict(status='interrupted',request=3,stage='source_check',items=48))
        self.assertEqual(r.prior_yield(rows)['completed'],2)
        self.assertEqual(r.prior_yield(rows)['conversion'],0)


class LowYield(unittest.TestCase):
    import test_v893
    setUp=test_v893.ResearchYield.setUp

    def test_stop_after_one_of_many_then_zero(self):
        import audit895, targeted884 as t
        pages={url:'\n'.join('Study '+audit895.digest([url,i])+' for the course by scheduling reading and daily practice in advance.'
                             for i in range(60)) for url in self.pages}
        calls=[]
        def generate(prompt,stage):
            calls.append(stage)
            with patch.object(b.time,'time',return_value=1700000000+10*len(calls)):
                b.reserve(stage)
            ids=[k for doc in audit895.payload(prompt)['documents'].values() for k in doc]
            return dict(status='READY FOR REVIEW',excerpts=ids[:1] if stage=='source_check' else [],blockers=[])
        self.assertFalse(t.collect(self.q,pages,generate,[]))
        self.assertEqual(calls,['source_check','excerpts'])
