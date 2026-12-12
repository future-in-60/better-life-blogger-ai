import unittest, tempfile, os
from unittest.mock import patch
from photos import add_photos, candidates
from test_photos import Photos
class V66(unittest.TestCase):
 def test_category(self):
  with patch('photos.get',side_effect=ValueError),patch('photos.commons',return_value=[]) as c:
   list(candidates('alarm clock',[])); self.assertEqual(c.call_count,3); self.assertIn('haslicense:',c.call_args_list[0].args[0]['gsrsearch']); self.assertEqual(c.call_args_list[2].args[0]['generator'],'categorymembers')
 def test_visual_reject(self):
  old=os.getcwd()
  with tempfile.TemporaryDirectory() as d:
   try:
    os.chdir(d)
    with patch('photos.candidates',return_value=[Photos().page()]),patch('photos.download',return_value=b'x'),patch('photos.store') as store:
     _,n=add_photos('<p>Test</p>','Garden plants','preview',verifier=lambda *_:False); self.assertEqual(n,0); store.assert_not_called()
   finally: os.chdir(old)
 def test_photo_mode(self):
  import main
  with patch.dict(os.environ,{'EDITOR_MODE':'PHOTO_TEST','DELIVERY':'preview'}),patch('main.save'),patch('main.request') as req,patch('photo_test.run_photo_test') as run:
   main.main(); run.assert_called_once(); req.assert_not_called()
