import unittest
from unittest.mock import patch, Mock
from blogger_diagnostic import diagnose
class DiagnosticTests(unittest.TestCase):
    @patch('blogger_diagnostic.requests.request')
    def test_probe(self,req):
        def response(method,url,**kw):
            r=Mock(ok=True,status_code=200); r.json.return_value={'id':'123','scope':'https://www.googleapis.com/auth/blogger'}; return r
        req.side_effect=response
        out=diagnose('secret','123',lambda *a:None,True)
        self.assertTrue(out['checks']['draft_delete']['ok']); self.assertNotIn('secret',str(out))
        post=[c for c in req.call_args_list if c.args[0]=='POST'][0]; self.assertEqual(post.kwargs['params'],{'isDraft':'true'})
    @patch('blogger_diagnostic.requests.request')
    def test_read_only(self,req):
        req.return_value=Mock(ok=True,status_code=200); req.return_value.json.return_value={'scope':'readonly'}
        out=diagnose('secret','123',lambda *a:None)
        self.assertFalse(out['checks']['token_scope']['blogger_write_scope']); self.assertFalse(any(c.args[0]=='POST' for c in req.call_args_list))
