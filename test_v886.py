import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
import repair886 as r
from resilience import ServicePaused


class Blocks(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.ids=[0,4,7,9,13,15,16]
        self.ev=[dict(url=f'https://example{i}.edu/page',excerpt='Clean feeders to prevent contamination.') for i in range(18)]
        self.draft=dict(question='Feeding birds',body=''.join(
            f'<p>Feeder {i} '+('routine '*50)+'</p>' for i in range(17)),evidence_log=[])

    def gen(self,prompt,stage):
        data=json.loads(prompt[prompt.index('{'):])
        if stage=='repair_plan':
            return dict(plans=[dict(block=i,sources=[i]) for i in data['targets']])
        if stage=='repair_support':
            return dict(excerpts=list(data))
        self.assertEqual(stage,'repair_prose')
        self.assertLessEqual(len(data['targets']),2)
        return {k:'Clean the feeder. '+('routine '*48) for k in data['slots']}

    def compose(self,gen):
        return r.compose(gen,self.draft,self.ev,self.ids,[],self.root)

    def test_id_errors(self):
        for ids,reason in [([], 'empty'),([0,0],'duplicate'),([-1],'out_of_range'),
                           ([18],'out_of_range'),([True],'out_of_range'),([1],'no_topic_overlap')]:
            self.assertEqual(r.reason(ids,dict(text='Sleeping schedules'),self.ev),reason)

    def test_resume_and_isolation(self):
        draft=self.compose(self.gen)
        self.assertEqual(self.compose(self.fail),draft)
        rows=r.inventory(self.draft,self.ev)
        result=r.inventory(draft,self.ev)
        self.assertEqual([i for i,row in enumerate(rows) if row!=result[i]],self.ids)

    def test_only_missing_plan(self):
        def first(prompt,stage):
            data=self.gen(prompt,stage)
            data['plans'][1]['sources']=[]
            return data
        with self.assertRaisesRegex(ServicePaused,'empty'):
            self.compose(first)
        gen=Mock(side_effect=self.gen)
        self.compose(gen)
        self.assertIn('"targets": [4]',gen.call_args_list[0].args[0])

    def test_503_after_plan(self):
        def first(prompt,stage):
            if stage=='repair_prose':
                raise ServicePaused('503')
            return self.gen(prompt,stage)
        with self.assertRaisesRegex(ServicePaused,'503'):
            self.compose(first)
        gen=Mock(side_effect=self.gen)
        self.compose(gen)
        self.assertEqual([c.args[1] for c in gen.call_args_list],['repair_prose']*4+['repair_support'])

    def test_tamper(self):
        self.compose(self.gen)
        path=next(self.root.rglob('0-plan.json'))
        path.write_text(json.dumps(dict(value=[2],sha256='wrong')))
        with self.assertRaisesRegex(ServicePaused,'digest'):
            self.compose(self.fail)

    def test_lost_citations(self):
        proposal=self.compose(self.gen)
        original=self.draft.copy()
        with self.assertRaisesRegex(ServicePaused,'Unverified local'):
            r.audit_patch(lambda *_:dict(status='READY FOR REVIEW',claims=[],rejected=[],blockers=[]),
                          self.draft,proposal,self.ev,self.root)
        self.assertEqual(original,self.draft)
        self.assertEqual(json.loads(next(self.root.glob('audit-*.json')).read_text())['after_citations'],0)

    def test_scoped_choices_and_hypothetical(self):
        self.draft['question']='How can a beginner attract and feed backyard birds responsibly?'
        def scoped(prompt,stage):
            if stage=='example89':
                return dict(example='Imagine choosing your favorite garden spot.')
            if stage=='repair_choices':
                schema=r.choice_schema(prompt)
                self.assertNotIn('15',schema['properties'])
                return {k:[k] for k in schema['required']}
            if stage=='repair_prose':
                return {k:'Clean feeders. '+('routine '*48) for k in r.prose_schema(prompt)['required']}
            return self.gen(prompt,stage)
        result=r.compose(scoped,self.draft,self.ev,self.ids,['Block 15 hypothetical'],self.root)
        row=r.inventory(result,self.ev)[15]
        self.assertEqual(row['text'],'Hypothetical example. Imagine choosing your favorite garden spot.')
        self.assertFalse(row['links'])

    def test_scoped_id_response(self):
        from response_guard import normalize,InvalidResponse
        with self.assertRaises(InvalidResponse):
            normalize('{"4":["bad"]}','repair_choices')
        self.assertEqual(normalize('{"7":["1"]}','repair_choices'),{'7':['1']})

    def test_diagnose_replacement(self):
        for text,reason in [('','empty_text'),('<p>','html'),('Wait 45 minutes','unsupported_quantity')]:
            self.assertEqual(r.edit_error(4,[dict(block=4,source=0,text=text)],[0],self.ev),reason)
        self.assertEqual(r.edit_error(4,[],[0],self.ev),'missing_block')

    def test_prose_slots(self):
        from response_guard import normalize,InvalidResponse
        with self.assertRaises(InvalidResponse):
            normalize('{"block": "invalid"}','repair_prose')
        self.assertEqual(normalize('{"b16_s6":"text"}','repair_prose'),{'b16_s6':'text'})
