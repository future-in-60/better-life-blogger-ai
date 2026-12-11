import unittest
from unittest.mock import patch
from research import web_links, diverse, sufficient, research, fetch
class Research68(unittest.TestCase):
 def test_links(self):
  self.assertEqual(web_links('<a class="result__a" href="/l/?uddg=https%3A%2F%2Fa.edu%2Fx">x</a><a class="result__a" href="https://evil.com/x">bad</a>'),['https://a.edu/x'])
 def test_diversity(self):
  self.assertEqual(diverse(['https://a.edu/x','https://sub.a.edu/y','https://b.gov/x']),['https://a.edu/x','https://b.gov/x','https://sub.a.edu/y'])
 def test_same_institution(self):
  rows=[{'url':f'https://s{i%3}.a.edu/x','excerpt':f'{i} '+('word '*20)+chr(65+i)*100} for i in range(15)]
  self.assertFalse(sufficient(rows))
 def test_cached_failure(self):
  import time
  with patch('research.cache_load',return_value={'https://a.edu/x':{'status':'failed','time':time.time(),'ttl':3600}}),patch('research._fetch') as f:
   self.assertEqual(fetch('https://a.edu/x'), ''); f.assert_not_called()
 def test_search_first(self):
  with patch('research.web_discover',return_value=['https://a.edu/x']),patch('research.source_pass',return_value=[]) as sp,patch('research.discover',return_value=[]):
   research('question',lambda p,s:{'queries':['q'],'urls':['https://b.gov/y']})
   self.assertEqual(sp.call_args_list[0].args[1],['https://a.edu/x'])
   self.assertEqual(sp.call_args_list[1].args[1],['https://b.gov/y'])
