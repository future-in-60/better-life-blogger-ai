import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import budget82 as b
import resume82
import photo_test
import photos
from resilience import retry


class Budget(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        cwd=os.getcwd()
        os.chdir(folder.name)
        self.addCleanup(os.chdir,cwd)
        env=patch.dict(os.environ,GEMINI_DAILY_CAP='10',GEMINI_RPM_CAP='8')
        env.start()
        self.addCleanup(env.stop)

    def test_daily_stop_persists(self):
        exc=RuntimeError('RequestsPerDayPerProjectPerModel')
        exc.code=429
        with self.assertRaises(b.QuotaStop):
            b.invoke('visual',Mock(side_effect=exc))
        with self.assertRaises(b.QuotaStop):
            b.invoke('body',self.fail)
        self.assertEqual(b.read()['stages'],{'visual':1})
        with patch('budget82.today',return_value='next-day'):
            self.assertEqual(b.check()['stages'],{})

    def test_daily_cap_shared(self):
        os.environ['GEMINI_DAILY_CAP']='2'
        b.invoke('body',lambda:1)
        b.invoke('visual',lambda:1)
        with self.assertRaises(b.QuotaStop):
            b.invoke('review',self.fail)

    def test_minute_only(self):
        exc=RuntimeError('RequestsPerMinutePerProjectPerModel')
        exc.code=429
        waits=[]
        method=Mock(side_effect=[exc,'ok'])
        self.assertEqual(retry(lambda:b.invoke('body',method),lambda e:None, waits.append),'ok')
        self.assertEqual(waits,[61])
        self.assertEqual(b.read()['stages']['body'],2)
        self.assertIsNone(b.read()['blocked'])

    def test_stop_during_photo_planning(self):
        with self.assertRaises(b.QuotaStop):
            photos.add_photos('<p>X</p>','X','preview',planner=Mock(side_effect=b.QuotaStop()))

    def test_resume(self):
        e=[dict(url='https://a.edu/1',excerpt='before')]
        resume82.record('question','photos',e,dict(title='done'),{},'policy')
        self.assertEqual(resume82.matching('question',e,'policy')['stage'],'photos')
        self.assertFalse(resume82.matching('question',e,'changed'))
        e[0]['excerpt']='after'
        self.assertFalse(resume82.matching('question',e,'policy'))

    @patch('photo_test.request_batch',return_value={0})
    def test_visual_reuse(self, api):
        items=[(b'a','sun'),(b'b','sun')]
        self.assertEqual(photo_test.review_batch(items,'title'),{0})
        self.assertEqual(photo_test.review_batch(items[::-1],'title'),{1})
        self.assertEqual(api.call_count,1)
        photo_test.review_batch(items,'other')
        photo_test.review_batch([(b'c','sun')],'title')
        self.assertEqual(api.call_count,3)

    def test_exclude_pending_overlap(self):
        import auto82
        task=auto82.rank([],[],{},{},0)[0]
        resume82.record(task['question'],'writing')
        auto82.exclude(task['question'])
        self.assertFalse(resume82.load())
        self.assertNotIn(task,auto82.rank([],[],{},{},0))
