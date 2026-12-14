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


class BudgetPressure(unittest.TestCase):
    import test_v897
    setUp=test_v897.FollowUp.setUp

    def test_skip_only_optional_depth(self):
        import audit895, targeted884 as t
        pages={url:'\n'.join('Study '+audit895.digest([url,i])+' for the course by scheduling reading and daily practice in advance.'
                             for i in range(10)) for url in self.pages}
        calls=[]
        def generate(prompt,stage):
            ids=[k for doc in audit895.payload(prompt)['documents'].values() for k in doc]
            calls.append(stage)
            return dict(status='READY FOR REVIEW',blockers=[],excerpts=ids[:29])
        with patch.dict(rt.POLICY,server_failures=2):
            rows=t.collect(self.q,pages,generate,[],True)
        self.assertEqual(len(rows),18)
        self.assertEqual(len(t.orgs(rows)),3)
        self.assertEqual(calls,['source_check','excerpts'])
        self.assertTrue(t.priorities())

    def test_space_next_request_after_burst(self):
        from test_v812 import Failure
        sleep=Mock()
        with patch.dict(rt.POLICY,free_primary=True),patch.object(rt,'room'):
            send=Mock(side_effect=[Failure(503),Failure(503),1,2])
            self.assertEqual(rt.dispatch('metadata',send,sleep),1)
            self.assertEqual(rt.dispatch('outline89',send,sleep),2)
            self.assertEqual(sleep.call_count,3)
            self.assertGreater(sleep.call_args.args[0],29)

    def test_only_screen_underrepresented_institutions_when_volume_met(self):
        from targeted884 import diversity_pool
        rows=[dict(url=f'https://a{i%2}.edu/a',excerpt='distinct fact '*7+str(i)) for i in range(20)]
        pool=[('https://a1.edu/b','more'),('https://other.edu/c','new source')]
        self.assertEqual(diversity_pool(pool,rows),pool[1:])
        self.assertEqual(diversity_pool(pool,rows[:12]),pool)
        self.assertEqual(diversity_pool(pool[:1],rows),[])
