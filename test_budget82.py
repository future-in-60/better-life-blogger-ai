import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import budget82 as b
import resume82
import photo_test
import photos
from resilience import retry


class Budget(unittest.TestCase):
    def setUp(self):
        self.clock=b.time.time()
        for name,func in [('time',lambda:self.clock),('sleep',lambda n:setattr(self,'clock',self.clock+n))]:
            patcher=patch('budget82.time.'+name,func)
            patcher.start()
            self.addCleanup(patcher.stop)
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        cwd=os.getcwd()
        os.chdir(folder.name)
        self.addCleanup(os.chdir,cwd)
        env=patch.dict(os.environ,GEMINI_DAILY_CAP='10',GEMINI_RPM_CAP='8')
        env.start()
        self.addCleanup(env.stop)

    def start_same_day(self):
        # Backoff and pacing must not split same-day assertions across midnight.
        # Keep the actual clock for tests comparing filesystem timestamps.
        self.clock=b.datetime.fromtimestamp(self.clock,b.PACIFIC).replace(hour=12).timestamp()

    def test_daily_stop_persists(self):
        exc=RuntimeError('RequestsPerDayPerProjectPerModel')
        exc.code=429
        with self.assertRaises(b.QuotaStop):
            b.invoke('visual',Mock(side_effect=exc))
        with self.assertRaises(b.QuotaStop):
            b.invoke('body',self.fail)
        self.assertEqual(b.read()['stages'],{'visual':1})
        with patch('budget82.today',return_value='next-day'):
            self.assertEqual(b.check()['stages'],{})

    def test_daily_cap_shared(self):
        self.start_same_day()
        os.environ['GEMINI_DAILY_CAP']='2'
        b.invoke('body',lambda:1)
        b.invoke('visual',lambda:1)
        with self.assertRaises(b.QuotaStop):
            b.invoke('review',self.fail)

    def test_minute_only(self):
        self.start_same_day()
        exc=RuntimeError('RequestsPerMinutePerProjectPerModel')
        exc.code=429
        waits=[]
        method=Mock(side_effect=[exc,'ok'])
        self.assertEqual(retry(lambda:b.invoke('body',method),lambda e:None, waits.append),'ok')
        self.assertEqual(waits,[61])
        self.assertEqual(b.read()['stages']['body'],2)
        self.assertIsNone(b.read()['blocked'])

    def test_stop_during_photo_planning(self):
        with self.assertRaises(b.QuotaStop):
            photos.add_photos('<p>X</p>','X','preview',planner=Mock(side_effect=b.QuotaStop()))

    def test_resume(self):
        e=[dict(url='https://a.edu/1',excerpt='before')]
        resume82.record('question','photos',e,dict(title='done'),{},'policy')
        self.assertEqual(resume82.matching('question',e,'policy')['stage'],'photos')
        self.assertFalse(resume82.matching('question',e,'changed'))
        e[0]['excerpt']='after'
        self.assertFalse(resume82.matching('question',e,'policy'))

    @patch('photo_test.request_batch',return_value={0})
    def test_visual_reuse(self, api):
        items=[(b'a','sun'),(b'b','sun')]
        self.assertEqual(photo_test.review_batch(items,'title'),{0})
        self.assertEqual(photo_test.review_batch(items[::-1],'title'),{1})
        self.assertEqual(api.call_count,1)
        photo_test.review_batch(items,'other')
        photo_test.review_batch([(b'c','sun')],'title')
        self.assertEqual(api.call_count,3)

    def test_exclude_pending_overlap(self):
        import auto82
        task=auto82.rank([],[],{},{},0)[0]
        resume82.record(task['question'],'writing')
        auto82.exclude(task['question'])
        self.assertFalse(resume82.load())
        self.assertNotIn(task,auto82.rank([],[],{},{},0))

    def test_ceiling_survives_candidate_changes(self):
        self.start_same_day()
        with patch.dict(os.environ, GEMINI_DAILY_CAP='75', GEMINI_RPM_CAP='40', GITHUB_RUN_ID='a'):
            for _ in range(6):
                b.reserve('source_check')
                b.reserve('excerpts')
            with self.assertRaisesRegex(b.QuotaStop,'research'):
                b.invoke('source_check',self.fail)
            for _ in range(10):
                b.reserve('body')
            with self.assertRaisesRegex(b.QuotaStop,'per-run request'):
                b.invoke('visual',self.fail)
            os.environ['GITHUB_RUN_ID']='b'
            b.reserve('source_check')
            self.assertEqual(b.read()['run_calls'],1)
            self.assertEqual(sum(b.read()['stages'].values()),23)

    def test_daily_limit_blocks_before_client(self):
        os.environ['GEMINI_DAILY_CAP']='1'
        b.reserve('body')
        with self.assertRaises(b.QuotaStop):
            b.invoke('visual',self.fail)
        self.assertEqual(b.read()['blocked'],'local daily budget')
        self.assertEqual(b.read()['run_calls'],1)

    def test_auto_blocked_before_network(self):
        import main
        os.environ['GEMINI_DAILY_CAP']='1'
        b.reserve('source_check')
        with patch.dict(os.environ, EDITOR_MODE='AUTO', DELIVERY='preview', ARTICLE_BRIEF=''), \
             patch('main.request') as http, patch('main.generate') as model:
            with self.assertRaises(b.QuotaStop):
                main.main()
            http.assert_not_called()
            model.assert_not_called()

    def test_legacy_limit_migration(self):
        with patch.dict(os.environ,GEMINI_DAILY_CAP='400'):
            state=b.read()
            state.update(stages={'visual':75},blocked='local daily budget',limit=75)
            b.save(state)
            b.reserve('recovery')
            self.assertEqual(sum(b.read()['stages'].values()),76)
            b.save(dict(b.read(),blocked='provider day quota'))
            with self.assertRaises(b.QuotaStop):
                b.reserve('recovery')

    def test_parallel_dispatch_pacing(self):
        from concurrent.futures import ThreadPoolExecutor
        with patch.dict(os.environ,GEMINI_DAILY_CAP='400',GEMINI_RPM_CAP='10'):
            with ThreadPoolExecutor(4) as pool:
                calls=list(pool.map(lambda _:b.invoke('visual',b.time.time),range(12)))
            times=sorted(calls)
            self.assertTrue(all(y-x>=6 for x,y in zip(times,times[1:])))
            self.assertGreaterEqual(times[10]-times[0],60)
            self.assertEqual(b.read()['run_calls'],12)

    def test_structured_quota_priority(self):
        from resilience import quota_kind
        error=RuntimeError('Daily limits and RPM')
        error.code=429
        error.details={'details':[{'violations':[{'quotaId':'GenerateContentInputTokensPerMinutePerModel'}]}]}
        self.assertEqual(quota_kind(error),'tpm')
        error.details['details'][0]['violations'].append({'quotaId':'RequestsPerDayPerModel'})
        self.assertEqual(quota_kind(error),'day')

    def test_tpm_window(self):
        first=b.invoke('visual',b.time.time,estimate=150000)
        last=b.invoke('metadata',b.time.time,estimate=110000)
        self.assertGreaterEqual(last-first,60)

    def test_unspecified_429_stops_without_daily_penalty(self):
        err=RuntimeError('capacity')
        err.code=429
        with self.assertRaises(b.QuotaStop):
            b.invoke('visual',Mock(side_effect=err))
        self.assertIsNone(b.read()['blocked'])
        self.assertGreater(b.read()['cooldown'],self.clock)

    def test_revisions_keep_source_context(self):
        from writer import compose
        indexed=[dict(id=i,excerpt='Evidence '+str(i),url='https://'+str(i%3)+'.edu/page') for i in range(15)]
        prompts=[]
        def generate(prompt,stage):
            prompts.append(prompt)
            ids=range(9) if len(prompts)==1 else range(7,15)
            return dict(body='<p>'+('word '*455)+'</p>',status='READY FOR REVIEW',blockers=[],
                        evidence_log=[dict(source_id=i,claim='fact') for i in ids])
        draft=compose(generate,'',dict(brief='question'),indexed,{})
        self.assertEqual(len(prompts),2)
        self.assertTrue(all('Evidence 14' in p and 'Evidence 0' in p for p in prompts))
        self.assertEqual(len({c['source_id'] for c in draft['evidence_log']}),15)

    def test_limited_revision(self):
        from writer import revise_blocks
        evidence=[dict(url='https://'+str(i%3)+'.edu/a',excerpt='Evidence '+str(i)) for i in range(15)]
        context=dict(brief='question',checked_source_excerpts=evidence,rejected=[1])
        original=dict(body='<p>Keep this opening.</p><p>Replace this.</p>')
        self.assertEqual(revise_blocks(self.fail,"",dict(context,rejected=[]),original,["issue"])["status"],"HOLD")
        self.assertEqual(revise_blocks(self.fail,"",dict(checked_source_excerpts=evidence),original,["issue"])["body"],original["body"])
        patch=dict(status='READY FOR REVIEW',blockers=[],evidence_log=[dict(claim='fact',source_id=i) for i in range(15)],
                   body='<p data-index="1">'+('word '*875)+'</p>')
        result=revise_blocks(Mock(return_value=patch),'',context,original,['unsupported'])
        self.assertEqual(result['status'],'READY FOR REVIEW')
        self.assertIn('Keep this opening.',result['body'])
        self.assertNotIn('Replace this.',result['body'])
        patch['body']='<p data-index="100">Invalid.</p>'
        self.assertEqual(revise_blocks(Mock(return_value=patch),'',context,original,['issue'])['status'],'HOLD')

    def test_checkpoint_keeps_rejection_for_matching_draft(self):
        findings=dict(status='HOLD',blockers=['Unverified example'])
        resume82.record('q','review',[],dict(body='original'),rules='rules',findings=findings)
        self.assertEqual(resume82.matching('q',[],'rules')['findings'],findings)
        self.assertFalse(resume82.matching('q',[],'new policy'))
        resume82.record('q','review',[],dict(body='edited'),rules='rules')
        self.assertNotIn('findings',resume82.load())

    def test_portable_budget_keeps_limits(self):
        self.start_same_day()
        b.reserve('body')
        b.LEDGER.write_bytes(b.REPORT.read_bytes())
        t=self.clock
        b.invoke('qualification',lambda:'ok',model_id=b.BACKUP)
        self.assertGreaterEqual(self.clock-t,6)
        self.assertEqual(b.read()['models'],{b.PRIMARY:1,b.BACKUP:1})

    def test_backup_calls_limited_and_shared(self):
        self.start_same_day()
        for _ in range(5):
            b.invoke('body',lambda:1,model_id=b.BACKUP)
        with self.assertRaises(b.QuotaStop):
            b.invoke('body',self.fail,model_id=b.BACKUP)
        b.invoke('review',lambda:1)
        self.assertEqual(b.read()['run_calls'],6)
        self.assertEqual(b.read()['models'],{b.PRIMARY:1,b.BACKUP:5})

    def test_503_cooldown(self):
        from resilience import ServicePaused
        b.pause_model(b.PRIMARY)
        with self.assertRaises(ServicePaused):
            b.invoke('block_review', self.fail)
        self.assertFalse(b.read()['stages'])
        self.clock+=901
        self.assertEqual(b.invoke('block_review',lambda:'recovered'),'recovered')

    def test_review_restored_after_outage(self):
        from resilience import ServicePaused
        import main
        from unittest.mock import Mock
        error=RuntimeError('unavailable')
        error.code=503
        fake=Mock()
        fake.models.generate_content.side_effect=error
        draft=dict(body='<p>Stored manuscript</p>',question='q')
        resume82.record('q','review',[],draft,rules='rules')
        with patch('budget82.client',return_value=fake), \
             patch('builtins.print'):
            from resilience import retry
            with patch('resilience.retry',side_effect=lambda call,record,**kw:retry(call,record,lambda s:None,**kw)):
                with self.assertRaises(ServicePaused):
                    main.generate_uncached('review all','block_review')
        self.assertEqual(3,fake.models.generate_content.call_count)
        self.assertEqual(resume82.matching('q',[],'rules')['draft'],draft)
        with self.assertRaises(ServicePaused):
            b.check_service(b.read(),b.PRIMARY)

    def test_recovery_probe(self):
        self.start_same_day()
        import main
        from resilience import ServicePaused
        with patch('budget82.client') as client, patch('builtins.print'):
            with self.assertRaises(ServicePaused):
                main.probe_review()
            client.assert_not_called()
            b.save(b.read())
            resume82.record('q','review',[],dict(body='saved'))
            before=resume82.FILE.read_bytes()
            send=client.return_value.models.generate_content
            error=RuntimeError()
            error.code=503
            send.side_effect=error
            with self.assertRaisesRegex(ServicePaused,'503'):
                main.probe_review()
            send.assert_called_once()
            self.assertEqual(before,resume82.FILE.read_bytes())
            with self.assertRaises(ServicePaused):
                b.check_service(b.read(),b.PRIMARY)
            self.clock+=901
            send.side_effect=None
            send.return_value.text='OK'
            main.probe_review()
            self.assertEqual(b.read()['stages']['recovery_probe'],2)

    def test_probe_sdk_transport_open(self):
        import main, httpx
        b.save(b.read())
        resume82.record('q','review',[],dict(body='saved'))
        reply=httpx.Response(200,json={'candidates':[{'content':{'parts':[{'text':'OK'}]}}]})
        with patch.dict(os.environ,GEMINI_API_KEY='fake'), patch('builtins.print'), \
             patch('httpx.HTTPTransport.handle_request',return_value=reply) as transport:
            main.probe_review()
            transport.assert_called_once()

    @patch('photo_test.request_batch',return_value={0})
    def test_skip_only_previously_rejected_files(self,api):
        photo_test.review_batch([(b'yes','sky'),(b'no','sky')],'storm')
        skip=photo_test.visual_verify.cached_rejection
        self.assertTrue(skip(b'no','sky','storm'))
        self.assertFalse(skip(b'yes','sky','storm'))
        self.assertFalse(skip(b'new','sky','storm'))
        self.assertFalse(skip(b'no','sky','another'))
        api.assert_called_once()
