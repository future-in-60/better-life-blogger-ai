import unittest
from writer import write_article
class Regression(unittest.TestCase):
 def run_case(self,metas,existing=()):
  calls=[]; it=iter(metas)
  def gen(p,s):
   calls.append(s)
   return next(it) if s=='metadata' else dict(status='READY FOR REVIEW',blockers=[],body='<p>Example</p>',evidence_log=[dict(claim='Example',source_id=0)])
  r=write_article(gen,'rules',dict(brief='Question',existing_posts=existing,checked_source_excerpts=[dict(url='https://example.org',excerpt='source')]))
  return r,calls
 def meta(self,**kw):
  return dict(dict(title='Family photographs',description='Guide',status='READY FOR REVIEW',blockers=[],overlap_url=''),**kw)
 def test_homepage(self):
  r,c=self.run_case([self.meta(overlap_url='https://blog.example/')]); self.assertEqual(r['status'],'READY FOR REVIEW'); self.assertEqual(c,['metadata','body'])
 def test_retry_hold(self):
  r,c=self.run_case([self.meta(status='HOLD',overlap_url='https://blog.example/'),self.meta()]); self.assertEqual(r['status'],'READY FOR REVIEW'); self.assertEqual(c.count('metadata'),2)
 def test_real_overlap(self):
  r,c=self.run_case([self.meta(overlap_url='https://blog.example/2026/12/post.html')],[dict(url='https://blog.example/2026/12/post.html',title='Other')]); self.assertEqual(r['status'],'HOLD'); self.assertNotIn('body',c)
 def test_real_blocker(self):
  r,c=self.run_case([self.meta(status='HOLD',blockers=['Unsupported claim'])]); self.assertEqual(r['blockers'],['Unsupported claim']); self.assertNotIn('body',c)
 def test_persistent_hold(self):
  r,c=self.run_case([self.meta(status='HOLD')]*3); self.assertTrue(r['blockers']); self.assertEqual(c.count('metadata'),3)
