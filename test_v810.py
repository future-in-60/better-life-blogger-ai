import unittest
import test_v897
import targeted884 as t


class StableResearch(unittest.TestCase):
    setUp = test_v897.FollowUp.setUp
    snapshot = test_v897.FollowUp.snapshot
    interrupted = test_v897.FollowUp.interrupted

    def test_unrelated_page_does_not_discard_audit(self):
        self.interrupted()
        before = t.restore(self.q,self.pages)
        self.pages['https://new.edu/info']='Additional material for a beginner walking outdoors.'
        after = t.restore(self.q,self.pages)
        self.assertEqual(before[-2:],after[-2:])
        self.assertEqual(len(after[-1]),14)
        self.assertEqual(len(after[3]),3)

    def test_changed_batch_reenters_selection_without_repeating_unrelated_rejections(self):
        self.interrupted()
        *_,seen,pending=t.restore(self.q,self.pages)
        url=next(iter(pending.values()))[0]
        self.pages[url]+='Changed context.'
        *_,now,waiting=t.restore(self.q,self.pages)
        self.assertFalse(waiting)
        self.assertTrue(now)
        self.assertEqual(now,{p for p in seen if p[0]!=url}-set(pending.values()))

    def test_missing_registry_isolated_without_promoting_or_overwriting(self):
        self.interrupted()
        before=self.path.read_bytes()
        other='How can a beginner enjoy walking outdoors?'
        candidates=[dict(question=q,live85=self.pages,usable=3) for q in (self.q,other)]
        from unittest.mock import patch
        with patch.object(t.db,'lookup',side_effect=lambda *args:(lookup(*args)[0],[])):
            result=t.metrics.portfolio(candidates)
        self.assertEqual([r['question'] for r in result],[other])
        self.assertEqual(self.path.read_bytes(),before)

    def test_global_server_stop_not_swallowed(self):
        from unittest.mock import patch
        with patch.object(t,'potential',side_effect=t.ServicePaused('503',code=503)), self.assertRaises(t.ServicePaused):
            t.metrics.portfolio([dict(question='test',live85={})])

lookup=t.db.lookup
