import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sources81 as db
import source_first
import quality
import photos
import test_photos
import research


class Reliability(unittest.TestCase):
    def test_inventory(self):
        self.assertGreater(len(db.REACHABLE), 40)
        self.assertTrue(all(research.allowed(u) for u in db.REACHABLE))

    def test_rotation(self):
        items = [dict(category=c, urls=[], question=c) for c in 'AAABBC']
        rows = db.balanced(items, [dict(category='A')], {})
        self.assertEqual([r['category'] for r in rows[:3]], ['B','C','A'])

    def test_changed_page_or_question(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(db, 'REGISTRY', Path(folder)/'cache.json'):
            key, _ = db.lookup('q', 'u', 'page', 'model')
            db.store(key, 'q', 'u', ['page'])
            self.assertEqual(db.lookup('q','u','page','model')[1], ['page'])
            self.assertFalse(db.lookup('other','u','page','model')[1])
            self.assertFalse(db.lookup('q','u','page2','model')[1])

    def test_repeated_urls(self):
        item = dict(urls=['https://a.edu/x'], _pages={})
        with patch('research.fetch', return_value='') as fetch:
            for _ in range(2):
                source_first.collect(item, {}, [])
            fetch.assert_called_once()

    def test_license_conflict(self):
        page = test_photos.Photos().page()
        page['imageinfo'][0]['extmetadata']['LicenseShortName'] = {'value':'CC BY-NC 4.0'}
        self.assertIsNone(photos.metadata(page))

    def test_upper_limit(self):
        self.assertIn('Article above 1200 words', quality.audit('word '*1201, [])['blockers'])

    def test_hold_not_replayed(self):
        from resilience import cached
        with tempfile.TemporaryDirectory() as folder, patch('resilience.Path', return_value=Path(folder)):
            self.assertEqual(cached('review','p','m',lambda: {'status':'HOLD'})['status'], 'HOLD')
            ready = {'status':'READY FOR REVIEW'}
            self.assertEqual(cached('review','p','m',lambda: ready), ready)
            self.assertEqual(cached('review','p','m',lambda: self.fail('cache miss')), ready)
