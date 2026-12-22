"""Synthetic only. The original rejected passages were unavailable."""
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import test_admission8234 as fixture
from test_relevance823 import TASKS,page
import feasibility85
import sources81
import intelligence8242 as intel

BIRD=[
    'Compare the silhouette of the sparrow with the shape shown in your field guide.',
    'For example, distinguish a finch by the thickness of its bill and its wing bars.',
    'When a bird is backlit, its colours may be hard to see. Compare its outline with the field guide.',
]
GRILL=[
    'Never put cooked meat back on the plate that held raw poultry before cooking.',
    'Use separate utensils for uncooked chicken and ready-to-eat food to prevent cross-contamination.',
]

class Supply(unittest.TestCase):
    setUp=fixture.Admission.setUp
    simulate=fixture.Admission.simulate

    def indirect(self,guide,lines):
        self.simulate(guide,replacement=lines)
        self.assertIn('evidence818.enqueue:stored',Path('output/integrity8243.json').read_text())

    def test_indirect_bird(self): self.indirect('birdwatch',BIRD)
    def test_indirect_grill(self): self.indirect('grill',GRILL)

    def test_one_lead(self): self.indirect('grill',GRILL[:1])

    def test_check_run(self):
        import integrity8243
        import io
        from contextlib import redirect_stdout
        self.simulate('birdwatch','missing')
        rows=json.loads(Path('output/integrity8243.json').read_text())
        stream=io.StringIO()
        with redirect_stdout(stream):
            integrity8243.notices(rows)
        text=stream.getvalue()
        self.assertIn('::notice::',text)
        self.assertIn('independent_supply',text)
        self.assertNotIn('question',text)
        self.assertNotIn('https://',text)

    def test_empty_admission(self):
        self.simulate('birdwatch','missing')
        row,=json.loads(Path('output/integrity8243.json').read_text())
        self.assertEqual(row['restored'],17)
        self.assertIn('independent_supply',row['decision'])
        self.assertFalse(row['calls'])

    def test_expiry(self):
        self.simulate(case='expired')
        row,=json.loads(Path('output/integrity8243.json').read_text())
        self.assertEqual(row['causes'],{'evidence_expired':16})

    def test_changed(self):
        self.simulate('grill','changed')
        row,=json.loads(Path('output/integrity8243.json').read_text())
        self.assertEqual(row['causes'],{'source_changed':10})

    def test_photos(self):
        self.simulate(case='photos')
        self.assertIn('photo_candidates',Path('output/integrity8243.json').read_text())

    def test_hold_and_reuse(self):
        urls=['https://'+c+'.edu/guide' for c in 'abc']
        pages=[(u,[]) for u in urls]
        examples=dict(enumerate(BIRD))
        task=dict(TASKS['birdwatch'],urls=urls[:1])
        pool={'old':dict(task=task,state='HOLD',subject='bird identification')}
        groups={'identifying birds':examples,'building nesting boxes':examples}
        self.assertEqual(list(intel.link(groups,pages,pool,[])),['building nesting boxes'])
        self.assertEqual(task['urls'],urls[:1])
        pool['old']['state']='DISCOVERED'
        intel.link(groups,pages,pool,[])
        self.assertEqual(task['urls'],urls)

    def test_negative(self):
        for text in ['Birds have a fascinating variety of shapes and colours.',
                     'Compare the shape of your boots before setting out on a walk.',
                     'A sparrow is a popular subject for photographs in the garden.']:
            self.assertFalse(intel.answer(TASKS['birdwatch'],text))

    def test_retained_short_document(self):
        task=TASKS['birdwatch']
        url='https://one.edu/guide'
        t='Watch the direction of flight and note how high the animal flies above the ground.'
        model=os.getenv('GEMINI_MODEL','default')
        k,_=sources81.lookup(task['question'],url,t,model)
        sources81.store(k,task['question'],url,[t],page=t,model=model)
        import source_first
        self.assertIn(url,source_first.collect(dict(task,urls=[url],_pages={url:t}),{},[]))
        self.assertIn(url,feasibility85.screen(task,{url:t})[0])
        self.assertNotIn(url,feasibility85.screen(task,{url:t+' Changed.'})[0])

    def test_seal(self):
        u='https://one.edu/doc'
        q=TASKS['birdwatch']['question']
        text=page(BIRD)
        model=os.getenv('GEMINI_MODEL','default')
        k,_=sources81.lookup(q,u,text,model)
        sources81.store(k,q,u,BIRD,page=text,model=model)
        import budget82
        db=json.loads(sources81.REGISTRY.read_text())
        db[k]['seal']='damaged'
        budget82.atomic(sources81.REGISTRY,db)
        self.assertEqual(sources81.lookup(q,u,text,model)[1],[])

    def test_reference(self):
        item=dict(question='How should I organise kitchen shelves?')
        t='Kitchen shelves vary in depth. Measure their depth before choosing storage boxes.'
        self.assertTrue(intel.answer(item,t))
        self.assertFalse(intel.answer(item,t.split('. ')[1]))

    def test_distinct_intent(self):
        urls=['https://'+c+'.edu/guide' for c in 'abc']
        task=dict(TASKS['birdwatch'],urls=urls)
        pool={'old':dict(task=task,state='HOLD',subject='identifying birds')}
        group={'photograph birds':{i:'Use a telephoto lens to photograph birds from a safe distance.' for i in range(3)}}
        self.assertEqual(intel.link(group,[(u,[]) for u in urls],pool,[]),group)

    def test_unchanged_context(self):
        q=TASKS['birdwatch']['question']
        u='https://one.edu/guide'
        model=os.getenv('GEMINI_MODEL','default')
        t='Watch the direction of flight and note how high the animal flies above the ground.'
        doc=page([t])
        k,_=sources81.lookup(q,u,doc,model)
        sources81.store(k,q,u,[t],page=doc,model=model)
        import targeted884
        for p,n in [(doc+'\nNew footer.',1),('Unless conditions are dangerous.\n'+doc,0)]:
            pages,_=feasibility85.screen(TASKS['birdwatch'],{u:p})
            self.assertEqual(len(targeted884.restore(q,pages)[3]),n)

    def test_duplicate_before_proposal(self):
        from unittest.mock import Mock
        import topic814
        pages=[('https://'+c+'.edu/bird',(c+'.edu','birds',['birds'],6)) for c in 'abc']
        task=dict(TASKS['birdwatch'],urls=[pages[0][0]])
        pool={'old':dict(task=task,state='HOLD',subject='bird identification')}
        model=Mock(return_value=dict(ideas=[dict(question=task['question'],category='Hobbies',ids=[0,1,2])]))
        groups={'identifying birds':dict(enumerate(BIRD))}
        with patch('topic814.briefs',return_value=pages), patch('supply823.bundles',return_value=(groups,{})), \
             patch('auto82.excluded',return_value=[]),patch('budget82.bind'):
            self.assertEqual(topic814.proposals(model,{u:page(BIRD) for u,_ in pages},pool,[],set()),[])
        model.assert_not_called()
        self.assertEqual(pool['old']['state'],'HOLD')
