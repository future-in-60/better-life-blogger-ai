import unittest
from unittest.mock import Mock
import editorial83 as ed
from resilience import retry, ServicePaused
from writer import revise_blocks


class Controls(unittest.TestCase):
    def test_jitter(self):
        error=RuntimeError()
        error.code=503
        waits=[]
        call=Mock(side_effect=error)
        with self.assertRaises(ServicePaused):
            retry(call,lambda event:None,waits.append)
        self.assertEqual(call.call_count,3)
        self.assertTrue(8<=waits[0]<=12 and 16<=waits[1]<=24)

    def test_numbers(self):
        evidence=[dict(url='https://x.gov/a',excerpt='Store at 40°F for 2 hours.')]
        text='<p>Store at 40°F for 2 hours. <a href="https://x.gov/a">Agency</a></p>'
        self.assertFalse(ed.local_checks(text,evidence,True))
        for invalid in [text.replace('40','42'),text.replace('hours','days'),text.replace('x.gov','y.gov')]:
            self.assertIn(0,ed.local_checks(invalid,evidence,True))

    def test_duplicate(self):
        self.assertEqual(ed.deduplicate('<p>Test</p><p>Test</p>'),'<p>Test</p>')

    def test_rejected_indices_only(self):
        draft=dict(body='<p>Keep me</p><p>Needs revision</p>')
        patch=dict(body='<p data-index="0">Unsafe change</p>',status='READY FOR REVIEW',blockers=[],evidence_log=[])
        result=revise_blocks(Mock(return_value=patch),'',dict(brief='x',checked_source_excerpts=[],rejected=[1]),draft,['fix'])
        self.assertEqual(result['body'],draft['body'])
        self.assertEqual(result['status'],'HOLD')

    def test_free_tariff(self):
        from standby83 import free_standard
        self.assertTrue(free_standard('free tier * paid tier --- * input price * free of charge * $1 --- * output price * free of charge'))
        self.assertFalse(free_standard('free tier * paid tier --- * input price * unavailable * $1 --- * output price * free of charge'))

    def test_fake_indices(self):
        from response_guard import normalize,InvalidResponse
        with self.assertRaises(InvalidResponse):
            normalize('{"status":"HOLD","blockers":["x"],"rejected":[true]}','block_review')

    def test_review_cannot_switch_models(self):
        import standby83
        backup=Mock()
        with self.assertRaises(ServicePaused):
            standby83.fallback('block_review',backup)
        backup.assert_not_called()

    def test_trigger_after_third_503(self):
        err=RuntimeError()
        err.code=503
        primary=Mock(side_effect=err)
        backup=Mock(return_value='ok')
        result=retry(primary,lambda _:None,lambda _:None,fallback=backup)
        self.assertEqual(result,'ok')
        self.assertEqual(primary.call_count,3)
        backup.assert_called_once()

    def test_quota_cannot_switch_models(self):
        err=RuntimeError('RequestsPerDay')
        err.code=429
        backup=Mock()
        with self.assertRaises(RuntimeError):
            retry(Mock(side_effect=err),lambda _:None,lambda _:None,fallback=backup)
        backup.assert_not_called()
