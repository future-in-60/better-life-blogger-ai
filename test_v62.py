import unittest
from resilience import retry
class Error(Exception):
    code=503
class Tests(unittest.TestCase):
    def test_retry(self):
        events=[]; waits=[]; calls=[]
        def call():
            calls.append(1)
            if len(calls)<5: raise Error()
            return 'ok'
        self.assertEqual(retry(call,events.append,waits.append),'ok'); self.assertEqual(waits,[10,30,60,120])
    def test_exhausted(self):
        events=[]
        def call(): raise Error()
        with self.assertRaises(Error): retry(call,events.append,lambda _:None)
        self.assertEqual(len(events),5); self.assertFalse(events[-1]['retry'])
