import unittest, tempfile, os, json
from unittest.mock import patch
from photos import add_photos, search_queries
class PhotoFallback(unittest.TestCase):
 def test_queries(self):
  self.assertGreater(len(search_queries('How to preserve old family photographs','Storage boxes')),1)
 def test_empty(self):
  old=os.getcwd()
  with tempfile.TemporaryDirectory() as tmp:
   try:
    os.chdir(tmp)
    with patch('photos.candidates',return_value=[]):
     body,n=add_photos('<p>Text</p>','Family photographs','draft')
    self.assertEqual(n,0); self.assertIn('Text',body)
    with open('output/photo-diagnostics.json') as f: self.assertEqual(json.load(f)['photos'],[])
   finally: os.chdir(old)
