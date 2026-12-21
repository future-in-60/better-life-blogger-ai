import unittest
import test_v818
from unittest.mock import patch
import topic814
import hybrid816
import targeted884


class StockGate(unittest.TestCase):
    def setUp(self):
        self.tomato = dict(verified=6, institutions=3, estimated_requests=18,
                           slots=11, possible=True, prior=dict(completed=4, per_response=.5))

    def test_second_tomato_run(self):
        self.assertEqual(hybrid816.admission(self.tomato), 'over_budget')
        self.assertEqual(hybrid816.admission(dict(self.tomato, estimated_requests=10), 8), 'over_budget')

    def test_new_supply_only_one_trial(self):
        c=dict(self.tomato, fresh_direct=9, fresh_orgs=2)
        self.assertEqual(hybrid816.admission(c), 'trial')
        self.assertEqual(hybrid816.admission(c,1), 'budget')
        self.assertEqual(hybrid816.admission(dict(c,fresh_orgs=0)), 'over_budget')

    def test_empty_retry_and_pending(self):
        c=dict(self.tomato, stalled=True, estimated_requests=2)
        self.assertEqual(hybrid816.admission(c), 'spent')
        self.assertEqual(hybrid816.admission(dict(c, pending=10, one_audit_possible=True),1), 'audit')
        self.assertEqual(hybrid816.admission(dict(c, interrupted=True)), 'resume')

    def test_fresh_does_not_count_mirrors(self):
        text='Listen to the other person without interrupting and reflect their feelings.'
        old=dict(keys={'https://old.edu/a':'key'},seen=[['https://old.edu/a',text]])
        pairs=[('https://new.edu/a',text),('https://old.edu/a','another sentence')]
        self.assertEqual(hybrid816.new_supply(pairs,old,[]),(0,0))

    def test_budget_protects_writing(self):
        import budget82,os
        state=dict(stages={'source_check':150},runs={'abc/1':[12,8]},
                   manuscripts={budget82.identity('q'):{'total':21}})
        with patch.dict(os.environ,RESEARCH_STOCK='true',GITHUB_RUN_ID='abc',GITHUB_RUN_ATTEMPT='1'),patch.object(budget82,'read',return_value=state):
            self.assertEqual(targeted884.remaining('q'),(8,2))
            self.assertEqual(state['manuscripts'][budget82.identity('q')]['total'],21)

    def test_rejection_trace(self):
        records=[]
        idea=dict(question='How can I clean a brush between painting sessions?',category='Hobbies',ids=[2])
        topic814.accept([idea],[],{},[],['Hobbies'],records)
        self.assertEqual(records[0]['reason'],'invalid_documents')
        self.assertTrue(records[0]['guide'].startswith('auto'))

    def test_trace_preserves_distinct_prior_states(self):
        old='How can you make a birdbath and keep fresh water in your yard for wildlife?'
        idea=dict(question='How can beginners attract birds to their yard and maintain a clean birdbath with fresh water?',category='Hobbies')
        for state in ('APPROVED','HOLD','EXHAUSTED','RESEARCHING'):
            traces=[]
            pool={'old':dict(task=dict(question=old,category='Hobbies'),state=state)}
            self.assertFalse(topic814.accept([idea],[],pool,[],['Hobbies'],traces))
            self.assertEqual((traces[0]['reason'],traces[0]['state']),('intent_overlap',state))
            self.assertEqual(pool['old']['state'],state)

    def test_discovery_is_not_approval(self):
        pages=[(f'https://{x}.edu/photos',[x,'cameras',['camera','tripod'],10]) for x in 'abc']
        q='How can you photograph birds near a birdbath using a tripod?'
        idea=dict(question=q,category='Hobbies',ids=[0,1,2],terms=['camera','tripod'],photos=['camera','tripod','lens'])
        old=dict(question='How can you make a birdbath and keep fresh water in your yard for wildlife?')
        pool={}
        records=[]
        topic814.accept([dict(idea,photos=[]),dict(idea,ids=[0]),idea],pages,pool,[old],['Hobbies'],records)
        self.assertEqual([r['reason'] for r in records],['photo_queries','institution_gap','discovered'])
        self.assertEqual(pool[records[-1]['guide']]['state'],'DISCOVERED')

    def test_context_and_action_not_just_keywords(self):
        from precision822 import local_signal
        q='How can gardeners mix potting soil properly and space tomato plants in containers for better growth?'
        self.assertEqual(local_signal(q,'Related links for tomato plants in containers',True),0)
        self.assertEqual(local_signal(q,'Check the weather before travelling abroad.',False),0)
        self.assertGreater(local_signal(q,'Avoid packing it down before planting.',True),0)
        self.assertGreater(local_signal(q,'Mix the potting soil before filling the tomato containers.',False),1)

    def test_zero_in_large_batch_is_distinct_from_transport(self):
        self.assertEqual(hybrid816.admission(dict(self.tomato,estimated_requests=4,empty_batch=True)),'spent')
        self.assertEqual(hybrid816.admission(dict(self.tomato,estimated_requests=4,interrupted=True)),'resume')




class StockPath(unittest.TestCase):
    setUp=test_v818.Research.setUp

    def test_no_request_for_over_budget_before_bind(self):
        import os,engine8
        from unittest.mock import Mock
        self.item['research893']=dict(verified=6,institutions=3,estimated_requests=18,slots=11,possible=True)
        send=Mock(side_effect=AssertionError)
        with patch.dict(os.environ,GITHUB_ACTIONS='true',RESEARCH_STOCK='true',FOCUS_GUIDE='',EDITOR_MODE='AUTO'):
            for name,result in [('auto82.rank',[]),('feasibility85.shortlist',[]),('evidence818.supply',[]),('supply819.shared_pages',[]),
                                ('topic814.resumable',[]),('topic814.sample',None),('topic814.prepare',[]),
                                ('research893.portfolio',[self.item]),('targeted884.remaining',(1,11))]:
                self.enterContext(patch(name,return_value=result))
            with patch('budget82.bind') as bind:
                self.assertEqual(engine8.choose(send,[],{},stock_only=True),('',[],[]))
                bind.assert_not_called()
                send.assert_not_called()

    def test_trial_stops_after_single_screen_and_audit(self):
        from unittest.mock import Mock
        import test_v884
        q=self.item['question']
        def partial(prompt,stage):
            response=test_v884.Research.yes(prompt,stage)
            response['excerpts']=response['excerpts'][:4]
            return response
        send=Mock(side_effect=partial)
        with patch('review822.direct',side_effect=lambda q,pairs:pairs):
            rows=targeted884.collect(q,self.pages,send,[],reserve=True,mode='trial')
        self.assertEqual([c.args[1] for c in send.call_args_list],['source_check','excerpts'])
        self.assertEqual(len(rows),4)
