import unittest
from bs4 import BeautifulSoup
from research import structured_text, units, dedupe, sufficient
class Research64(unittest.TestCase):
 def test_lists_tables(self):
  text=structured_text(BeautifulSoup('<main><p>Useful introduction.</p><ul><li>Drinking water</li><li>Flashlight</li></ul><table><tr><td>Water</td><td>One gallon</td></tr></table></main>','html.parser'))
  self.assertIn('Drinking water',units(text)); self.assertIn('Water | One gallon',units(text))
 def test_duplicate(self):
  self.assertEqual(len(dedupe([{'excerpt':'Keep supplies in a dry place.'},{'excerpt':'Keep supplies in a dry place!'}])),1)
 def test_gate(self):
  self.assertFalse(sufficient([{'url':'https://a.gov/x','excerpt':'one fact'}]*20))
