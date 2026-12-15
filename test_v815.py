import unittest
from unittest.mock import patch
import checkpoint86 as cp

class Recovery(unittest.TestCase):
    def test_no_photo_artifact_only_for_proven_stop(self):
        pause=dict(operation='photo_plan',next_stage='photos',reason='per-run request limit')
        with patch('pathlib.Path.exists',return_value=False):
            self.assertTrue(cp.before_search(cp.BREATH,lambda _:pause))
            self.assertFalse(cp.before_search(cp.TODDLER,lambda _:pause))
            self.assertFalse(cp.before_search(cp.BREATH,lambda _:dict(pause,operation='visual')))
        with patch('pathlib.Path.exists',return_value=True):
            self.assertFalse(cp.before_search(cp.BREATH,lambda _:pause))
