"""Offline sealed inventory and fresh AUTO boundaries."""
import json
import os
from pathlib import Path
import unittest
from unittest.mock import Mock,patch

import engine8
import evidence818 as e
import test_v818


class Ready(unittest.TestCase):
    setUp=test_v818.Research.setUp
    verify=test_v818.Research.verify

    def mode(self):
        self.enterContext(patch.dict(os.environ,READY_ONLY='true',GITHUB_ACTIONS='true',
            STRICT_CATEGORY='true',EDITOR_MODE='AUTO',NEW_CATEGORY='Default',GITHUB_RUN_ID='8248'))
        self.enterContext(patch('research.catalog',return_value=[]))
        self.enterContext(patch('evidence818.supply',side_effect=AssertionError('new research')))
        self.generate=Mock(side_effect=AssertionError('model request'))

    def test_empty(self):
        self.mode()
        self.assertEqual(engine8.choose(self.generate,[],{}),('',[],[]))
        self.generate.assert_not_called()

    def test_sealed_selection(self):
        self.mode()
        rows=self.verify()
        self.assertTrue(e.enqueue(self.item,rows,[]))
        with patch('feasibility85.shortlist',return_value=[self.item]),patch('ready815.reserve',return_value=True):
            q,verified,attempts=engine8.choose(self.generate,[],{})
        self.assertEqual(q,self.item['question'])
        self.assertEqual(len(verified),15)
        self.assertTrue(attempts[-1]['preflight'])
        self.generate.assert_not_called()
        self.assertFalse(list(e.queue(['Personal Growth'],[])))

    def entry(self):
        import main
        self.mode()
        Path('brief.txt').write_text('')
        Path('editorial.json').write_text('{}')
        Path('editorial_prompt.txt').write_text('offline')
        os.environ.update(GITHUB_OUTPUT='step.txt',DELIVERY='preview')
        for f in ('main.google_token','runtime812.prepare',
                  'budget82.check_service','budget82.check','main.collect','main.request'):
            self.enterContext(patch(f,return_value={} if f=='main.collect' else Mock()))
        main.google_token.return_value="offline"
        main.request.return_value.json.return_value={}
        self.enterContext(patch('project8122.verify',return_value='offline'))
        self.enterContext(patch('main.generate',self.generate))
        self.writer=self.enterContext(patch('main.write_article',side_effect=RuntimeError('entered writer')))
        return main.main

    def test_no_ready_exit(self):
        import budget82
        run=self.entry()
        before=budget82.LEDGER.read_bytes() if budget82.LEDGER.exists() else None
        with patch('pipeline84.begin',side_effect=AssertionError('archived pending')),patch('interrupted810.prepare',side_effect=AssertionError):
            run()
        self.assertEqual(Path('step.txt').read_text(),'no_ready=true\n')
        self.assertEqual(json.loads(Path('output/delivery.json').read_text())['status'],'NO_READY')
        self.assertEqual(before,budget82.LEDGER.read_bytes() if budget82.LEDGER.exists() else None)
        self.writer.assert_not_called()
        self.generate.assert_not_called()

    def test_auto_write_entry(self):
        run=self.entry()
        self.assertTrue(e.enqueue(self.item,self.verify(),[]))
        with patch('feasibility85.shortlist',return_value=[self.item]),patch('ready815.reserve',return_value=True):
            with self.assertRaisesRegex(RuntimeError,'entered writer'):
                run()
        self.assertEqual(len(self.writer.call_args.args[2]['checked_source_excerpts']),15)
        self.generate.assert_not_called()

    def test_access_recovery(self):
        self.mode()
        self.assertTrue(e.enqueue(self.item,self.verify(),[]))
        url=next(iter(self.pages))
        page=self.pages.pop(url)
        path=next((e.ROOT/'ready').glob('*.json'))
        original=path.read_bytes()
        with patch('feasibility85.shortlist',return_value=[self.item]),patch('ready815.reserve',return_value=True):
            self.assertFalse(engine8.choose(self.generate,[],{})[0])
            self.assertEqual(original,path.read_bytes())
            self.pages[url]=page
            self.assertTrue(engine8.choose(self.generate,[],{})[0])
        self.generate.assert_not_called()

    def test_hold(self):
        self.mode()
        self.assertTrue(e.enqueue(self.item,self.verify(),[]))
        e.suspend(self.item['question'],'visual or budget hold')
        self.assertFalse(engine8.choose(self.generate,[],{})[0])

    def test_conflicting_mode(self):
        self.mode()
        with self.assertRaises(ValueError):
            engine8.choose(self.generate,[],{},stock_only=True)

    def test_transient_cache(self):
        import research
        u=next(iter(self.pages))
        for reason,expected in [('ReadTimeout',True),('HTTP 403 or non-HTML',False)]:
            research.cache_save({u:dict(status='failed',time=100,ttl=7200,last_success=50,reason=reason)})
            with patch('research.time.time',return_value=3800),patch('research._fetch',return_value='fresh') as fetch:
                self.assertEqual(bool(research.fetch(u)),expected)
                self.assertEqual(fetch.called,expected)

    def test_diagnostics(self):
        from integrity8243 import unavailable
        for reason,outcome in [('ProxyError','connection_failure'),('ConnectTimeout','timeout'),
                ('HTTP 404 or non-HTML','moved_or_deleted'),('HTTP 403 or non-HTML','restricted'),
                ('HTTP 503 or non-HTML','temporary_service'),('extraction','extraction')]:
            self.assertEqual(unavailable('u','q',{'u':''},{'u':dict(reason=reason)}),outcome)
        self.assertEqual(unavailable('u','q',{},{}),'provider_not_visited')
        self.assertEqual(unavailable('u','q',{'_provider_limit':{'q':{'u'}}},{}),'exploration_limit')
        self.assertEqual(unavailable('u','q',{'u':''},{'u':dict(status='ok')}),'cache_mismatch')

    def test_university_routes(self):
        import research,source_first,auto82
        catalog=json.loads(Path(auto82.__file__).with_name('guides82.json').read_text())
        urls=catalog['careerfair']
        self.assertEqual(len(urls),len(set(urls)))
        pages={}
        def fetch(u,log):
            pages[u]=''
            return ''
        with patch('research.fetch',side_effect=fetch):
            source_first.collect(dict(question='Career fair?',urls=urls,guide='careerfair'),{},[])
        self.assertTrue(set(urls[:3])<=set(pages))
        self.assertTrue(all(research.allowed(u) for u in urls[:3]))
        self.assertEqual(source_first.institution(urls[1]),source_first.institution('https://careerservices.princeton.edu/guides/career-fairs'))

    def test_expiry_tie(self):
        import continuity821
        from test_v8245 import SupplyOrder
        fixture=SupplyOrder()
        fixture.setUp()
        def rank(days,estimate):
            item=dict(question='Example',category='Hobbies',usable=3,expiring_24h=days,
                      research893=dict(fixture.close,estimated_requests=estimate))
            return continuity821.stock_rank(item,set(),{})
        self.assertLess(rank(3,2),rank(0,2))
        self.assertGreater(rank(3,7),rank(0,2))

    def test_corrupt_seal(self):
        self.mode()
        self.assertTrue(e.enqueue(self.item,self.verify(),[]))
        path=next((e.ROOT/'ready').glob('*.json'))
        data=json.loads(path.read_text())
        data['payload']['verified'][0]['excerpt']='tampered'
        path.write_text(json.dumps(data))
        self.assertFalse(engine8.choose(self.generate,[],{})[0])
        self.generate.assert_not_called()

    def test_expired_lease(self):
        self.mode()
        self.assertTrue(e.enqueue(self.item,self.verify(),[]))
        import time
        with patch('time.time',return_value=time.time()+604801):
            self.assertFalse(engine8.choose(self.generate,[],{})[0])
        self.generate.assert_not_called()
