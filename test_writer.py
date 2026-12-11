import unittest,json
from writer import write_article
from response_guard import normalize,InvalidResponse
class WriterTests(unittest.TestCase):
 def test_split(self):
  responses={'metadata':dict(title='Example',description='Example',status='READY FOR REVIEW',blockers=[]),'body':dict(body='<p>Example</p>',status='READY FOR REVIEW',blockers=[],evidence_log=[dict(claim='Example',source_id=0)])}
  ctx=dict(brief='Question?',checked_source_excerpts=[dict(url='https://example.org',excerpt='Exact source')])
  gen=lambda p,s:normalize(json.dumps(responses[s]),s)
  self.assertEqual(write_article(gen,'rules',ctx)['evidence_log'][0]['excerpt'],'Exact source')
  responses['body']['evidence_log'][0]['source_id']=9
  self.assertEqual(write_article(gen,'rules',ctx)['status'],'HOLD')
 def test_invalid(self):
  with self.assertRaises(InvalidResponse): normalize('{"status":"READY FOR REVIEW","blockers":[],"body":"x","evidence_log":[]}','body')
