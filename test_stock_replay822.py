import unittest
from hybrid816 import admission
import topic814


class StockReplay(unittest.TestCase):
    def test_pepper_no_yield_is_not_a_cold_start(self):
        counts=dict(verified=5,institutions=3,slots=11,estimated_requests=2,possible=True,
                    prior=dict(completed=2,audited=0,verified=0,per_response=0.0))
        self.assertEqual(admission(counts),'spent')
        self.assertEqual(admission(dict(counts,fresh_orgs=1,fresh_direct=10)), 'trial')
        self.assertEqual(admission(dict(counts,prior=dict(completed=0))), 'research')

    def test_existing_reader_task_is_not_new_supply(self):
        pages=[(f'https://{k}.edu/guide',[k,'guide',['plants'],10]) for k in 'abcdef']
        urls=[u for u,_ in pages[:3]]
        pool={'a':dict(task=dict(question='How can home gardeners grow healthy pepper plants in containers and support stems with cages?',urls=urls))}
        self.assertFalse(topic814.uncovered('plants',dict.fromkeys(range(3),'pepper plants in containers'),pages,pool))
        fresh=topic814.uncovered('plants',dict.fromkeys(range(6),'pepper plants in containers'),pages,pool)
        self.assertEqual(set(fresh),{3,4,5})
        self.assertEqual(len(topic814.uncovered('plants',dict.fromkeys(range(3),'Propagate house plants from leaf cuttings.'),pages,pool)),3)
