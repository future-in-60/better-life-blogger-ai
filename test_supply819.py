import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import research
import supply819 as s

class Supply(unittest.TestCase):
    def test_shares(self):
        with TemporaryDirectory() as d, patch.object(s,'FILE',Path(d)/'test.json'):
            group={'1':('https://a.edu/x','a'),'2':('https://b.edu/y','b')}
            s.record(group,'excerpts',3,{'1'},{'2'})
            rows=s.history()
            self.assertEqual(sum(x['request_share'] for x in rows.values()),3)
            self.assertGreater(s.quality(rows,'a.edu'),s.quality(rows,'b.edu'))
            self.assertEqual(rows['b.edu']['new'],0)

    def test_backoff(self):
        with TemporaryDirectory() as d, patch.object(research,'cache_path',return_value=Path(d)/'cache'),patch.object(research,'_fetch',return_value='') as fetch:
            url='https://a.edu/x'
            for now in (0,301,602):
                with patch('research.time.time',return_value=now):
                    research.fetch(url)
            self.assertEqual(fetch.call_count,2)

    def test_cached_partial(self):
        import topic814 as t, os, time
        q='How can students manage procrastination while studying?'
        url='https://a.edu/procrastination'
        task=dict(question=q,terms85=['procrastination'],urls=[],category='Personal Growth',guide='auto1')
        pool={'auto1':dict(task=task,state='EXHAUSTED',verified=11,orgs=7)}
        with patch.dict(os.environ,RESEARCH_STOCK='true'),patch.object(t,'atomic'),patch.object(t,'load',side_effect=[pool,{url:'procrastination'}]),patch.object(research,'cache_load',return_value={url:dict(status='failed',time=time.time())}),patch.object(research,'fetch') as fetch:
            self.assertEqual(t.resumable({},[],{q}),[])
            fetch.assert_not_called()

    def test_generic_instructions(self):
        self.assertFalse(s.topical('Set tasks. Complete tasks. Review tasks.',{'tasks','roomm'},{'roommates','chores'}))
        self.assertTrue(s.topical('Roommates can discuss chores.',{'chore','roomm'},{'roommates','chores'}))

    def test_old_provider_retained_but_refetched(self):
        import source_first
        cached='https://a.edu/verified'
        item=dict(guide='auto123',question='How to study?',urls=['https://b%d.edu/x'%i for i in range(16)])
        with patch.object(s,'providers',return_value=[cached]),patch.object(research,'fetch',return_value='') as fetch:
            self.assertEqual(source_first.collect(item,{},[]),{})
            self.assertIn(cached,[c.args[0] for c in fetch.call_args_list])
            self.assertEqual(fetch.call_count,16)
