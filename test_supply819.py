import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import research
import supply819 as s

class Supply(unittest.TestCase):
    def test_shares(self):
        with TemporaryDirectory() as d, patch.object(s,'FILE',Path(d)/'test.json'):
            group={'1':('https://a.edu/x','a'),'2':('https://b.edu/y','b')}
            s.record(group,'excerpts',3,{'1'},{'2'})
            rows=s.history()
            self.assertEqual(sum(x['request_share'] for x in rows.values()),3)
            self.assertGreater(s.quality(rows,'a.edu'),s.quality(rows,'b.edu'))
            self.assertEqual(rows['b.edu']['new'],0)

    def test_backoff(self):
        with TemporaryDirectory() as d, patch.object(research,'cache_path',return_value=Path(d)/'cache'),patch.object(research,'_fetch',return_value='') as fetch:
            url='https://a.edu/x'
            for now in (0,301,602):
                with patch('research.time.time',return_value=now):
                    research.fetch(url)
            self.assertEqual(fetch.call_count,2)
