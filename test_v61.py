import unittest
from unittest.mock import patch
import main
class PauseTests(unittest.TestCase):
    @patch('main.save')
    @patch('main.request')
    def test_draft_paused(self,req,save):
        with patch.dict('os.environ',{'EDITOR_MODE':'AUTO','DELIVERY':'draft','ALLOW_BLOGGER_WRITE':'false'}): main.main()
        req.assert_not_called(); self.assertEqual(save.call_args.args[1]['status'],'HOLD')
    @patch('main.save')
    @patch('main.request')
    def test_diagnostic_paused(self,req,save):
        with patch.dict('os.environ',{'EDITOR_MODE':'DIAGNOSE','DELIVERY':'preview','ALLOW_BLOGGER_WRITE':'false'}): main.main()
        req.assert_not_called()
