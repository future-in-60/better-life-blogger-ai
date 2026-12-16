import os
import unittest
from unittest.mock import patch, Mock
import evidence818 as e
import test_v818
import budget82
import targeted884
import ready815


class Stock(unittest.TestCase):
    setUp=test_v818.Research.setUp
    verify=test_v818.Research.verify

    def test_draft_uses_sealed_revalidated_research_without_discovery(self):
        import engine8
        q=self.item['question']
        rows=self.verify()
        self.assertTrue(e.enqueue(self.item,rows,[]))
        state=budget82.read()
        state['manuscripts'][budget82.identity(q)]['total']=6
        budget82.save(state)
        self.enterContext(patch.dict(os.environ,GITHUB_ACTIONS='true',EDITOR_MODE='AUTO',
            GITHUB_RUN_ID='819',STRICT_CATEGORY='true',NEW_CATEGORY='Personal Growth'))
        self.enterContext(patch('feasibility85.shortlist',return_value=[self.item]))
        self.enterContext(patch('evidence818.supply',side_effect=AssertionError('new search')))
        self.enterContext(patch('ready815.reserve',return_value=True))
        generate=Mock(side_effect=AssertionError('unexpected model request'))
        selected,verified,attempts=engine8.choose(generate,[],{})
        self.assertEqual((selected,len(verified)),(q,15))
        self.assertTrue(attempts[-1]['sufficient'])
        self.assertEqual(budget82.read()['manuscripts'][budget82.identity(q)]['total'],6)
        self.assertFalse(list(e.queue(['Personal Growth'],[])))

    def test_stock_has_no_writer_reserve(self):
        with patch('budget82.read',return_value={'stages':{'visual':395}}):
            self.assertEqual(targeted884.remaining('question',protect=True)[1],0)
            with patch.dict(os.environ,RESEARCH_STOCK='true'):
                self.assertEqual(targeted884.remaining('question',protect=True)[1],5)
                self.assertEqual(ready815.minimum('source_check'),1)
                self.assertEqual(ready815.minimum('excerpts'),0)

    def test_outcomes(self):
        for reason,expected in [('HTTP 403 or non-HTML','restricted'),('redirect limit','redirect'),
                ('HTTP 404 or non-HTML','HTTP 404'),('','extraction'),('Timeout','Timeout')]:
            self.assertEqual(e.transport('',dict(reason=reason,status='failed')),expected)
        self.assertEqual(e.transport('',{}),'unknown')

    def test_alternate_hosts(self):
        links={'https://a.edu/study-notes':'study notes','https://b.edu/study-notes':'study notes',
               'https://c.edu/other':'other'}
        with patch('topic814.load',return_value=links):
            urls=list(e.alternatives(dict(terms=['study','notes']),
                      dict(potential_by_org={'a.edu':5}),{},{}))
        self.assertEqual(urls,['https://b.edu/study-notes'])

    def test_incomplete_not_reopened_without_new_supply(self):
        import topic814
        row=dict(task=self.item,verified=8,orgs=6,state='EXHAUSTED')
        self.item.update(terms85=['study'],urls=list(self.pages))
        topic814.atomic(topic814.POOL,{'auto':row})
        self.assertEqual(topic814.resumable({},[],{self.item['question']}),[])

    def test_route_bias_requires_both_samples(self):
        data={'passages':dict(attempts=20,ready=10),'autonomous':dict(attempts=19,ready=4)}
        task=dict(guide='supply123')
        self.assertEqual(e.preference(task,data),0)
        data['autonomous']['attempts']=20
        self.assertEqual(e.preference(task,data),0.5)

    def test_partial_queue_rechecks_only_unclaimed_candidates(self):
        import topic814
        self.item.update(terms85=['study'],urls=list(self.pages))
        priority={self.item['question']}
        for state in ['HOLD','WRITABLE','APPROVED','TEMPORARY']:
            row=dict(task=self.item,verified=8,orgs=6,state=state)
            topic814.atomic(topic814.POOL,{'auto':row})
            self.assertEqual(bool(topic814.resumable({},[],priority)),state=='TEMPORARY')

    def test_partial_retains_providers_and_new_urls_inside_fetch_limit(self):
        import topic814
        urls=['https://a.edu/page'+str(i) for i in range(19)]
        self.item.update(terms85=['study'],urls=urls)
        q=self.item['question']
        topic814.atomic(topic814.POOL,{'auto':dict(task=self.item,verified=8,orgs=6,state='TEMPORARY')})
        topic814.atomic(targeted884.ROOT/budget82.identity(q)/'current.json',
                        dict(question=q,created=0,keys=dict.fromkeys(urls[:16]),verified=[dict(url=urls[15])]))
        with patch.dict(os.environ,RESEARCH_STOCK='true'):
            task=topic814.resumable({},[],{q})[0]
        self.assertEqual(len(task['urls']),16)
        self.assertTrue(set(urls[15:])<=set(task['urls']))
