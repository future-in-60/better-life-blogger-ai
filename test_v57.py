import unittest,json
from response_guard import normalize,InvalidResponse
from writer import write_article
from schemas import schema_for
class Regression(unittest.TestCase):
 def test_metadata_shape(self):
  v=dict(title='Photo preservation',description='A useful guide '*30,category='Hobbies',status='ready_for_review',blockers='None',overlap_url='N/A')
  r=normalize(json.dumps(v),'metadata'); self.assertLessEqual(len(r['description']),160); self.assertEqual(r['blockers'],[]); self.assertEqual(r['overlap_url'],'')
 def test_real_blocker(self):
  r=normalize('{"status":"READY FOR REVIEW","blockers":"unsupported claim"}','review'); self.assertEqual(r['blockers'],['unsupported claim'])
 def test_missing_status(self):
  with self.assertRaisesRegex(InvalidResponse,'status'): normalize('{"blockers":[]}','review')
 def test_body_id(self):
  r=normalize('{"status":"READY FOR REVIEW","blockers":"none","body":"<p>x</p>","evidence_log":[{"claim":"x","source_id":"0"}]}','body'); self.assertEqual(r['evidence_log'][0]['source_id'],0)
 def test_schema(self):
  for stage in ('metadata','body','review','urls','selection'): self.assertEqual(schema_for(stage)['type'],'object')
 def test_hold(self):
  ctx={'brief':'Question','checked_source_excerpts':[]}
  r=write_article(lambda p,s:dict(status='READY FOR REVIEW',blockers=['unsupported']), '',ctx); self.assertEqual(r['status'],'HOLD')
