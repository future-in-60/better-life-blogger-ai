import unittest
from quality import similar,audit
from photos import search_queries
class QualityTests(unittest.TestCase):
 def test_duplicate(self): self.assertTrue(similar('How to preserve old photographs','How to preserve old photographs?'))
 def test_short(self): self.assertTrue(audit('<p>Short</p>',[])['blockers'])
 def test_photo(self): self.assertIn('family photographs',search_queries('How to preserve old family photographs'))
