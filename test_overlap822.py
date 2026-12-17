import unittest
import auto82
import topic814


class WaterIntent(unittest.TestCase):
    def test_reworded_birdbath_maintenance(self):
        old = [{'question': 'How can you make a birdbath and keep fresh water in your yard for wildlife?'}]
        new = 'How can beginners attract birds to their yard and maintain a clean birdbath with fresh water?'
        self.assertTrue(auto82.duplicate(new, old))
        self.assertTrue(topic814.related(new, old))
        self.assertFalse(auto82.duplicate('How do you photograph birds near a birdbath?', old))
        pool = {'first': dict(task=old[0], verified=16, state='EXHAUSTED'),
                'later': dict(task=dict(question=new), verified=13)}
        self.assertFalse(topic814.earlier_intent(pool, 'first'))
        self.assertTrue(topic814.earlier_intent(pool, 'later'))
