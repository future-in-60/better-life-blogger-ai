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
                with self.assertRaises(ServicePaused) as raised:retry(call,lambda event:None,self.fail,fallback=self.fail)
                self.assertEqual(raised.exception.code,code)
                call.assert_called_once()

    def test_block_scope(self):
        draft=dict(body='<p>Retain this.</p><p>Run 1234 miles</p>',question='q',evidence_log=[])
        evidence=[dict(url='https://www.nps.gov/t',excerpt='Use caution.')]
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
        evidence=[dict(url=f'https://a{i}.edu/p',excerpt=(chr(97+i)+' ')*15) for i in range(15)]
        article=dict(body='<h2>Title</h2>'*3+' '.join(['body']*800)+''.join(f'<p>Preserved <a href="{e["url"]}">source</a></p>' for e in evidence),
                     evidence_log=[dict(e,block=i+3,claim='Preserved') for i,e in enumerate(evidence)],question='question',title='Title')
        state=dict(stage='review',policy='p',sources='s')
        selection=dict(question='question',category='Lifestyle')
        key=checkpoint86.digest('ps'+article['body'])
        passed=dict(status='READY FOR REVIEW',rejected=[],blockers=[])
        progress=dict(key=key,stage='final-review',draft=article,review=passed,mapping=dict(passed,claims=[dict(block=i+3,source=i,claim='Preserved') for i in range(15)]),pending=[],round=1)
        with tempfile.TemporaryDirectory() as directory,ExitStack() as stack:
            cwd=os.getcwd()
            os.chdir(directory)
            stack.callback(os.chdir,cwd)
            stack.enter_context(patch.dict(os.environ,GITHUB_RUN_ID='12345'))
            atomic(Path('source86/pending-auto.json'),state)
            atomic(Path('previous/research-diagnostics.json'),[dict(question='question',sufficient=True)])
            atomic(Path('checkpoint/recovery86/124/progress.json'),progress)
            stack.enter_context(patch('checkpoint86.validate',return_value=(selection,article,evidence,passed)))
            stack.enter_context(patch('checkpoint86.resume82.policy',return_value='rules'))
            stack.enter_context(patch('checkpoint86.revise',side_effect=AssertionError))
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

    def test_rollback_protection(self):
        import tempfile,json
        from pathlib import Path
        for run,(origin,stage,words,n) in checkpoint86.BASELINES.items():
            with tempfile.TemporaryDirectory() as d:
                folder=Path(d)
                draft=dict(body='<p>'+'word '*(words or 824)+'</p>',evidence_log=[])
                state=dict(key='k',draft=draft,stage=stage,pending=checkpoint86.PENDING[run],round=1)
                def check():
                    return checkpoint86.check_resume(run,folder,state,[{}]*n)
                with self.assertRaises(ServicePaused):
                    check()
                (folder/f'{origin}-{stage}-10.json').write_text(json.dumps(state))
                self.assertEqual(check()['words'],words or 824)
                draft['body']='<p>'+'word '*783+'</p>'
                with self.assertRaises(ServicePaused):
                    check()
                (folder/'99999999999-review-11.json').write_text(json.dumps(state))
                with self.assertRaises(ServicePaused):
                    check()

    def test_block_four_wrong_source_and_altered_quote(self):
        evidence=[dict(url=f'https://a{i}.edu/p',excerpt=f'Excerpt {i}') for i in range(12)]
        draft=dict(body='<p>x</p>'*4+'<p><a href="https://a10.edu/p">Citation</a></p>',
                   evidence_log=[dict(evidence[10],block=4,claim='Citation')])
        item=dict(block=4,source=11,claim='Citation')
        with self.assertRaisesRegex(ServicePaused,'block 4 source 11'):
            editorial86.verify_mapping(draft,dict(claims=[item]),evidence)
        item['source']=10
        with patch('editorial86.sufficient',return_value=True):
            editorial86.verify_mapping(draft,dict(claims=[item]),evidence)
            evidence[10]['excerpt']='different'
            with self.assertRaises(ServicePaused):
                editorial86.verify_mapping(draft,dict(claims=[item]),evidence)

    def test_recovery_stops_even_without_workflow_flag(self):
        with patch.dict(os.environ,CHECKPOINT_RUN='49012316787',STOP_ON_LIMIT=''):
            err=RuntimeError('outage')
            err.code=503
            call=Mock(side_effect=err)
            events=[]
            with self.assertRaises(ServicePaused) as paused:
                retry(call,events.append,self.fail,fallback=self.fail)
            self.assertEqual(paused.exception.code,503)
            self.assertEqual(len(events),1)
            self.assertFalse(events[0]['retry'])
            call.assert_called_once()
            self.assertIsNone(ServicePaused('Independent review HOLD').code)

    def test_save_first_photo_before_next_batch_outage(self):
        from photos import add_photos
        from test_photos import Photos
        def pages(query,searches):
            page=Photos().page()
            page['title']='File:'+query+'.jpg'
            page['imageinfo'][0]['descriptionurl']+=query
            return [page]
        saved=[]
        with patch('photos.candidates',side_effect=pages),patch('photos.relevant',return_value=True), \
             patch('photos.download',side_effect=lambda m:m['title'].encode()),patch('photos.store',return_value='test.webp'):
            def verify(*args):
                if saved:
                    raise ServicePaused('HTTP 503',code=503)
                return True
            with self.assertRaises(ServicePaused):
                add_photos('<p>Text</p>','Garden plants','preview',verifier=verify,
                           extra=['garden','plants'],on_approved=lambda rows:saved.extend(rows))
        self.assertEqual(len(saved),1)
        self.assertTrue(saved[0]['visual_approved'])

    def test_trail_units_and_same_page_different_block(self):
        import editorial83 as ed
        rows=[dict(url='https://nps.gov/t',excerpt='Trail distance 3 miles',block=0),
              dict(url='https://nps.gov/t',excerpt='Trail distance 3 km',block=1)]
        body='<p>Trail distance 3 km <a href="https://nps.gov/t">Trail</a></p>'
        self.assertIn(0,ed.local_checks(body,rows,True))
        self.assertFalse(ed.local_checks(body.replace('3 km','3 miles'),rows,True))
        self.assertNotEqual(ed.quantities('2 liters'),ed.quantities('2 gallons'))

    def test_repeated_section(self):
        rows=[dict(url=f'https://a{i}.edu/t',excerpt=text) for i,text in enumerate(['Use curtains','Reduce noise','Ask the doctor'])]
        draft=dict(body='<p>Keep</p>'+'<p>repeat</p>'*3,question='sleep',evidence_log=[])
        parts=[dict(text=e['excerpt'],source=i) for i,e in enumerate(rows)]
        updated=editorial86.repair_repetitions(Mock(side_effect=[dict(parts=[p]) for p in parts for _ in range(2)]),draft,rows,[1,2,3])
        self.assertTrue(updated['body'].startswith('<p>Keep</p>'))
        self.assertNotIn('repeat',updated['body'])
        with self.assertRaises(ServicePaused):
            editorial86.repair_repetitions(Mock(return_value=dict(parts=parts[:1]*3)),draft,rows,[1,2,3])
