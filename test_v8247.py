"""Exercise the production schema selector with the network transport replaced."""
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import budget82 as budget
import main
import repair824
import sections811
import test_v87
from response_guard import InvalidResponse
from resilience import ServicePaused


class PatchTransport(unittest.TestCase):
    setUp = test_v87.Offline.setUp

    def compose(self, *responses, both=False):
        budget.bind('topic')
        self.sent = []
        fields = {'p0': dict(source_id=1, excerpt='Listen carefully.', target_words=40),
                  'p1': dict(source_id=2, excerpt='Respect privacy.', target_words=40)}
        draft = dict(p0='Listen for 10 minutes.',p1='Wait twice.' if both else 'Respect privacy.')
        for k in fields:
            draft['detail_'+k] = draft['use_'+k] = ''
        replies = iter([json.dumps(draft), *responses])

        def invoke(client, stage, **kw):
            self.sent.append((kw['contents'], kw['config'].response_json_schema))
            return SimpleNamespace(text=next(replies), candidates=[])
        with patch.object(main.budget82,'client'), patch.object(main,'invoke_model',invoke), patch.object(main,'save'):
            return sections811.compose(main.generate,Path('.'),fields,[dict(sources=[1,2])],'topic','Title','')

    def test_single_and_normal_draft(self):
        result = self.compose('{"p0":"Listen carefully."}')
        self.assertEqual(result, dict(p0='Listen carefully.',p1='Respect privacy.'))
        self.assertEqual(set(self.sent[0][1]['required']),{'p0','detail_p0','use_p0','p1','detail_p1','use_p1'})
        prompt,schema = self.sent[1]
        self.assertNotIn('detail_p',prompt)
        self.assertEqual(schema['required'],['p0'])
        self.assertEqual(list(schema['properties']),['p0'])
        self.assertFalse(schema['additionalProperties'])
        self.assertEqual(json.loads(prompt[prompt.index('{'):])['slots']['p0']['source_id'],1)

    def test_multiple(self):
        result=self.compose('{"p1":"Respect privacy.","p0":"Listen carefully."}',both=True)
        self.assertEqual(result['p1'],'Respect privacy.')
        self.assertEqual(len(self.sent),2)

    def test_partial(self):
        result=self.compose('{"p0":"Listen carefully.","p1":"Wait twice."}',
                            '{"p1":"Respect privacy."}',both=True)
        self.assertEqual(result['p0'],'Listen carefully.')
        self.assertEqual(self.sent[-1][1]['required'],['p1'])
        self.assertNotIn('Listen carefully.',self.sent[-1][0])

    def test_duplicate_then_retry(self):
        self.compose('{"p0":"First.","p0":"Second."}','{"p0":"Listen carefully."}')
        self.assertIn('duplicate_patch_key',self.sent[-1][0])
        self.assertEqual(len(self.sent),3)

    def test_hold(self):
        with self.assertRaisesRegex(ServicePaused,'forbidden_markup'):
            self.compose('[]','{"p0":"<p>Listen.</p>"}')
        self.assertEqual(len(self.sent),3)
        self.assertEqual(len(budget.read()['manuscripts'][budget.identity('topic')]['rounds']),2)

    def test_mixed_empty_and_unsafe(self):
        self.compose('{"p0":" ","p1":"This guarantees results."}',
                     '{"p0":"Listen carefully.","p1":"Respect privacy."}',both=True)
        self.assertEqual(self.sent[-1][1]['required'],['p0','p1'])
        self.assertIn('scope_mismatch',self.sent[-1][0])
        self.assertIn('empty_patch',self.sent[-1][0])

    def test_cache_isolation(self):
        import resilience
        import os
        data=json.dumps(dict(slots={'p2':{}}))
        legacy=sections811.PREFIX+repair824.MARK+data
        new=repair824.PATCH_PREFIX+data
        model=os.getenv('GEMINI_MODEL',budget.PRIMARY)
        resilience.cached('prose89',legacy,model,lambda:dict(p2='Legacy.'))
        with patch('main.generate_uncached',return_value=dict(p2='New.')) as send:
            self.assertEqual(main.generate(legacy,'prose89'),dict(p2='Legacy.'))
            self.assertEqual(main.generate(new,'prose89'),dict(p2='New.'))
            self.assertEqual(main.generate(new,'prose89'),dict(p2='New.'))
            send.assert_called_once_with(new,'prose89')
        with patch('resilience.cached',return_value=dict(p2='Mixed.',detail_p2='')):
            with self.assertRaisesRegex(InvalidResponse,'unexpected_patch_key'):
                main.generate(new,'prose89')

    def test_invalid_wire_never_retries_outside_rounds(self):
        prompt=repair824.PATCH_PREFIX+json.dumps(dict(slots={'p2':{}}))
        for raw,code in [
            ('{','malformed_json'),('[]','invalid_root_type'),
            ('{"p2":"x","p2":"y"}','duplicate_patch_key'),
            ('{}','missing_patch_key'),('{"p2":"x","detail_p2":""}','unexpected_patch_key'),
            ('{"p2":null}','invalid_patch_type'),('{"p2":"  "}','empty_patch'),
            ('{"p2":"x < 2"}','forbidden_markup'),('{"p2":"<b>x</b>"}','forbidden_markup'),
            ('{"p2":"looks complete"}','truncated_response')]:
            finish='MAX_TOKENS' if code=='truncated_response' else 'STOP'
            reply=SimpleNamespace(text=raw,candidates=[SimpleNamespace(finish_reason=finish)])
            with self.subTest(code=code), patch('main.budget82.client'), patch('main.invoke_model',return_value=reply) as send:
                with self.assertRaises(InvalidResponse) as caught:
                    main.generate_uncached(prompt,'prose89')
                self.assertEqual(caught.exception.code824,code)
                send.assert_called_once()

    def test_source_constraints(self):
        for text,source in [('Wait 15 minutes.','Wait briefly.'),
                            ('This always prevents illness.','Wash hands.'),
                            ('Teens wait 3 days.','Adults wait 3 days.'),
                            ('Wait 3 days after class.','Wait 3 days before class.')]:
            with self.subTest(text=text):
                self.assertTrue(repair824.reason(text,source))

    def test_public_diagnostics_hide_response(self):
        import contextlib
        import io
        import runpy
        root=Path('report')
        root.mkdir()
        row=dict(schema='p-only-8247',round=1,remaining=1,wire='PRIVATE',
                 errors={'p0':'duplicate_patch_key','p1':'PRIVATE','PRIVATE':'empty_patch'})
        (root/'patch824-test-1.json').write_text(json.dumps(dict(data=row)))
        output=io.StringIO()
        with patch('sys.argv',['diagnose_run.py',str(root)]),contextlib.redirect_stdout(output):
            runpy.run_path(str(Path(__file__).with_name('diagnose_run.py')))
        self.assertIn('duplicate_patch_key',output.getvalue())
        self.assertNotIn('PRIVATE',output.getvalue())
