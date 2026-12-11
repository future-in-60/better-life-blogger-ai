import unittest
from evidence_gate import extract,eligible
from quality import audit
from research import structured_text
from bs4 import BeautifulSoup
class V70(unittest.TestCase):
 def test_document_reject(self):
  pages={'https://a.edu/p':'\n'.join(['This is a long enough source sentence '+str(i) for i in range(4)])}
  self.assertEqual(extract('photo storage',pages,lambda p,s:{'status':'HOLD','blockers':['unrelated study']},[]),[])
 def test_second_pass_reject(self):
  pages={'https://a.edu/p':'\n'.join(['This is a long enough source sentence '+str(i) for i in range(4)])}
  answers=iter([{'status':'READY FOR REVIEW','blockers':[]},{'excerpts':['1','2','3']},{'excerpts':['99']}])
  self.assertEqual(extract('photo storage',pages,lambda *a:next(answers),[]),[])
 def test_navigation(self):
  self.assertFalse(eligible('Skip to the main content of this site'))
  self.assertNotIn('Navigation link',structured_text(BeautifulSoup('<main><aside>Navigation link</aside><p>Actual text</p></main>','html.parser')))
 def test_length(self):
  self.assertTrue(any('800' in b for b in audit('<p>'+('word '*700)+'</p>',[])['blockers']))
