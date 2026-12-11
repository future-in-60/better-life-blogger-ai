import unittest
from photos import canonical_license, inspect_metadata
from test_photos import Photos
class V67(unittest.TestCase):
 def test_cc0_deed(self):
  self.assertEqual(canonical_license('http://creativecommons.org/publicdomain/zero/1.0/deed.en'),'https://creativecommons.org/publicdomain/zero/1.0/')
 def test_localized_by(self):
  self.assertEqual(canonical_license('https://creativecommons.org/licenses/by/4.0/deed.ko'),'https://creativecommons.org/licenses/by/4.0/')
 def test_reject_unsafe(self):
  for url in ['https://creativecommons.org/licenses/by-nc/4.0/','https://creativecommons.org/licenses/by-sa/4.0/','https://creativecommons.org.evil.test/licenses/by/4.0/','https://creativecommons.org/publicdomain/mark/1.0/','https://creativecommons.org/licenses/by/4.0/other']:
   self.assertIsNone(canonical_license(url))
 def test_original_fallback(self):
  p=Photos().page(); p['imageinfo'][0]['thumburl']='https://other.test/image.jpg'; self.assertEqual(inspect_metadata(p)[0]['url'],'https://upload.wikimedia.org/garden.jpg')
 def test_restrictions_still_rejected(self):
  p=Photos().page('http://creativecommons.org/publicdomain/zero/1.0/deed.en'); p['imageinfo'][0]['extmetadata']['Restrictions']={'value':'personality rights'}; self.assertEqual(inspect_metadata(p)[1],'rights_restriction')
