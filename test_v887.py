import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
import budget82 as b
import repair886 as engine
import repair887 as r
from resilience import ServicePaused


class SmallRepairs(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.ids=[0,4,7,9,13,16]
        self.ev=[dict(url=f'https://a{i}.edu/article',excerpt='Choose a clean feeder for your garden.') for i in range(18)]
        self.draft=dict(question='Backyard birds',body=''.join(
            f'<p>Feeder {i} '+('garden '*49)+'</p>' for i in range(18)),evidence_log=[])
        self.state=dict(runs={},stages={'body':47},manuscripts={b.identity('Backyard birds'):dict(total=19,recovery=6)})

    def test_actual_remaining_budget(self):
        cost=r.estimate(6)
        self.assertEqual(sum(cost.values()),7)
        with self.assertRaisesRegex(ServicePaused,'Recovery budget'):
            r.preflight('Backyard birds',cost,self.state)
        self.assertEqual(r.preflight('Backyard birds',r.estimate(4),self.state)['available'],6)
        self.assertEqual(self.state['manuscripts'][b.identity('Backyard birds')]['recovery'],6)

    def test_preflight_before_dispatch(self):
        gen=Mock()
        with patch.dict('os.environ',CHECKPOINT_RUN='49105134679'),patch('budget82.read',return_value=self.state),patch('budget82.atomic'):
            with self.assertRaisesRegex(ServicePaused,'Recovery budget'):
                engine.compose(gen,self.draft,self.ev,self.ids,[],self.root)
        gen.assert_not_called()

    def test_bad_shape_and_coordinates(self):
        rows=engine.inventory(self.draft,self.ev)
        for response,reason in [(None,'Malformed'),({'b7_s1':'text'},'Wrong block'),({'b0_s2':'text'},'Evidence ID mismatch')]:
            with self.assertRaisesRegex(ServicePaused,reason):
                r.generate_batch(lambda *_:response,rows,{0:[1]},self.ev,[0],'question')

    def test_prose_validation(self):
        for text,reason in [(None,'Missing structured'),('','Empty'),('Try it','Short'),('Replace food after 72 hours','Unsupported quantity')]:
            with self.assertRaisesRegex(ServicePaused,reason):
                r.validate_parts([dict(source=1,text=text)],self.ev)

    def test_partial_resume(self):
        calls=[]
        def generate(prompt,stage):
            data=json.loads(prompt[prompt.index('{'):])
            if stage=='repair_plan':
                return dict(plans=[dict(block=i,sources=[i]) for i in data['targets']])
            if stage=='repair_support':
                return dict(excerpts=list(data))
            calls.append(data['targets'])
            if len(calls)==2:
                raise ServicePaused('503')
            return {k:'Choose a clean feeder. '+('garden '*45) for k in data['slots']}
        with self.assertRaisesRegex(ServicePaused,'503'):
            engine.compose(generate,self.draft,self.ev,self.ids,[],self.root)
        engine.compose(generate,self.draft,self.ev,self.ids,[],self.root)
        self.assertEqual(calls,[[0,4],[7,9],[7,9],[13,16]])

    def test_no_unverified_prose(self):
        with self.assertRaisesRegex(ServicePaused,'Unsupported'):
            r.support(lambda *_:dict(excerpts=[]),[dict(block=4,source=1,text='Unsupported')],self.ev,self.root)
        self.assertFalse(list(self.root.iterdir()))

    def test_private_diagnostics(self):
        result=SimpleNamespace(candidates=[SimpleNamespace(finish_reason='FinishReason.MAX_TOKENS')])
        info=r.diagnostics(result,'{"b0_s6":"private value"}','repair_prose')
        self.assertNotIn('private',json.dumps(info))
        self.assertEqual(info['pairs'],[[0,6,2]])
        self.assertEqual(info['finish'],['MAX_TOKENS'])

    def test_whole_draft_mapping(self):
        ev=[dict(url=f'https://a{i}.edu/article',excerpt=(chr(97+i)+' ')*16) for i in range(18)]
        body=''.join(f'<p>'+('garden '*47)+f'<a href="{e["url"]}">guidance</a></p>' for e in ev)
        draft=dict(body=body,evidence_log=[dict(e,block=i,claim='garden') for i,e in enumerate(ev)])
        claims=[dict(block=i,source=i,claim='garden') for i in range(18)]
        gen=Mock(return_value=dict(status='READY FOR REVIEW',claims=claims,rejected=[],blockers=[]))
        mapped,_=engine.audit_patch(gen,draft,draft,ev,self.root)
        self.assertEqual(mapped,draft)
        self.assertEqual(gen.call_args.args[1],'claim_audit')
        claims.pop()
        with self.assertRaisesRegex(ServicePaused,'Unverified local'):
            engine.audit_patch(gen,draft,draft,ev,self.root)

    def test_support_receipt_bound_to_text_and_excerpt(self):
        parts=[dict(block=4,source=1,text='Choose a clean feeder.')]
        r.support(lambda *_:dict(excerpts=['b4_s1']),parts,self.ev,self.root)
        self.assertTrue(r.checked(parts,self.ev,self.root))
        r.support(self.fail,parts,self.ev,self.root)
        self.ev[1]['excerpt']='Different text'
        self.assertFalse(r.checked(parts,self.ev,self.root))
