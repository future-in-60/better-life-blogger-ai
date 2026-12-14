import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from collections import Counter
import budget82 as b
import daily8123 as d
import test_v87

class Pacific(unittest.TestCase):
    def setUp(self):
        test_v87.Offline.setUp(self)
        self.clock=datetime(2026,12,14,23,59,58,tzinfo=b.PACIFIC).timestamp()
        seed=self.seed=json.loads(Path(__file__).with_name('migration8123.json').read_text())
        stages=Counter(seed['stages'])
        runs={}
        for k,(_,stage) in seed['requests'].items():
            stages[stage]+=1
            run,num=k.rsplit('/',1)
            runs[run]=[int(num),0]
        self.state=b.read()
        self.state.update(day=seed['day'],stages=dict(stages),runs=runs,
                          manuscripts={'old':dict(total=397)},models={b.PRIMARY:397})

    def start(self):
        d.migrate(self.state,self.seed,self.seed['sha'])
        b.save(d.roll(self.state,b.today()))
        b.bind('new')

    def test_seed(self):
        self.start()
        self.assertEqual(d.totals(b.read()),{'2026-12-13':303,'2026-12-14':94})
        d.activate()
        self.assertEqual(sum(d.totals(b.read()).values()),397)

    def test_bad_digest(self):
        with self.assertRaises(b.QuotaStop):
            d.migrate(self.state,self.seed,'bad')

    def test_timestamp_boundary(self):
        self.start()
        b.reserve('excerpts')
        b.reserve('excerpts')
        s=b.read()
        self.assertEqual(list(d.totals(s).values()),[303,95,1])
        self.assertEqual(s['models'],{b.PRIMARY:1})
        self.assertEqual(s['runs']['10/1'],[2,2])
        self.assertEqual(s['manuscripts'][b.identity('new')]['total'],2)
        self.assertGreaterEqual(s['starts'][1]-s['starts'][0],6.1)

    def test_stale(self):
        self.start()
        old=b.LEDGER.read_bytes()
        b.reserve('visual')
        b.LEDGER.write_bytes(old)
        with self.assertRaises(b.QuotaStop):
            b.read()

    def test_concurrent(self):
        self.start()
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(b.reserve,['visual']*5))
        self.assertEqual(len(b.read()['reservations']),99)
        self.assertEqual(sum(d.totals(b.read()).values()),402)

    def test_dst(self):
        for m,day,h in [(3,8,23),(11,1,25)]:
            t=datetime(2026,m,day,tzinfo=b.PACIFIC).timestamp()
            self.assertEqual(d.day_of(t),d.day_of(t+3600*h-1))
            self.assertNotEqual(d.day_of(t),d.day_of(t+3600*h))

    def test_only_reject_quantity_slot(self):
        from sections811 import fix_quantity
        from resilience import ServicePaused
        self.start()
        fields={'p3':dict(excerpt='Practice with a friend.'),'p6':dict(excerpt='Bring a resume.')}
        old={'p3':'Practice for 30 minutes.','p6':'Bring a resume.'}
        def correct(prompt,stage):
            self.assertEqual(list(json.loads(prompt[prompt.index('{'):])['slots']),['p3'])
            return {'p3':'Practice with a friend.'}
        out=fix_quantity(old,fields,'new',0,correct,Path('.'),'key')
        self.assertEqual(out['p6'],old['p6'])
        self.assertNotEqual(out['p3'],old['p3'])
        with self.assertRaises(ServicePaused):
            fix_quantity(old,fields,'new',0,lambda *_:{'p3':'Try 15 minutes.'},Path('.'),'key')

    def test_scope(self):
        from editorial83 import unsupported_count
        source='Write three or four sentences describing the work.'
        self.assertTrue(unsupported_count('Write two sentences.',source))
        self.assertTrue(unsupported_count('Write four sentences.',source))
        self.assertTrue(unsupported_count('Write three or four paragraphs.',source))
        self.assertFalse(unsupported_count('Use three to four sentences.',source))
