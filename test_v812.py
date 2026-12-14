import unittest,json
from types import SimpleNamespace
from unittest.mock import Mock,patch
import runtime812 as rt
import budget82 as b
from resilience import ServicePaused


class Failure(Exception):
    def __init__(self,code,seconds=0):
        self.code=code
        self.response=SimpleNamespace(headers={'Retry-After':str(seconds)})
        super().__init__('private input')


class Dispatch(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(rt.POLICY,free_primary=True))
        self.room=self.enterContext(patch.object(rt,'room'))
        self.pause=self.enterContext(patch.object(b,'pause_model'))
        self.wait=Mock()
        self.addCleanup(rt.SWITCHED.set,False)
        self.addCleanup(rt.ATTEMPT.set,0)

    def send(self,*effects):
        self.call=Mock(side_effect=effects)
        return rt.dispatch('metadata',self.call,self.wait)

    def test_delay(self):
        self.assertEqual(self.send(Failure(503,55),'ok'),'ok')
        self.assertGreaterEqual(self.wait.call_args.args[0],55)
        self.assertEqual(self.call.call_count,2)

    def test_switch(self):
        with patch.object(rt,'secondary_ok',return_value=True):
            self.assertEqual(self.send(*[Failure(503)]*4,'ok'),'ok')
        self.assertEqual(self.call.call_args.args,(b.BACKUP,))
        self.assertEqual([int(x.args[0]//10) for x in self.wait.call_args_list],[3,6,12])

    def test_both_down(self):
        with patch.object(rt,'secondary_ok',return_value=True),self.assertRaises(ServicePaused):
            self.send(*[Failure(503)]*5)
        self.assertEqual(self.call.call_count,5)
        self.assertEqual(self.pause.call_count,2)

    def test_blocked(self):
        for code in (400,401,403,429):
            with self.assertRaises(ServicePaused) as err:
                self.send(Failure(code))
            self.assertNotIn('private',str(err.exception))
            self.wait.assert_not_called()

    def test_no_trial(self):
        self.assertFalse(rt.secondary_ok('metadata'))
        with self.assertRaises(ServicePaused):
            self.send(*[Failure(503)]*4)
        self.assertEqual(self.call.call_count,4)

    def test_no_free(self):
        rt.POLICY['free_primary']=False
        with self.assertRaises(ServicePaused):
            self.send(Failure(503))
        self.wait.assert_not_called()

    def test_cap(self):
        self.room.side_effect=b.QuotaStop('budget')
        with self.assertRaises(b.QuotaStop):
            self.send(Failure(503))
        self.wait.assert_not_called()

    def test_json(self):
        self.assertEqual(rt.unframe('```json\n{"a":1}\n```'),'{"a":1}')
        self.assertEqual(rt.unframe('bad {}'),'bad {}')
