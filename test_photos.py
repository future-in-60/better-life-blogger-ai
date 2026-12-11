import unittest
import tempfile, os
from unittest.mock import patch
from photos import metadata,relevant,add_photos
class Photos(unittest.TestCase):
 def page(self,license='https://creativecommons.org/licenses/by/4.0/'):
  return {'title':'File:Garden plants.jpg','imageinfo':[{'mime':'image/jpeg','width':1200,'descriptionurl':'https://commons.wikimedia.org/wiki/File:Garden.jpg','url':'https://upload.wikimedia.org/garden.jpg','extmetadata':{'LicenseUrl':{'value':license},'Artist':{'value':'<b>Author</b>'}}}]}
 def test_license(self):
  self.assertIsNotNone(metadata(self.page())); self.assertIsNone(metadata(self.page('https://creativecommons.org/licenses/by-nc/4.0/')))
 def test_relevance(self):
  m=metadata(self.page()); self.assertTrue(relevant('Garden plants',m)); self.assertFalse(relevant('Cooking pasta',m))
 def test_duplicate(self):
  old=os.getcwd()
  with tempfile.TemporaryDirectory() as tmp:
   try:
    os.chdir(tmp); self.check_duplicate()
   finally: os.chdir(old)
 def check_duplicate(self):
  with patch('photos.candidates',return_value=[self.page()]),patch('photos.download',return_value=b'x'),patch('photos.store',return_value='test.webp'):
   body,n=add_photos('<h2>Garden plants</h2><p>Text</p>','Garden plants','preview'); self.assertEqual(n,1); self.assertIn('Author',body); self.assertIn('creativecommons.org',body)
