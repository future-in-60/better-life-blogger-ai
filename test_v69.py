import unittest
from unittest.mock import patch
import source_first as s
class SourceFirst(unittest.TestCase):
 def test_no_ai_before_three(self):
  item={'question':'Example question','urls':[]}
  with patch('source_first.r.catalog',return_value=[item]),patch('source_first.state',return_value={}),patch('source_first.persist'),patch('source_first.collect',return_value={'https://a.edu/x':'text'}),patch('source_first.r.discover',return_value=[]):
   self.assertEqual(s.choose(lambda *a: self.fail('AI called'),[],{})[:2],('',[]))
 def test_verified_pages_before_question(self):
  item={'question':'Example question','urls':[]}; pages={f'https://{x}.edu/x':'text' for x in 'abc'}; rows=[{'url':u,'excerpt':u} for u in pages]
  with patch('source_first.r.discover',return_value=[]),patch('source_first.r.catalog',return_value=[item]),patch('source_first.state',return_value={}),patch('source_first.persist'),patch('source_first.collect',return_value=pages),patch('source_first.extract',return_value=rows) as ex,patch('source_first.r.sufficient',return_value=True):
   q,e,_=s.choose(lambda *a:{'queries':['Example question']},[],{}); self.assertEqual(q,'Example question'); self.assertEqual(ex.call_args.args[1],pages)
 def test_institution(self): self.assertEqual(s.institution('https://x.a.edu/x'),'a.edu')
