import json
import tempfile
import unittest
from pathlib import Path
from resilience import ServicePaused
from sections811 import compose
from writing811 import slots
from response_guard import normalize


class SectionRecovery(unittest.TestCase):
    def test_resume(self):
        plan=[dict(heading='What next?',sources=list(range(i,i+4))) for i in range(0,16,4)]
        ev=[dict(url='https://example.edu/a',excerpt=chr(65+i)*20) for i in range(16)]
        fields=slots(plan,ev)
        calls=[]
        def generate(prompt,stage):
            group=json.loads(prompt[prompt.index('{'):])['slots']
            calls.append(next(iter(group)))
            if len(calls)==3:
                raise ServicePaused('503',code=503)
            return normalize(json.dumps({k:'Imagine.' if k=='example' else v['excerpt']
                                         for k,v in group.items()}),'section811')
        with tempfile.TemporaryDirectory() as folder:
            args=(generate,Path(folder),fields,plan,'q','title','rules')
            with self.assertRaisesRegex(ServicePaused,'503'):
                compose(*args)
            self.assertEqual(compose(*args).keys(),fields.keys())
            self.assertEqual(calls,['p0','p8','p12','p12'])
            path=next(Path(folder).glob('section-0-*'))
            record=json.loads(path.read_text())
            record['part']['p0']='Changed'
            path.write_text(json.dumps(record))
            with self.assertRaisesRegex(ServicePaused,'digest'):
                compose(*args)


class InstitutionalCoverage(unittest.TestCase):
    def test_new_institution_survives_overflow(self):
        import targeted884 as t
        rows=[dict(url=f'https://site{i%2}.edu',excerpt=str(i)) for i in range(24)]
        last=dict(url='https://other.edu',excerpt='new')
        result=t.balanced_limit(rows+[last])
        self.assertEqual(len(result),24)
        self.assertIn(last,result)
        self.assertEqual(len(t.orgs(result)),3)
        self.assertEqual(len(rows),24)


class PointPlan(unittest.TestCase):
    def test_omission_must_agree_with_decision(self):
        import grounded89 as g
        prompt=g.OUTLINE+json.dumps(dict(question='test',plan_points=True,sources=[dict(id=i) for i in range(6)]))
        data={s:s+'?' for s in g.SECTIONS}
        data.update({'source_'+str(i):g.SECTIONS[i%4] for i in range(6)})
        data.update({'point_'+str(i):'an independent point' for i in range(6)})
        data.update(opening_source='source_0',source_5='omit')
        out=g.outline_result(prompt,json.dumps(data))
        self.assertNotIn(5,[i for s in out['sections'] for i in s['sources']])
        data.update(point_5='exclude: duplicate',source_5='second')
        out=g.outline_result(prompt,json.dumps(data))
        self.assertNotIn(5,[i for s in out['sections'] for i in s['sources']])
        out=g.outline_result(prompt,json.dumps(data))
        self.assertEqual(out['sections'][0]['points']['0'],'an independent point')


class RetryStructure(unittest.TestCase):
    def test_invalid_first_response_preserves_section_schema(self):
        from types import SimpleNamespace
        from unittest.mock import patch, Mock
        import main
        schemas=[]
        def invoke(client,stage,**kw):
            schemas.append(kw['config'].response_json_schema)
            return SimpleNamespace(text='{}' if len(schemas)==1 else
                json.dumps(dict(p3='One choice.',detail_p3='Another detail.',use_p3='')),candidates=[])
        with patch.object(main,'invoke_model',invoke),patch.object(main.budget82,'client',Mock()),patch.object(main,'save'):
            result=main.generate_uncached('Section draft 8111. '+json.dumps(dict(slots=dict(p3={}))), 'prose89')
        self.assertEqual(result,dict(p3='One choice. Another detail.'))
        self.assertEqual(schemas[0],schemas[1])


class OriginalOrder(unittest.TestCase):
    def test_restore_ids_only_for_exact_live_set(self):
        from interrupted810 import ordered_evidence
        from audit895 import digest
        rows=[dict(url='https://example.edu',excerpt=s) for s in ('B','A')]
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'research.json'
            path.write_text(json.dumps(dict(question='q',verified=rows,verified_sha256=digest(rows))))
            self.assertEqual(ordered_evidence(path,'q',rows[::-1]),rows)
            self.assertIsNone(ordered_evidence(path,'q',rows[:1]))
            self.assertIsNone(ordered_evidence(path,'other',rows))
            self.assertIsNone(ordered_evidence(path,'q',[rows[0],dict(rows[1],url='https://other.edu')]))
