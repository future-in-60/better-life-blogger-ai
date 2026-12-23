"""Check discovery wiring only. No remote page or verdict is simulated as valid."""
import unittest
from unittest.mock import patch

from review822 import replacement_index
from source_first import institution
from supply823 import third
from test_relevance823 import TASKS


class PublicLeads(unittest.TestCase):
    def test_public_document_routes(self):
        index = replacement_index({}, 'Hobbies')
        expected = {
            'birdwatch': [
                'www.rspb.org.uk/birds-and-wildlife/identifying-birds/top-tips-on-how-to-identify-birds',
                'www.allaboutbirds.org/news/bird-id-skills-habitat/',
                'www.allaboutbirds.org/news/building-skills-the-4-keys-to-bird-identification/',
            ],
            'grill': [
                'ifsan.gwu.edu/grilled-protection',
                'extension.psu.edu/food-safety-at-summer-parties',
                'www.fda.gov/food/buy-store-serve-safe-food/handling-food-safely-while-eating-outdoors',
            ],
        }
        for guide, paths in expected.items():
            for path in paths:
                url = 'https://' + path
                with self.subTest(url=url), patch('research.cache_load', return_value={}), \
                        patch('research.fetch', return_value='') as fetch:
                    self.assertIn(url, index)
                    # Isolate each route from competing leads and the two-fetch cap.
                    pages, report = third(TASKS[guide], {}, {}, [], {url: index[url]})
                    fetch.assert_called_once_with(url, [])
                    self.assertFalse(pages)
                    self.assertEqual(report['hosts'], 0)

    def test_same_owner_cannot_fill_gap(self):
        index = replacement_index({}, 'Hobbies')
        for guide, owner in [('birdwatch', 'cornell.edu'), ('grill', 'fda.gov')]:
            leads = {u: label for u, label in index.items() if institution(u) == owner}
            self.assertGreaterEqual(len(leads), 2)
            with patch('research.fetch') as fetch:
                third(TASKS[guide], {}, {}, [], leads, known={owner})
                fetch.assert_not_called()
