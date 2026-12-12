import unittest
from auto82 import rank,duplicate
from pipeline84 import classify,LIFESTYLE


class Pipeline(unittest.TestCase):
    def test_history(self):
        rows=[dict(question=LIFESTYLE,category='Lifestyle')]
        self.assertTrue(duplicate('Is food safe after a blackout?',rows))
        for _ in range(3):
            choice=rank([],rows,{}, {},1)[0]
            self.assertFalse(duplicate(choice['question'],rows))
            rows.append(choice)
        self.assertEqual(len({r['category'] for r in rows}),4)

    def test_count(self):
        start=dict(history=[LIFESTYLE])
        selected=dict(question='new task',automatic=True)
        calls=dict(metadata=1,body=2,block_review=1)
        self.assertEqual(classify(start,selected,calls,False),'new')
        self.assertEqual(classify(start,selected,calls,True),'recovery')
        self.assertEqual(classify(dict(start,pending='new task'),selected,calls,False),'recovery')
        self.assertEqual(classify(start,selected,{},False),'cached')
        with self.assertRaises(ValueError):
            classify(start,dict(selected,question=LIFESTYLE),calls,False)

    def test_fresh_priority(self):
        from unittest.mock import patch
        with patch.dict('os.environ',NEW_CATEGORY='Relationships'),patch('pipeline84.held',return_value=set()):
            self.assertEqual(rank([],[],{}, {},1)[0]['category'],'Relationships')
        with self.assertRaises(ValueError):
            classify(dict(archived=['old'],history=[]),dict(question='old',automatic=True),{},False)

    def test_audited_batch(self):
        from batch841 import collect
        from unittest.mock import Mock,patch
        pages={f'https://campus{x}.edu/study':'\n'.join(f'Prepare your own examples before reading these study materials {x} {i} '+chr(65+x*5+i)*25 for i in range(5)) for x in range(3)}
        keys=list(map(str,range(1,16)))
        gen=Mock(side_effect=[dict(status='READY FOR REVIEW',blockers=[],excerpts=keys+['999']),dict(excerpts=['1','2','999'])])
        with patch('sources81.store'):
            result=collect('study',pages,gen,[])
        self.assertEqual(gen.call_count,2)
        self.assertEqual(len(result),2)
        self.assertTrue(all(e['excerpt'] in pages[e['url']] for e in result))
