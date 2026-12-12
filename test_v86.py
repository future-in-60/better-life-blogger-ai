import os,unittest
from unittest.mock import Mock,patch
from select86 import resolve
from resilience import ServicePaused,retry
import editorial86,checkpoint86,supplement86
from response_guard import normalize,InvalidResponse


class Recovery(unittest.TestCase):
    def test_selector(self):
        self.assertEqual(resolve('49011010667'),resolve('blogger-auto-v84-49011010667-1'))
        for bad in ['../hello','x','1\nabc','123-1']:
            with self.assertRaises(ValueError):resolve(bad)

    def test_no_retry(self):
        with patch.dict(os.environ,STOP_ON_LIMIT='1'):
            for code in (429,503):
                error=RuntimeError()
                error.code=code
                call=Mock(side_effect=error)
                with self.assertRaises(ServicePaused):retry(call,lambda event:None,self.fail,fallback=self.fail)
                call.assert_called_once()

    def test_block_scope(self):
        draft=dict(body='<p>Retain this.</p><p>Run 1234 miles</p>',question='q',evidence_log=[])
        evidence=[dict(url='https://www.nps.gov/t',excerpt='Use caution')]
        corrected=editorial86.patch_one(Mock(return_value=dict(parts=[dict(source=0,text='Use caution.')])),draft,evidence,1,[])
        self.assertTrue(corrected['body'].startswith('<p>Retain this.</p>'))
        self.assertNotIn('1234',corrected['body'])
        self.assertIn('1234',draft['body'])
        with self.assertRaises(ServicePaused):supplement86.paragraph(dict(text='Wait 4 hours',source=0),evidence)

    def test_claim_locality(self):
        result=dict(claims=[dict(block=0,source=0,claim='fact')])
        with self.assertRaises(ServicePaused):
            editorial86.map_claims(Mock(return_value=result),dict(body='<p>Unlinked.</p>'),[dict(url='https://example.edu/p',excerpt='fact')])
        with self.assertRaises(InvalidResponse):
            normalize('{"status":"READY FOR REVIEW","claims":[{}],"blockers":[],"rejected":[]}', 'claim_audit')

    def test_missing_checkpoint(self):
        with patch('checkpoint86.Path.read_text',side_effect=FileNotFoundError):
            with self.assertRaises(ServicePaused):
                checkpoint86.recover_run('1',self.fail)

    def test_only_local_links_in_prompt(self):
        import json
        def generate(prompt,stage):
            data=json.loads(prompt[prompt.index('{"blocks"'):])
            self.assertEqual(data['blocks']['0']['allowed_sources'],[1])
            return dict(status='HOLD',claims=[],blockers=['unmatched'],rejected=[0])
        editorial86.map_claims(generate,dict(body='<p>Text <a href="b">source</a></p>'),[dict(url=u,excerpt='source') for u in 'ab'])

    def test_restart_at_final_review(self):
        from pathlib import Path
        import tempfile,json
        from budget82 import atomic
        from contextlib import ExitStack
        run='124'
        article=dict(body='<p>Preserved</p>',evidence_log=[],question='question',title='Title')
        state=dict(stage='review',policy='p',sources='s')
        selection=dict(question='question',category='Lifestyle')
        key=checkpoint86.digest('ps'+article['body'])
        passed=dict(status='READY FOR REVIEW',rejected=[],blockers=[])
        progress=dict(key=key,stage='final-review',draft=article,review=passed,mapping=passed,pending=[],round=1)
        with tempfile.TemporaryDirectory() as directory,ExitStack() as stack:
            cwd=os.getcwd()
            os.chdir(directory)
            stack.callback(os.chdir,cwd)
            stack.enter_context(patch.dict(os.environ,GITHUB_RUN_ID='12345'))
            atomic(Path('source86/pending-auto.json'),state)
            atomic(Path('previous/research-diagnostics.json'),[dict(question='question',sufficient=True)])
            atomic(Path('checkpoint/recovery86/124/progress.json'),progress)
            stack.enter_context(patch('checkpoint86.validate',return_value=(selection,article,[],passed)))
            stack.enter_context(patch('checkpoint86.resume82.policy',return_value='rules'))
            stack.enter_context(patch('checkpoint86.supplement86.expand',side_effect=AssertionError))
            stack.enter_context(patch('checkpoint86.editorial86.map_claims',side_effect=AssertionError))
            review=stack.enter_context(patch('checkpoint86.editorial83.review',side_effect=ServicePaused('503')))
            with self.assertRaisesRegex(ServicePaused,'503'):
                checkpoint86.recover_run(run,self.fail)
            review.assert_called_once()
            self.assertEqual(json.loads(Path('output/recovery-progress.json').read_text())['stage'],'final-review')
            self.assertEqual(json.loads(Path('output/write.json').read_text())['body'],article['body'])

    def test_policy_changed(self):
        import time
        source={'run-info':dict(run_id='1',version='8.5.3'),'selection':dict(automatic=True,question='why',category='Lifestyle'),
            'write':dict(question='why'),'evidence-checked':[],'review':{}}
        state=dict(model=checkpoint86.PRIMARY,stage='review',question='why',saved=time.time(),policy='wrong')
        with self.assertRaisesRegex(ServicePaused,'policy'):
            checkpoint86.validate('1',state,source.__getitem__)
