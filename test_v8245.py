"""Synthetic scheduling checks. No URL here represents a verified source."""
import time
import unittest
from unittest.mock import patch

import continuity821
import engine8
import hybrid816
import supply823
from test_relevance823 import TASKS


class SupplyOrder(unittest.TestCase):
    def setUp(self):
        self.close = dict(usable=3, verified=17, verified_words=400, institutions=2, conversion_leads=1,
                          possible=True, slots=6, estimated_requests=2, low_yield=True,
                          fresh_direct=1, fresh_orgs=1, signal_by_org={'new.edu': 1})
        self.deep = dict(verified=6, institutions=3, possible=True, slots=12, estimated_requests=6)

    def rank(self, counts, usable=3):
        item = dict(question='Example', category='Hobbies', usable=usable, research893=counts)
        with patch('supply819.history', return_value={}):
            return continuity821.stock_rank(item, set(), {})

    def test_affordable_new_provider_trial(self):
        self.assertEqual(hybrid816.admission(self.close),'trial')
        self.assertLess(self.rank(self.close), self.rank(self.deep))

    def test_no_boost_without_conditions(self):
        for change in (dict(fresh_orgs=0), dict(slots=1), dict(possible=False),
                       dict(verified_words=179), dict(estimated_requests=7), dict(conversion_leads=0)):
            with self.subTest(change=change):
                self.assertGreater(self.rank(dict(self.close, **change)), self.rank(self.deep))
        self.assertGreater(self.rank(self.close, 2), self.rank(self.deep))

    def test_reserve_two_real_trials(self):
        other=dict(self.close, estimated_requests=3)
        self.assertEqual(engine8.stock_discovery([self.close,other],{},5),(False,'reserve_two_refills'))
        self.assertTrue(engine8.stock_discovery([self.close,dict(other,fresh_direct=0)],{},5)[0])

    def test_rotate_equal_relevance_without_expanding_budget(self):
        urls=['https://'+host+'.edu/bird-identification/field-marks' for host in ('alpha','delta','sigma','zeta')]
        index=dict.fromkeys(urls,'identify birds birdwatching walk field marks')
        records={u:dict(time=time.time(),status='ok',attempts=2) for u in urls[2:]}
        records[urls[0]]=dict(time=time.time(),status='failed',ttl=3600)
        with patch('research.cache_load',return_value=records), patch('research.fetch',return_value='') as fetch:
            supply823.third(TASKS['birdwatch'],{},{},[],index)
            tried=[c.args[0] for c in fetch.call_args_list]
        self.assertEqual(len(tried),2)
        self.assertNotIn(urls[0],tried)
        self.assertIn(urls[1],tried)
