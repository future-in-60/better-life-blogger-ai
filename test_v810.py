import unittest
import test_v897
import targeted884 as t


class StableResearch(unittest.TestCase):
    setUp = test_v897.FollowUp.setUp
    snapshot = test_v897.FollowUp.snapshot
    interrupted = test_v897.FollowUp.interrupted

    def test_unrelated_page_does_not_discard_audit(self):
        self.interrupted()
        before = t.restore(self.q,self.pages)
        self.pages['https://new.edu/info']='Additional material for a beginner walking outdoors.'
        after = t.restore(self.q,self.pages)
        self.assertEqual(before[-2:],after[-2:])
        self.assertEqual(len(after[-1]),14)
        self.assertEqual(len(after[3]),3)

    def test_changed_batch_reenters_selection_without_repeating_unrelated_rejections(self):
        self.interrupted()
        *_,seen,pending=t.restore(self.q,self.pages)
        url=next(iter(pending.values()))[0]
        self.pages[url]+='Changed context.'
        *_,now,waiting=t.restore(self.q,self.pages)
        self.assertFalse(waiting)
        self.assertTrue(now)
        self.assertEqual(now,{p for p in seen if p[0]!=url}-set(pending.values()))

    def test_missing_registry_isolated_without_promoting_or_overwriting(self):
        self.interrupted()
        before=self.path.read_bytes()
        other='How can a beginner enjoy walking outdoors?'
        candidates=[dict(question=q,live85=self.pages,usable=3) for q in (self.q,other)]
        from unittest.mock import patch
        with patch.object(t.db,'lookup',side_effect=lambda *args:(lookup(*args)[0],[])):
            result=t.metrics.portfolio(candidates)
        self.assertEqual([r['question'] for r in result],[other])
        self.assertEqual(self.path.read_bytes(),before)

    def test_global_server_stop_not_swallowed(self):
        from unittest.mock import patch
        with patch.object(t,'potential',side_effect=t.ServicePaused('503',code=503)), self.assertRaises(t.ServicePaused):
            t.metrics.portfolio([dict(question='test',live85={})])

lookup=t.db.lookup


class YieldControl(unittest.TestCase):
    setUp=test_v897.FollowUp.setUp

    def test_empty_selection_stops_after_two_batches(self):
        from unittest.mock import Mock
        import audit895, budget82
        pages={url:'\n'.join('Study '+audit895.digest([url,i])+' for the course by scheduling reading and daily practice in advance.'
                           for i in range(60)) for url in self.pages}
        generate=Mock(return_value=dict(status='HOLD',excerpts=[],blockers=['indirect']))
        self.assertFalse(t.collect(self.q,pages,generate,[]))
        self.assertEqual(generate.call_count,2)
        self.assertTrue(t.potential(self.q,pages)['stalled'])
        self.assertTrue((t.ROOT/budget82.identity(self.q)/'current.json').is_file())

    def test_interrupted_request_does_not_hide_completed_empty_streak(self):
        empty=dict(status='response',stage='source_check',selected=0)
        interrupted=dict(status='interrupted',stage='source_check')
        self.assertTrue(t.metrics.stalled([empty,empty,interrupted]))
        self.assertFalse(t.metrics.stalled([empty,interrupted]))
        self.assertFalse(t.metrics.stalled([empty,dict(empty,selected=3),empty]))

    def test_generic_time_match_is_not_a_focus_strategy(self):
        q='How can you manage distractions and take effective breaks during focused work?'
        direct='Turn off phone notifications to avoid distractions during focused work.'
        pages={'https://school.edu/info':'Time management is an important skill for all students.\n'+direct}
        self.assertEqual([x[1] for x in t.ranked(q,pages,[],set())],[direct])


class Verdicts(unittest.TestCase):
    def test_sparse_ids_and_invalid_responses(self):
        from types import SimpleNamespace
        import audit895 as a
        from google.genai.types import GenerateContentConfig
        prompt=a.VERDICT_PREFIX+'{"question":"q","documents":{"url":{"39":"a","4":"b"}}}'
        config=GenerateContentConfig(response_json_schema=a.verdict_schema(prompt))
        self.assertEqual(config.response_json_schema['required'],['id_39','id_4'])
        def parse(raw):
            return a.verdicts(prompt,SimpleNamespace(text=raw))
        self.assertEqual(parse('{"id_4":"duplicate","id_39":"supported"}'),
                         dict(excerpts=['39'],rejections=[dict(id='4',reason='duplicate')]))
        for raw in ['{}','{"id_4":"supported","id_39":"maybe"}',
                    '{"id_4":"supported","id_39":"supported","id_4":"other"}',
                    '{"id_1":"supported","id_39":"supported"}']:
            with self.assertRaises(t.ServicePaused):
                parse(raw)


class ClaimConflict(unittest.TestCase):
    def test_ready_status_with_rejections_holds_before_photos(self):
        from editorial86 import map_claims
        def review(prompt, stage):
            return dict(status='READY FOR REVIEW',rejected=[1,5,10,14,20],claims=[],blockers=[])
        draft=dict(body='<h2>How can I start?</h2>'*21,evidence_log=[])
        _,result=map_claims(review,draft,[])
        self.assertEqual(result['status'],'HOLD')
        self.assertEqual(result['rejected'],[1,5,10,14,20])
        self.assertTrue(result['blockers'])


class Outline(unittest.TestCase):
    def test_nonsequential_ids_and_missing_assignments(self):
        import grounded89 as g,json
        prompt=g.OUTLINE+json.dumps(dict(question='test',sources=[dict(id=i) for i in range(3,21)]))
        data={n:n+' topic?' for n in g.SECTIONS}
        data.update({'source_'+str(i):g.SECTIONS[i%4] for i in range(3,21)})
        data['opening_source']='source_20'
        sections=g.outline_result(prompt,json.dumps(data))['sections']
        self.assertEqual(sections[0]['sources'][0],20)
        self.assertEqual(sorted(k for s in sections for k in s['sources']),list(range(3,21)))
        for invalid in ['none','source_99',['source_5','source_6']]:
            with self.assertRaises(t.ServicePaused):
                g.outline_result(prompt,json.dumps(dict(data,opening_source=invalid)))
        del data['source_5']
        with self.assertRaises(t.ServicePaused):
            g.outline_result(prompt,json.dumps(data))


class LegacyConflict(unittest.TestCase):
    setUp=test_v897.FollowUp.setUp
    snapshot=test_v897.FollowUp.snapshot
    interrupted=test_v897.FollowUp.interrupted

    def test_legacy_decisions_quarantined_without_resetting_usage(self):
        import budget82 as b
        self.interrupted()
        original=self.snapshot()
        del original['verified_sha256']
        original['verified'].append(dict(url=next(iter(self.pages)),excerpt='missing'))
        b.atomic(self.path,original)
        before=b.LEDGER.read_bytes()
        _,_,_,verified,path,_,_,pending=t.restore(self.q,self.pages)
        self.assertEqual(verified,[])
        self.assertEqual(pending,{})
        self.assertNotEqual(self.path,path)
        self.assertEqual(b.LEDGER.read_bytes(),before)
        self.assertEqual(self.snapshot(),original)


class ProviderIndependence(unittest.TestCase):
    def test_related_domains_are_not_independent(self):
        for a,b in [('medlineplus.gov','www.nhlbi.nih.gov'),('www.weather.gov','oceanservice.noaa.gov')]:
            self.assertEqual(t.institution('https://'+a),t.institution('https://'+b))

    def test_high_risk_catalogue_sensitivity(self):
        import editorial83,json
        tasks=json.loads(t.Path(__file__).with_name('tasks82.json').read_text())
        for item in tasks:
            if item['guide'] in ('fiber','swimming','support','stress'):
                self.assertTrue(editorial83.SENSITIVE.search(item['question']))


class SelectionPass(unittest.TestCase):
    setUp=test_v897.FollowUp.setUp

    def test_first_pass_never_promotes_without_independent_audit(self):
        import audit895 as a,main,json
        from unittest.mock import patch,Mock
        from types import SimpleNamespace
        stages=[]
        def send(client,stage,**kw):
            stages.append(stage)
            self.assertTrue(kw['contents'].startswith(a.VERDICT_PREFIX))
            keys=kw['config'].response_json_schema['required']
            values={k:'supported' if stage=='source_check' else 'indirect' for k in keys}
            return SimpleNamespace(text=json.dumps(values))
        with patch.object(main.budget82,'client',Mock()),patch.object(main,'invoke_model',send):
            self.assertEqual(t.collect(self.q,self.pages,main.generate,[]),[])
        self.assertEqual(stages,['source_check','excerpts'])


class AuditWindow(unittest.TestCase):
    setUp=test_v897.FollowUp.setUp
    snapshot=test_v897.FollowUp.snapshot

    def test_balanced_window_exact_sparse_ids(self):
        pending={str(2*i+1):(f'https://site{i%5}.edu/',str(i)) for i in range(29)}
        first=t.audit_window(pending,[])
        self.assertEqual(len(first),18)
        self.assertEqual(len({u for u,_ in first.values()}),5)
        rest=t.audit_window({i:p for i,p in pending.items() if i not in first},[])
        self.assertEqual(len(rest),11)
        self.assertEqual(first|rest,pending)

    def test_stop_when_sufficient_keep_unaudited_tail(self):
        import audit895
        pages={url:'\n'.join('Study '+audit895.digest([url,i])+' for the course by scheduling reading and daily practice in advance.'
                           for i in range(10)) for url in self.pages}
        sizes=[]
        def ask(prompt,stage):
            ids=[k for doc in audit895.payload(prompt)['documents'].values() for k in doc]
            sizes.append(len(ids))
            return dict(status='READY FOR REVIEW',blockers=[],excerpts=ids[:29])
        rows=t.collect(self.q,pages,ask,[])
        self.assertEqual(sizes,[30,18])
        self.assertEqual(len(rows),18)
        self.assertEqual(len(self.snapshot()['pending']),11)
        self.assertEqual(len(t.collect(self.q,pages,self.fail,[])),18)


class InterruptedWriting(unittest.TestCase):
    setUp=test_v897.FollowUp.setUp

    def test_no_quality_hold_or_existing_body_can_resume(self):
        import interrupted810 as tr,queue87
        import budget82 as b
        state=dict(stage='writing',question=self.q,draft=None)
        reason='HTTP 503 paused without retry'
        detail=dict(state,run=dict(run_id='44'),pause=dict(kind='server',next_stage='writing',reason=reason))
        queue87.enqueue(state,'44',reason)
        b.reserve('metadata')
        self.assertTrue(tr.eligible(state,detail))
        self.assertFalse(tr.eligible(dict(state,draft={'body':'test'}),detail))
        self.assertFalse(tr.eligible(state,dict(detail,blockers=['unsupported'])))
        self.assertFalse(tr.eligible(state,dict(detail,pause=dict(kind='hold'))))
        b.atomic(queue87.ROOT/'server810'/b.identity(self.q),{})
        self.assertFalse(tr.eligible(state,detail))

    def test_transport_never_classified_as_new(self):
        from pipeline84 import classify
        start=dict(archived=[self.q],history=[],stage='writing',pending=self.q,transport_resume=True)
        selection=dict(question=self.q,automatic=True)
        self.assertEqual(classify(start,selection,{},False),'recovery')
        with self.assertRaises(ValueError):
            classify(dict(start,transport_resume=False),selection,{},False)


class ResumeEvidence(unittest.TestCase):
    setUp=test_v897.FollowUp.setUp

    def test_only_exact_sources_and_policy_bind_recovery(self):
        import budget82 as b, json, resume82, interrupted810 as tr, queue87, photos
        from unittest.mock import patch
        task=next(item for item in json.loads(t.Path(tr.__file__).with_name('tasks82.json').read_text())
                  if item['guide']=='support')
        q=task['question']
        t.Path('editorial_prompt.txt').write_text('independent review')
        b.bind(q)
        b.reserve('outline89')
        reason='HTTP 503 paused without retry'
        rows=[dict(url=url,excerpt=line) for url,text in self.pages.items() for line in text.splitlines()]
        resume82.record(q,'writing',rows,rules=resume82.policy(task))
        state=resume82.load()
        queue87.enqueue(state,'44',reason)
        b.atomic(queue87.ROOT/'last-hold84.json',dict(state,run=dict(run_id='44'),
                 pause=dict(kind='server',next_stage='writing',reason=reason)))
        found=dict(task,live85=self.pages,usable=3,candidates85=list(range(6)))
        with patch('feasibility85.shortlist',return_value=[found]),patch.object(photos,'staged',[]), \
                patch.object(t,'restore',return_value=(self.pages,{},[],rows)):
            row=rows[0].copy()
            rows[0]['excerpt']+=' changed'
            self.assertIsNone(tr.prepare([]))
            rows[0]=row
            self.assertEqual(tr.prepare([])[0],q)
            self.assertEqual(b._article.get(),(b.identity(q),True))
            self.assertIsNone(tr.prepare([]))
            self.assertEqual(b.read()['manuscripts'][b.identity(q)]['total'],1)


class ShortDraft(unittest.TestCase):
    def test_append_only_preserves_factual_blocks(self):
        import supplement86,json
        from grounded89 import bindings
        ev=[dict(url=f'https://school{i%3}.edu/page',excerpt='Detail '+str(i)) for i in range(15)]
        body=''
        log=[]
        for i,row in enumerate(ev):
            if i%5==0:
                body+='<h2>What next?</h2>'
            original='Practice '+('a '*21)
            body+=f"""<p>{original}<a href="{row['url']}">link</a></p>"""
            log.append(dict(row,block=i+i//5+1,claim=original))
        draft=dict(body=body+'<p>Hypothetical example. Imagine a choice.</p>',question='test',evidence_log=log)
        def gen(prompt,stage):
            return {k:'detail '+('b '*34) for k in json.loads(prompt[prompt.index('{'):])['slots']}
        extended=supplement86.extend_short_blocks(gen,draft,ev)
        self.assertEqual(bindings(extended,ev),bindings(draft,ev))
        self.assertNotIn('detail ',draft['body'])
        self.assertEqual(extended['body'].count('Practice'),15)


class ExampleLabel(unittest.TestCase):
    def test_label_deduplicated_without_accepting_measurements(self):
        from grounded89 import example_text
        self.assertEqual(example_text('Hypothetical Example: Imagine choosing a class.'),
                         'Hypothetical example. Imagine choosing a class.')
        for unsafe in ('Hypothetical example. Wait 10 minutes.', 'Hypothetical example: ', '<a>test</a>'):
            with self.assertRaises(t.ServicePaused):
                example_text(unsafe)


class RelationshipIntents(unittest.TestCase):
    def test_new_questions_are_distinct_and_have_trusted_source_candidates(self):
        import auto82,json
        root=t.Path(__file__).parent
        tasks=json.loads((root/'tasks82.json').read_text())
        guides=json.loads((root/'guides82.json').read_text())
        for row in tasks[-13:]:
            self.assertFalse(auto82.duplicate(row['question'],[x for x in tasks if x!=row]))
            self.assertGreaterEqual(len({t.institution(u) for u in guides[row['guide']] if t.r.allowed(u)}),3)
            self.assertGreaterEqual(len(set(row['photos85'])),6)
