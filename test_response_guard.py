import unittest,json
from response_guard import normalize,InvalidResponse
class Tests(unittest.TestCase):
    def test_selection(self):
        for v in ({'question':'How?'},[{'question':'How?'}],[{}, {'question':'How?'}]): self.assertEqual(normalize(json.dumps(v),'selection')['question'],'How?')
    def test_bad(self):
        for v in ('','bad','[]','{}','{"question":3}','null'):
            with self.assertRaises(InvalidResponse): normalize(v,'selection')
    def test_research(self):
        for stage in ('urls','excerpts'):
            for v in (['abc'],{stage:['abc']},[{stage:['abc']}]): self.assertEqual(normalize(json.dumps(v),stage),{stage:['abc']})
    def test_review(self):
        self.assertEqual(normalize('[{"status":"HOLD","blockers":["missing"]}]','review')['status'],'HOLD')
        with self.assertRaises(InvalidResponse): normalize('{"status":"READY FOR REVIEW","blockers":"none"}','review')
    def test_write(self):
        with self.assertRaises(InvalidResponse): normalize('{"status":"READY FOR REVIEW","blockers":[]}','write')
        self.assertEqual(normalize('{"status":"HOLD","blockers":[]}','write')['status'],'HOLD')
    def test_plan(self):
        v={'questions':[{'question':'How?'}]*15,'clusters':['a','b','c']}
        self.assertEqual(normalize(json.dumps([v]),'plan'),v)
        with self.assertRaises(InvalidResponse): normalize('{"questions":[1]}','plan')
    def test_fence(self): self.assertEqual(normalize('```json\n{"question":"How?"}\n```','selection')['question'],'How?')
if __name__=='__main__': unittest.main()
