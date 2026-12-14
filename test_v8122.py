import unittest
from unittest.mock import patch,Mock
import project8122 as p
import runtime812 as rt
from resilience import ServicePaused
import hashlib

class Identity(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(p.os.environ,GEMINI_API_KEY='sample',GEMINI_VERIFIED_PROJECT_KEY=''))
        self.get=self.enterContext(patch.object(p.requests,'get'))

    def test_parent_and_project(self):
        def response(data):
            return Mock(status_code=200,json=lambda:data)
        self.get.side_effect=[response(dict(parent='projects/123')),response(dict(name='projects/123',projectId='unit'))]
        with patch.object(p,'EXPECTED',hashlib.sha256(b'unit').hexdigest()):
            self.assertEqual(p.verify('token'),'google_lookup')
        self.assertTrue(all(not c.kwargs['allow_redirects'] for c in self.get.call_args_list))

    def test_forbidden(self):
        self.get.return_value=Mock(status_code=403)
        with self.assertRaisesRegex(ServicePaused,'lookup HTTP 403'):
            p.verify('token')
        with self.assertRaises(ServicePaused):
            rt.prepare()

    def test_no_leak(self):
        self.get.side_effect=p.requests.ConnectionError('sample token')
        with self.assertRaises(ServicePaused) as caught:
            p.verify('token')
        self.assertNotIn('sample',str(caught.exception))

    def test_reference(self):
        with patch.dict(p.os.environ,GEMINI_VERIFIED_PROJECT_KEY='other'):
            with self.assertRaises(ServicePaused):
                p.verify('token')
        with patch.dict(p.os.environ,GEMINI_VERIFIED_PROJECT_KEY='sample'):
            self.assertEqual(p.verify('token'),'project_reference')
        self.get.assert_not_called()
