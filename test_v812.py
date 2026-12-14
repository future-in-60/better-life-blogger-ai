import unittest,json
from types import SimpleNamespace
from unittest.mock import Mock,patch
import runtime812 as rt
import budget82 as b
from resilience import ServicePaused


class Failure(Exception):
    def __init__(self,code,seconds=0):
        self.code=code
        self.response=SimpleNamespace(headers={'Retry-After':str(seconds)})
        super().__init__('private input')


class Dispatch(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(rt.POLICY,free_primary=True))
        self.room=self.enterContext(patch.object(rt,'room'))
        self.pause=self.enterContext(patch.object(b,'pause_model'))
        self.wait=Mock()
        self.addCleanup(rt.SWITCHED.set,False)
        self.addCleanup(rt.ATTEMPT.set,0)

    def send(self,*effects):
        self.call=Mock(side_effect=effects)
        return rt.dispatch('metadata',self.call,self.wait)

    def test_delay(self):
        self.assertEqual(self.send(Failure(503,55),'ok'),'ok')
        self.assertGreaterEqual(self.wait.call_args.args[0],55)
        self.assertEqual(self.call.call_count,2)

    def test_switch(self):
        with patch.object(rt,'secondary_ok',return_value=True):
            self.assertEqual(self.send(*[Failure(503)]*4,'ok'),'ok')
        self.assertEqual(self.call.call_args.args,(b.BACKUP,))
        self.assertEqual([int(x.args[0]//10) for x in self.wait.call_args_list],[3,6,12])

    def test_both_down(self):
        with patch.object(rt,'secondary_ok',return_value=True),self.assertRaises(ServicePaused):
            self.send(*[Failure(503)]*5)
        self.assertEqual(self.call.call_count,5)
        self.assertEqual(self.pause.call_count,2)

    def test_blocked(self):
        for code in (400,401,403,429):
            with self.assertRaises(ServicePaused) as err:
                self.send(Failure(code))
            self.assertNotIn('private',str(err.exception))
            self.wait.assert_not_called()

    def test_no_trial(self):
        self.assertFalse(rt.secondary_ok('metadata'))
        with self.assertRaises(ServicePaused):
            self.send(*[Failure(503)]*4)
        self.assertEqual(self.call.call_count,4)

    def test_no_free(self):
        rt.POLICY['free_primary']=False
        with self.assertRaises(ServicePaused):
            self.send(Failure(503))
        self.wait.assert_not_called()

    def test_cap(self):
        self.room.side_effect=b.QuotaStop('budget')
        with self.assertRaises(b.QuotaStop):
            self.send(Failure(503))
        self.wait.assert_not_called()

    def test_json(self):
        self.assertEqual(rt.unframe('```json\n{"a":1}\n```'),'{"a":1}')
        self.assertEqual(rt.unframe('bad {}'),'bad {}')

    def test_project_pricing_is_exact(self):
        from bs4 import BeautifulSoup as Soup
        md='## Gemini 3.5 Flash Lite\n| service | Free Tier |\n| input | free of charge |\n| output | free of charge |'
        self.assertTrue(rt.free(Soup(md,'html.parser'),b.PRIMARY))
        self.assertFalse(rt.free(Soup(md,'html.parser'),b.BACKUP))
        self.assertFalse(rt.free(Soup(md.replace('output','image'),'html.parser'),b.PRIMARY))

    def test_backup_only_for_tested_stage(self):
        with patch.object(rt,'secondary_ok',side_effect=lambda s:s=='metadata'):
            self.send(*[Failure(503)]*4,'ok')
            self.assertEqual(self.send('again'),'again')
            self.assertEqual(self.call.call_args.args,(b.BACKUP,))
            with self.assertRaises(ServicePaused):
                rt.dispatch('visual',self.fail)

    def test_omission_without_invented_assignments(self):
        import grounded89 as g
        prompt=g.OUTLINE+json.dumps(dict(question='test',plan_points=True,sources=[dict(id=i) for i in range(6)]))
        data={s:s+'?' for s in g.SECTIONS}
        data.update({'source_'+str(i):g.SECTIONS[i%4] for i in range(5)})
        data.update({'point_'+str(i):'independent point' for i in range(5)})
        data.update(opening_source='source_0',point_5='exclude: duplicate')
        plan=g.outline_result(prompt,json.dumps(data))
        self.assertEqual({i for s in plan['sections'] for i in s['sources']},set(range(5)))
        data['point_5']='Possible action'
        with self.assertRaises(ServicePaused):
            g.outline_result(prompt,json.dumps(data))


class Accounting(unittest.TestCase):
    import test_v893
    setUp=test_v893.ResearchYield.setUp

    def test_two_attempts_two_reservations(self):
        call=Mock(side_effect=[Failure(503),42])
        b.bind(self.q,recovery=True)
        clock=iter(range(1000000000,1000004000,10))
        with patch.dict(rt.POLICY,free_primary=True),patch.object(b.time,'time',side_effect=lambda:next(clock)):
            b.bind(self.q,recovery=True)
            self.assertEqual(rt.dispatch('source_check',lambda m:b.invoke('source_check',call,model_id=m),lambda _:None),42)
            state=b.read()
            self.assertEqual(state['run_calls'],2)
            self.assertEqual(state['research_calls'],2)
            row=state['manuscripts'][b.identity(self.q)]
            self.assertEqual((row['total'],row['recovery']),(2,2))
        rt.ATTEMPT.set(0)

    def test_unverified_day(self):
        import os
        prior=b.read()
        prior.update(day='2025-01-01',stages={'visual':303})
        b.save(prior)
        with patch.dict(os.environ,GITHUB_ACTIONS='true'),patch.dict(rt.POLICY,reset=False):
            self.assertEqual(b.check()['stages'],{'visual':303})

    def test_interrupted_research_deprioritized(self):
        import targeted884 as t
        import research893 as r
        from unittest.mock import patch
        import time
        q=self.q
        path=t.ROOT/b.identity(q)/'current.json'
        data=dict(question=q,created=time.time(),events=[dict(status='interrupted')],
                  seen=['prior'],calls=3,verified=[],pending={})
        b.atomic(path,data)
        self.assertIn(q,t.priorities())
        forecast=dict(verified=0,institutions=0,remaining=80,potential_orgs=4,pending=0,possible=True)
        with patch.object(t,'potential',side_effect=[dict(forecast,low_yield=True),forecast]):
            rows=r.portfolio([dict(question=k,live85={}) for k in [q,'next']])
            self.assertEqual(rows[0]['question'],'next')

    def test_usage_not_estimates(self):
        from audit88 import model_totals
        fail=dict(model_id=b.PRIMARY,attempt=1,error='503',reserved_tpm=1000)
        retry=dict(model_id=b.PRIMARY,attempt=2,retry_index=1,actual_total=50)
        switched=dict(model_id=b.BACKUP,attempt=3,switch='persistent_503',actual_total=20)
        counts=model_totals([fail,retry,switched])
        self.assertEqual(counts[b.PRIMARY]['missing_tokens'],1)
        self.assertEqual(counts[b.PRIMARY]['tokens'],50)
        self.assertEqual(counts[b.PRIMARY]['retry_responses'],1)
        self.assertEqual(counts[b.BACKUP]['fallback_calls'],1)
        with self.assertRaises(ValueError):
            model_totals([retry,retry])
