"""Isolated recovery fixtures. No external image or model calls."""
import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch,Mock

import budget82 as budget
import ready815 as ready
import test_v818
import test_v824
from resilience import ServicePaused


class Pinned(unittest.TestCase):
    setUp=test_v818.Research.setUp

    def test_missing_legacy_response_costs_no_visual_request(self):
        import interrupted810
        original=interrupted810.pinned
        visual=Mock(return_value={0,1,2})
        def run(*args):
            root=Path('source86')
            if json.loads((root/'pending-auto.json').read_text())['saved'] and (
                    root/'targeted884'/budget.identity(self.item['question'])/'123-1.json').stat().st_size>2:
                for file in root.glob('?'*64+'.json'):
                    file.unlink()
                with patch('photo_test.review_batch',visual):
                    return original(*args)
            return original(*args)
        with patch.object(interrupted810,'pinned',run),self.assertRaisesRegex(ServicePaused,'legacy_correction_cache_missing'):
            test_v824.Integration.exercise_hold(self,True)
        visual.assert_not_called()

    def test_pinned_nine_slots_reuses_two_and_excludes_thirteen(self):
        import photos
        import interrupted810
        import hashlib
        import io
        from PIL import Image
        import resume82
        original=interrupted810.pinned
        calls=[]
        def run(*args):
            root=Path('source86')
            q=self.item['question']
            key=budget.identity(q)
            snapshot=root/'targeted884'/key/'123-1.json'
            if not json.loads((root/'pending-auto.json').read_text())['saved'] or snapshot.stat().st_size<3:
                return original(*args)
            state=budget.read()
            row=state['manuscripts'][key]
            self.assertEqual(len(row['rounds']),1)
            row.update(total=17,recovery=3)
            budget.save(state)
            rows=json.loads(snapshot.read_text())['verified']
            leads=self.item['candidates85']
            for i in range(6,18):
                buf=io.BytesIO()
                Image.new('RGB',(800,500),(0,15*i,80)).save(buf,'WEBP',lossless=True)
                photos.prechecked[str(i)]=buf.getvalue()
                leads.append(('desk',dict(leads[0][1],source=str(i),url=str(i))))
            def digest(i):
                return hashlib.sha256(photos.prechecked[str(i)]).hexdigest()
            prior=[dict(query='desk',rights=leads[i][1],hash=digest(i)) for i in range(2)]
            rejected=[digest(i) for i in range(2,15)]
            import time
            budget.atomic(ready.ROOT/key/'visual.json',dict(question=q,model=budget.PRIMARY,
                signature=resume82.signature(rows),checked_at=time.time(),approved=prior,rejected=rejected))
            def judge(batch,title):
                self.assertEqual(ready.room(),9)
                self.assertEqual(ready.minimum('visual'),8)
                self.assertEqual(len(batch),3)
                self.assertFalse({hashlib.sha256(d).hexdigest() for d,_ in batch}&set(rejected))
                calls.append(len(batch))
                budget.reserve('visual')
                return {1}
            with patch('photos.candidates',return_value=[]),patch('photo_test.review_batch',judge):
                result=original(*args)
            self.assertEqual(ready.room(),8)
            self.assertEqual(len(ready.RESERVED),3)
            self.assertTrue(set(rejected)<=ready.DENIED)
            self.assertEqual(len(ready.DENIED),15)
            return result
        with patch.object(interrupted810,'pinned',run):
            test_v824.Integration.exercise_hold(self,True)
        self.assertEqual(calls,[3])


import supply8241 as supply


class Supply(unittest.TestCase):
    setUp=test_v818.Research.setUp
    verify=test_v818.Research.verify

    def setup_gap(self):
        self.rows=self.verify()
        for name,obj in [('RESERVED',[]),('DENIED',set()),('UNREVIEWED',[])]:
            self.enterContext(patch.object(ready,name,obj))
        self.leads=self.item['candidates85']
        self.item['candidates85']=self.leads[:2]
        with patch('photos.candidates',return_value=[]),patch('photo_test.review_batch',return_value={0,1}):
            self.assertFalse(ready.reserve(self.item,self.rows))
        budget.bind(self.item['question'],recovery=True)
        token=supply.PLAN.set(8)
        self.addCleanup(supply.PLAN.reset,token)
        self.enterContext(patch('ready815.room',return_value=9))
        self.enterContext(patch.dict(os.environ,GITHUB_STEP_SUMMARY='summary'))
        self.model=Mock(side_effect=AssertionError('no model query generation'))

    def test_alternate(self):
        self.setup_gap()
        def search(q):
            self.assertNotIn(q,self.item['photos85'])
            return [dict(p,title=q) for _,p in self.leads[2:5]]
        with patch('photos.candidates',side_effect=search) as find,patch(
                'photo_test.review_batch',return_value={2}) as judge:
            self.assertTrue(ready.reserve(self.item,self.rows,self.model))
        self.assertLessEqual(find.call_count,6)
        self.assertEqual(len(judge.call_args.args[0]),3)
        self.assertEqual(len(ready.RESERVED),3)
        self.assertIn('"reused": 2',Path('summary').read_text())
        self.model.assert_not_called()

    def test_empty_alternate(self):
        self.setup_gap()
        with patch('photos.candidates',return_value=[]) as search,patch('photo_test.review_batch') as judge:
            with self.assertRaisesRegex(ServicePaused,'photo_supply_insufficient'):
                ready.reserve(self.item,self.rows,self.model)
        judge.assert_not_called()
        self.assertLessEqual(search.call_count,6)

    def test_rejected(self):
        self.setup_gap()
        self.item['candidates85']=self.leads
        with patch('photos.candidates',return_value=[]),patch('photo_test.review_batch',return_value=set()):
            with self.assertRaisesRegex(ServicePaused,'photo_visual_rejected'):
                ready.reserve(self.item,self.rows,self.model)
        self.assertEqual(len(ready.DENIED),4)

    def test_no_spare(self):
        self.setup_gap()
        self.item['candidates85']=self.leads
        with patch('ready815.room',return_value=8),patch('photo_test.review_batch') as judge:
            with self.assertRaisesRegex(ServicePaused,'photo_budget_insufficient'):
                ready.reserve(self.item,self.rows,self.model)
        judge.assert_not_called()

    def test_exclusions(self):
        from test_photos import Photos
        self.setup_gap()
        invalid=Photos().page()
        invalid['imageinfo'][0]['extmetadata'].pop('Artist')
        self.item['candidates85']+= [('test',invalid),('test',Photos().page('https://invalid.test'))]
        with patch('photos.metadata',side_effect=lambda p:p if 'source' in p else __import__('photos').inspect_metadata(p)[0]),patch(
                'photos.candidates',return_value=[]),self.assertRaisesRegex(ServicePaused,'photo_license_invalid'):
            ready.reserve(self.item,self.rows)
        line=Path('summary').read_text()
        self.assertIn('"author": 1',line)
        self.assertIn('"license": 1',line)

    def test_topics(self):
        for question,excerpt in [
                ('How can parents talk with teenagers?','Parents listen to teenagers at home.'),
                ('How can beginners start cycling?','Check cycling equipment before riding.'),
                ('How should households store food?','Store food in clean containers.'),
                ('How can students prepare for exams?','Students prepare study notes in advance.')]:
            terms=supply.terms(question,[dict(excerpt=excerpt)],['store food'],['wrong_subject'])
            self.assertTrue(terms)
            self.assertNotIn('store food',terms)
            self.assertEqual(len(terms),len(set(terms)))

    def test_batch_comparison(self):
        verdicts=[False,False,True,False,False,False]
        def compare(sizes):
            n=calls=0
            for size in sizes:
                calls+=1
                passed=any(verdicts[n:n+size])
                n+=len(verdicts[n:n+size])
                if passed:
                    break
            return calls,n,passed,4096*(calls+n),9-calls
        self.assertEqual(compare([1,5]),(2,6,True,32768,7))
        self.assertEqual(compare([3,3]),(1,3,True,16384,8))
        self.assertEqual(compare([supply.batch_size(1,True,1)]),(1,6,True,28672,8))
        self.assertEqual(supply.batch_size(1,True,2),3)
        self.assertEqual(supply.batch_size(1,False,2),5)
        self.assertEqual([sum(supply.required(i).values()) for i in (1,2,3)],[6,7,8])

    def test_retry_keeps_protected_calls(self):
        import runtime812 as rt
        from test_v812 import Failure
        from contextlib import ExitStack
        token=supply.PLAN.set(8)
        self.addCleanup(supply.PLAN.reset,token)
        send=Mock(side_effect=Failure(503))
        with ExitStack() as stack:
            stack.enter_context(patch.dict(rt.POLICY,free_primary=True,clear=True))
            stack.enter_context(patch.object(budget,'check',return_value=dict(days={})))
            stack.enter_context(patch.object(budget,'pause_model'))
            stack.enter_context(patch.object(ready,'room',return_value=8))
            with self.assertRaises(budget.QuotaStop):
                ready.protect_writing(lambda:rt.dispatch('visual',send,Mock()))()
        send.assert_called_once()

    def test_budget_intersection(self):
        q='test'
        budget.bind(q)
        budget.bind(q,recovery=True)
        with patch.dict(os.environ,GITHUB_RUN_ID='456',GITHUB_RUN_ATTEMPT='1',GEMINI_DAILY_CAP='400'):
            for total,recovery,day,run,left in [(17,3,46,0,9),(32,3,0,0,0),(17,12,0,0,0),
                                               (17,3,399,0,1),(17,3,0,21,1)]:
                state=dict(manuscripts={budget.identity(q):dict(total=total,recovery=recovery)},
                           stages=dict(visual=day),runs={'456/1':[run,0]})
                with patch.object(budget,'read',return_value=state):
                    self.assertEqual(ready.room(),left)

    def test_no_draft_with_two_images(self):
        import draft817
        from unittest.mock import Mock
        root=Path('out')
        budget.atomic(root/'selection.json',dict(category='Hobbies',automatic=True))
        budget.atomic(root/'delivery.json',dict(category='Hobbies',title='Test'))
        (root/'article.html').write_text('<article><h1>Test</h1><img><img></article>')
        with patch('draft817.receipt',return_value=dict(kind='new',category='Hobbies')),patch.dict(
                os.environ,NEW_CATEGORY='Default',GITHUB_RUN_ATTEMPT='1'),patch('requests.request') as http:
            with self.assertRaisesRegex(ValueError,'Incomplete images'):
                draft817.save(root,None)
            http.assert_not_called()
