import unittest
from unittest.mock import patch
from research import choose_topic, allowed, research
class ResearchTests(unittest.TestCase):
    def test_fallback(self):
        with patch('research.research',side_effect=[[],[{'url':'https://a.edu/x'},{'url':'https://b.edu/y'}]]):
            q,e,a=choose_topic(lambda p,s: {'question': 'Second?' if 'First?' in p else 'First?'},[],{})
            self.assertEqual(q,'Second?'); self.assertEqual(len(a),2)
    def test_hold(self):
        with patch('research.research',return_value=[]):
            self.assertEqual(choose_topic(lambda p,s:{'question':'Same?'},[],{})[:2],('',[]))
    def test_hosts(self):
        self.assertTrue(allowed('https://a.edu/x')); self.assertFalse(allowed('https://a.edu@evil.com/x'))
    def test_exact(self):
        excerpt='This is a sufficiently long exact source excerpt.'
        def gen(p,s): return {'queries':[],'urls':['https://a.edu/x'],'excerpts':[excerpt,'Invented excerpt that should never be accepted.']}[s] if False else {s:{'queries':[],'urls':['https://a.edu/x'],'excerpts':[excerpt,'Invented excerpt that should never be accepted.']}[s]}
        with patch('research.discover',return_value=[]),patch('research.fetch',return_value=excerpt):
            self.assertEqual(len(research('Question?',gen)),1)
