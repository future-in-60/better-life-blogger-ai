import unittest
from unittest.mock import patch
from research import choose_topic, allowed, source_pass
class ResearchTests(unittest.TestCase):
    def test_fallback(self):
        candidates=[{'question':'First?','urls':[]},{'question':'Second?','urls':[]}]
        with patch('research.catalog',return_value=candidates),patch('research.source_pass',side_effect=[[],[{'url':'https://a.edu/x'},{'url':'https://b.edu/y'}]]):
            q,e,a=choose_topic(None,[],{}); self.assertTrue(q); self.assertEqual(len(a),2)
    def test_hold(self):
        with patch('research.source_pass',return_value=[]):
            self.assertEqual(choose_topic(None,[],{})[:2],('',[]))
    def test_hosts(self):
        self.assertTrue(allowed('https://a.edu/x')); self.assertFalse(allowed('https://a.edu@evil.com/x'))
    def test_exact(self):
        sentence='This is a sufficiently long exact source excerpt.'
        with patch('research.fetch',return_value=sentence):
            e=source_pass('Question?',['https://a.edu/x'],lambda p,s:{'excerpts':['1','999','invented']},[])
            self.assertEqual([x['excerpt'] for x in e],[sentence])
    def test_explicit_question_no_switch(self):
        with patch('research.research',return_value=[]):
            self.assertEqual(choose_topic(None,[],{},'Specific?')[:2],('',[]))
