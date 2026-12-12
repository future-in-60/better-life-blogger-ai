import unittest
from unittest.mock import patch
import engine8 as e
import research as r
class V80(unittest.TestCase):
 def test_catalog(self): self.assertGreaterEqual(len(r.catalog()),100)
 def test_academic(self):
  self.assertFalse(r.academic_match('family photographs preservation','political voting among residents'))
  self.assertTrue(r.academic_match('family photographs preservation','preservation of family photographs'))
 def test_reject(self):
  pages={'https://a.edu/x':'This is a concrete sentence about family photo storage.'}
  self.assertEqual(e.select('family photo storage',pages,lambda *a:{'status':'HOLD','blockers':['unrelated']},[]),[])
 def test_exact(self):
  pages={'https://a.edu/x':'Store family photographs in a dry location away from direct sunlight.'}
  answers=iter([{'status':'READY FOR REVIEW','blockers':[]},{'excerpts':['1','99']},{'excerpts':['1','99']}])
  self.assertEqual(e.select('family photo storage',pages,lambda *a:next(answers),[])[0]['excerpt'],pages['https://a.edu/x'])
 def test_no_ai_without_sources(self):
  with patch('feasibility85.collect',return_value={}),patch('engine8.r.catalog',return_value=[{'question':'Example','urls':[]}]),patch('engine8.old.state',return_value={}),patch('engine8.old.persist'),patch('engine8.old.collect',return_value={}),patch('engine8.r.discover',return_value=[]):
   self.assertEqual(e.choose(lambda *a:self.fail('unexpected AI'),[],{})[:2],('',[]))
