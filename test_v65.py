import unittest, tempfile, os, json
from unittest.mock import patch
from photos import add_photos, inspect_metadata, search_queries
from test_photos import Photos
class V65(unittest.TestCase):
 def test_reason(self):
  self.assertEqual(inspect_metadata(Photos().page('https://creativecommons.org/licenses/by-nc/4.0/'))[1],'license_not_allowed_or_missing')
 def test_queries(self):
  self.assertIn('first aid kit',search_queries('How households build an emergency supply kit'))
 def test_dedup(self):
  old=os.getcwd()
  with tempfile.TemporaryDirectory() as tmp:
   try:
    os.chdir(tmp)
    with patch('photos.candidates',return_value=[]) as c:
     add_photos('<h2>Garden plants</h2><h2>Garden plants</h2>','Garden plants','preview',lambda *_:[{'query':'garden plants','section':0}]*4)
     queries=[x.args[0] for x in c.call_args_list]; self.assertEqual(len(queries),len(set(queries)))
   finally: os.chdir(old)
