"""Offline routing only. No university content or approved evidence fixtures."""
import os
import unittest
from unittest.mock import patch

import auto82
import research
import source_first


class UniversitySupply(unittest.TestCase):
    def test_dance(self):
        self.check_route('dancing', {'ucdavis.edu', 'washington.edu', 'ucla.edu'})

    def test_fair(self):
        self.check_route('careerfair', {'psu.edu', 'kennesaw.edu', 'rutgers.edu'})

    @patch.dict(os.environ, RESEARCH_STOCK='true', NEW_CATEGORY='Default')
    def check_route(self, guide, institutions):
        with patch('pipeline84.held', return_value=[]), patch('integrity8243.note'):
            item = next(t for t in auto82.rank([], [], {}, {}, 0) if t.get('guide') == guide)
        urls = item['urls']
        leads = [u for u in urls if source_first.institution(u) in institutions]
        self.assertCountEqual([source_first.institution(u) for u in leads], institutions)
        self.assertTrue(all(research.allowed(u) for u in leads))
        self.assertEqual(len(urls), len(set(u.rstrip('/') for u in urls)))
        window = research.diverse(urls)[:16]
        self.assertTrue(set(leads) <= set(window))
        if guide == 'careerfair':
            self.assertTrue({'uga.edu', 'berkeley.edu'} <= {source_first.institution(u) for u in window})
        retained = [u for u in urls if u not in leads][-5:]
        body = b'<main><p>Fixture heading</p><p>Fixture sentence</p><p>Fixture detail</p></main>'
        with patch('supply819.providers', return_value=retained), patch('topic814.capture'), \
                patch('research.cache_load', return_value={}), patch('research.cache_save'), \
                patch('pipeline8244.documents'), patch('research.requests.get') as get:
            response = get.return_value.__enter__.return_value
            response.status_code = 200
            response.headers = {'Content-Type':'text/html'}
            response.iter_content.return_value = [body]
            pages = source_first.collect(item, {}, [])
            self.assertLessEqual(get.call_count, 16)
            self.assertTrue(set(leads + retained) <= pages.keys())
            self.assertTrue(all(len(research.units(pages[u])) == 3 for u in leads))
