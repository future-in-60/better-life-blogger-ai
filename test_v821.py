"""Synthetic integrations only. Offline runner forbids DNS, sockets and credentials."""
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch,Mock
import budget82 as b
import continuity821 as c
import draft817
import evidence818 as e
import interrupted810
import photo_test
import pipeline84
import queue87
import ready815 as ready
import resume82
import runtime812 as rt
import test_v818
from checkpoint885 import fingerprint
from resilience import ServicePaused


class Integration(unittest.TestCase):
    setUp=test_v818.Research.setUp
    verify=test_v818.Research.verify

    def lease(self):
        rows=self.verify()
        q=self.item['question']
        self.assertTrue(e.enqueue(self.item,rows,[]))
        return q,rows

    def test_rejected_photos_cannot_reenter_stock_after_research(self):
        q,rows=self.lease()
        self.enterContext(patch.object(ready,'RESERVED',[]))
        self.enterContext(patch.object(ready,'DENIED',set()))
        with patch('photos.candidates',return_value=[]),patch('photo_test.review_batch',return_value={0}):
            self.assertFalse(ready.reserve(self.item,rows))
        e.suspend(q,'visual or budget hold')
        queue87.enqueue(dict(question=q,stage='research'),'1','photo supply')
        self.assertEqual(sum(e.stock([self.item],[]).values()),0)
        self.assertFalse(list(e.queue(['Personal Growth'],[])))
        refill=list(e.queue(['Personal Growth'],[],refills=True))
        self.assertEqual(len(refill),1)
        self.assertEqual(json.loads((c.ROOT/b.identity(q)/'next.json').read_text())['action'],'REFILL_PHOTOS')
        with patch('photos.candidates',return_value=[]),patch('photo_test.review_batch') as judge:
            self.assertFalse(ready.reserve(self.item,rows))
            judge.assert_not_called()
        queue87.enqueue(dict(question=q,stage='writing'),'2','quality')
        self.assertFalse(list(e.queue(['Personal Growth'],[],refills=True)))

    def test_supplied_photos_not_enough_for_changed_sources(self):
        q,rows=self.lease()
        self.assertFalse(e.enqueue(self.item,rows[:-1],[]))
        self.assertFalse(e.enqueue(self.item,rows,[{'question':q}]))
        self.pages[next(iter(self.pages))]='Changed original text'
        self.assertFalse(sum(e.stock([self.item],[]).values()))
        self.assertFalse(ready.reserve(self.item,rows))

    def test_archived_transport_interruption_before_first_section(self):
        q,rows=self.lease()
        Path('editorial_prompt.txt').write_text('rules')
        rules=resume82.policy(self.item)
        resume82.record(q,'writing',rows,rules=rules)
        state=resume82.load()
        e.claim(q)
        b.reserve("outline89")
        reason='HTTP 503 circuit open'
        origin='1234'
        queue87.enqueue(state,origin,reason)
        b.atomic(queue87.ROOT/'last-hold84.json',dict(question=q,stage='writing',
                 run=dict(run_id=origin),pause=dict(kind='server',reason=reason,next_stage='writing')))
        import targeted884 as t
        from audit895 import digest
        b.atomic(t.ROOT/b.identity(q)/(origin+'-1.json'),dict(question=q,verified=rows,verified_sha256=digest(rows)))
        pipeline84.archive_pending('999-1')
        for i in range(2):
            with patch('feasibility85.shortlist',return_value=[dict(self.item,intent=q)]),patch('ready815.reserve',return_value=True),patch('photos.staged',[]):
                found=interrupted810.prepare([])
                if i:
                    self.assertIsNone(found)
                else:
                    self.assertEqual(found[:2],(q,rows))
        self.assertEqual(b._article.get(),(b.identity(q),True))
        plan=[dict(sources=[1,2])]
        meta=dict(title='Study')
        root=Path('checkpoint/new89')/b.identity(q)/fingerprint([plan,rows,meta,rules])
        b.atomic(root/'outline.json',dict(plan=plan))
        b.atomic(root/'metadata821.json',meta)
        with patch.dict(rt.POLICY,clear=True):
            self.assertEqual(rt.resume_outline(q,rows,rules),(meta,plan))
            with self.assertRaises(ServicePaused):
                rt.resume_outline(q,rows[::-1],rules)

    def test_503_budget_separate_from_rejections(self):
        from test_v812 import Failure
        q,rows=self.lease()
        b.bind(q)
        state=b.read()
        state['manuscripts'][b.identity(q)]['total']=31
        b.save(state)
        def send(model):
            b.reserve('prose89')
            raise Failure(503)
        with patch.dict(rt.POLICY,free_primary=True),self.assertRaises(b.QuotaStop):
            rt.dispatch('prose89',send,Mock())
        state=b.read()
        self.assertEqual(state['manuscripts'][b.identity(q)]['total'],32)
        self.assertIn(b.PRIMARY,state['outages'])
        self.assertFalse(ready.exhausted(q))

    def test_blogger_timeout_never_reposts(self):
        import requests
        ok=Mock(status_code=200)
        ok.json.return_value=dict(id='12')
        saved=Mock(status_code=200)
        post=dict(title='Title',content='Approved')
        saved.json.return_value=dict(status='DRAFT',**post)
        with patch.dict(os.environ,NEW_CATEGORY='Hobbies',GITHUB_RUN_ATTEMPT='1'),patch(
            'main.google_token',return_value='dummy'),patch.object(draft817,'payload',return_value=post),patch.object(
            draft817,'receipt',return_value=dict(verified_digest='a'*64,category='Hobbies',kind='new')),patch(
            'requests.request',side_effect=[ok,requests.Timeout(),requests.Timeout(),saved]) as http:
            with self.assertRaises(requests.Timeout):
                draft817.save(None,None)
            draft817.save(None,None)
            self.assertEqual([x.args[0] for x in http.call_args_list],['POST','GET','GET','GET'])

    def test_unknown_post_state_blocks_duplicate(self):
        with patch.dict(os.environ,NEW_CATEGORY='Hobbies',GITHUB_RUN_ATTEMPT='1'),patch(
            'main.google_token',return_value='dummy'),patch.object(draft817,'payload',return_value={}),patch.object(
            draft817,'receipt',return_value=dict(verified_digest='a'*64,category='Hobbies',kind='new')),patch(
            'requests.request',return_value=Mock(status_code=503)) as http:
            for _ in range(2):
                with self.assertRaises(ValueError):
                    draft817.save(None,None)
            self.assertEqual(http.call_count,1)

    def test_reasons_and_near_copies(self):
        self.assertTrue(c.near([80]*192,[[82]*192]))
        self.assertFalse(c.near([80]*192,[[180]*192]))
        self.assertEqual(photo_test.verdicts('{"0":"off_topic","1":"approved"}',2),['off_topic','approved'])
        for response in ['{}','{"0":"approved","0":"approved"}','{"0":"maybe"}']:
            with self.assertRaises(ValueError):
                photo_test.verdicts(response,1)
        self.assertEqual(c.alternatives('Which garden tools?', [dict(excerpt='garden shears')],[],['off_topic']),['garden shears'])

    def test_writing_budget_or_duplicate_excludes_refill(self):
        q,rows=self.lease()
        e.suspend(q,'photos')
        queue87.enqueue(dict(question=q,stage='research'),'1','missing photos')
        with patch.object(queue87,'approvals',return_value=[dict(question=q)]):
            self.assertFalse(c.photo_retry(self.item))
        state=b.read()
        state['manuscripts'][b.identity(q)]['total']=24
        b.save(state)
        self.assertFalse(c.photo_retry(self.item))

    def test_ready_queue_advances_after_photo_failure_without_new_research(self):
        import engine8
        first,rows=self.lease()
        other=dict(self.item,question='How do adults plan household grocery purchases?',guide='other',category='Lifestyle')
        self.enterContext(patch.dict(os.environ,GITHUB_ACTIONS='true',GITHUB_RUN_ID='56789',
                                     STRICT_CATEGORY='false',EDITOR_MODE='AUTO'))
        self.enterContext(patch('auto82.rank',return_value=[]))
        self.enterContext(patch('evidence818.queue',side_effect=lambda *a,**kw: [] if kw.get('refills') else [self.item,other]))
        self.enterContext(patch('feasibility85.shortlist',side_effect=lambda items,memo,cat:[x for x in items if x['category']==cat]))
        def stock(items,prior,ready_questions):
            ready_questions.update(x['question'] for x in items)
            return {}
        self.enterContext(patch('evidence818.stock',side_effect=stock))
        self.enterContext(patch('research893.portfolio',side_effect=lambda items:[
            dict(i,research893={'sufficient':True}) for i in [self.item,other]]))
        self.enterContext(patch('targeted884.collect',return_value=rows))
        self.enterContext(patch('evidence818.enqueue',return_value=True))
        self.enterContext(patch('ready815.reserve',side_effect=[False,True]))
        self.enterContext(patch('photos.staged',[]))
        chosen,_,log=engine8.choose(self.fail,[],{})
        self.assertEqual(chosen,other['question'])
        self.assertEqual([row['sufficient'] for row in log],[False,True])
        self.assertTrue(c.photo_gap(first))
        self.assertFalse(c.photo_gap(chosen))

    def test_late_section_kill_then_restore(self):
        import sections811,writing811
        from response_guard import normalize
        plan=[dict(heading='Action',sources=list(range(i,i+4))) for i in range(0,16,4)]
        evidence=[dict(excerpt=chr(65+i)*20,url='https://example.edu/page') for i in range(16)]
        fields=writing811.slots(plan,evidence)
        root=Path('part')
        root.mkdir()
        calls=[]
        def write(prompt,stage):
            group=json.loads(prompt[prompt.index('{'):])['slots']
            calls.append(next(iter(group)))
            if len(calls)==2:
                raise KeyboardInterrupt()
            return normalize(json.dumps({k:'Imagine.' if k=='example' else v['excerpt']
                                      for k,v in group.items()}),'section811')
        args=write,root,fields,plan,'q','Title','rules'
        with self.assertRaises(KeyboardInterrupt):
            sections811.compose(*args)
        self.assertEqual(sections811.compose(*args).keys(),fields.keys())
        self.assertEqual(calls,['p0','p8','p8','p12'])

    def test_preapproved_files_reused_but_final_checks_still_required(self):
        q,rows=self.lease()
        self.enterContext(patch.object(ready,'RESERVED',[]))
        self.enterContext(patch.object(ready,'DENIED',set()))
        self.enterContext(patch.object(ready,'UNREVIEWED',[]))
        with patch('photo_test.review_batch',return_value={0,1,2}) as judge:
            self.assertTrue(ready.reserve(self.item,rows))
            self.assertTrue(ready.reserve(self.item,rows))
            judge.assert_called_once()
            b.atomic(Path('output/write.json'),dict(body='<p>Reviewed body</p>'))
            judge.return_value=set()
            self.assertFalse(ready.final_batch([(b'test','desk')],'Title'))
            self.assertEqual(judge.call_count,2)

    def test_inventory_priority_does_not_rescue_stalled_candidate(self):
        a=dict(question='A',category='Relationships',research893=dict(stalled=True))
        b1=dict(question='B',category='Hobbies',research893={})
        self.assertLess(c.stock_rank(b1,set(),{}),c.stock_rank(a,{'A'},{}))
        a['research893']={}
        self.assertLess(c.stock_rank(a,set(),{}),c.stock_rank(b1,set(),{}))

    def test_pinned_origin_rejects_drift_without_switching(self):
        import shutil
        q,rows=self.lease()
        b.reserve('outline89')
        resume82.record(q,'writing',rows,rules='rules')
        reason='HTTP 503 circuit open'
        queue87.enqueue(resume82.load(),'123',reason)
        b.atomic(Path('checkpoint/last-hold84.json'),dict(run=dict(run_id='123'),question=q,
            stage='writing',pause=dict(kind='server',next_stage='writing',reason=reason)))
        path=Path('checkpoint/targeted884')/b.identity(q)/'123-1.json'
        b.atomic(path,rows)
        shutil.copytree('checkpoint','source86')
        with patch.object(interrupted810,'_prepare_one',return_value=None) as prepare:
            with self.assertRaisesRegex(ServicePaused,'revalidation'):
                interrupted810.pinned([],'123')
            b.atomic(path,rows[:-1])
            with self.assertRaisesRegex(ServicePaused,'snapshot'):
                interrupted810.pinned([],'123')
            with self.assertRaisesRegex(ServicePaused,'origin'):
                interrupted810.pinned([],'124')
            prepare.assert_called_once()

    def test_legacy_metadata_must_match_exact_outline_before_visual_spend(self):
        q,rows=self.lease()
        b.bind(q,recovery=True)
        plan=[dict(sources=[0])]
        meta=dict(title='Study',overlap_url='https://example.edu/')
        expected=dict(meta,ignored_overlap_url=meta['overlap_url'],overlap_url='')
        root=Path('checkpoint/new89')/b.identity(q)/fingerprint([plan,rows,expected,'rules'])
        b.atomic(root/'outline.json',dict(plan=plan))
        b.atomic(root/'scope813.json',dict(sources=fingerprint(rows)))
        b.atomic(Path('source86')/('a'*64+'.json'),meta)
        with patch.dict(rt.POLICY,clear=True),patch.dict(os.environ,WRITING_RUN='123'):
            with self.assertRaisesRegex(ServicePaused,'indexed evidence'):
                rt.resume_outline(q,rows[::-1],'rules')
            with self.assertRaisesRegex(ServicePaused,'fingerprint'):
                rt.resume_outline(q,rows,'different policy')
            self.assertEqual(rt.resume_outline(q,rows,'rules'),(expected,plan))

    def test_stock_preserves_next_run_lifetime_budget_only(self):
        import targeted884 as t
        q,rows=self.lease()
        state=b.read()
        row=state['manuscripts'][b.identity(q)]
        row['total']=20
        b.save(state)
        with patch.dict(os.environ,RESEARCH_STOCK='true'):
            self.assertEqual(t.remaining(q,protect=True)[1],3)
            row['total']=23
            b.save(state)
            with self.assertRaises(b.QuotaStop):
                b.reserve('excerpts')
            self.assertEqual(b.read()['manuscripts'][b.identity(q)]['total'],23)
            self.assertTrue(e.enqueue(self.item,rows,[]))
            row['total']=26
            b.save(state)
            self.assertEqual(t.remaining(q)[1],0)
            self.assertFalse(e.enqueue(self.item,rows,[]))
            self.assertFalse(list(e.queue(['Personal Growth'],[])))
            self.assertEqual(sum(e.stock([self.item],[]).values()),0)
            self.assertEqual(b.read()['manuscripts'][b.identity(q)]['total'],26)

    def test_only_pinned_legacy_migration_once(self):
        q,rows=self.lease()
        b.reserve('outline89')
        state=dict(question=q,stage='writing',sources=resume82.signature(rows))
        detail=dict(question=q,stage='writing',run=dict(run_id='123'),
                    pause=dict(kind='server',next_stage='writing',reason='HTTP 503 circuit open'))
        queue87.enqueue(state,'123',detail['pause']['reason'])
        key=b.identity(q)
        b.atomic(queue87.ROOT/'server810'/key,dict(run='456',sources=state['sources']))
        last=dict(detail,run=dict(run_id='456'),pause=dict(reason='HOLD missing metadata or changed source order'))
        b.atomic(queue87.ROOT/'last-hold84.json',last)
        self.assertFalse(interrupted810.eligible(state,detail))
        self.assertTrue(interrupted810.eligible(state,detail,pinned=True))
        self.assertFalse(interrupted810.eligible(dict(state,sources='changed'),detail,pinned=True))
        b.atomic(queue87.ROOT/'legacy-recheck821'/key,dict(run='789'))
        self.assertFalse(interrupted810.eligible(state,detail,pinned=True))

    def test_pinned_writer_can_correct_new_slots_within_recovery_budget(self):
        from sections811 import fix_quantity
        q,rows=self.lease()
        b.bind(q,recovery=True)
        fields={'p1':dict(excerpt='Check soil moisture.'),'p2':dict(excerpt='Remove weeds.')}
        part={'p1':'Check every 15 minutes.','p2':'Remove weeds.'}
        correct=Mock(return_value={'p1':'Check soil moisture.'})
        with patch.dict(os.environ,WRITING_RUN='123'):
            fixed=fix_quantity(part,fields,q,1,correct,Path('.'),'first')
            self.assertEqual(fixed,dict(p1='Check soil moisture.',p2='Remove weeds.'))
            self.assertEqual(b.read()['manuscripts'][b.identity(q)]['rounds'],['quantity-first'])
            with self.assertRaises(ServicePaused):
                fix_quantity(part,fields,q,1,Mock(return_value={'p1':'Check every 30 minutes.'}),Path('.'),'first')
            state=b.read()
            state['manuscripts'][b.identity(q)]['recovery']=6
            b.save(state)
            with self.assertRaisesRegex(ServicePaused,'Recovery budget'):
                fix_quantity(part,fields,q,1,correct,Path('.'),'next')
            correct.assert_called_once()
