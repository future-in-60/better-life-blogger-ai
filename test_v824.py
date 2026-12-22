import json
import os
from pathlib import Path
from unittest.mock import patch,Mock
import unittest
import budget82 as b
import test_v87
import sections811 as sections
from resilience import ServicePaused

class Writing(unittest.TestCase):
    setUp=test_v87.Offline.setUp

    def write(self,answers):
        self.calls=[]
        def generate(prompt,stage):
            self.calls.append(prompt)
            return answers.pop(0)
        fields={'p0':dict(excerpt='Listen without judgement.',source_id=1,target_words=50),
                'p1':dict(excerpt='Respect their privacy.',source_id=2,target_words=50)}
        return sections.compose(generate,Path('.'),fields,[dict(sources=[1,2])],'topic','Title','')

    def test_second(self):
        b.bind('topic')
        result=self.write([dict(p0='Listen for 20 minutes.',p1='Respect their privacy.'),
                           dict(p0='Listen for 10 minutes.'),dict(p0='Listen without judgement.')])
        self.assertEqual(result,dict(p0='Listen without judgement.',p1='Respect their privacy.'))
        self.assertIn('unsupported_duration',self.calls[-1])
        self.assertNotIn('Respect their privacy.',self.calls[-1])

    def test_invalid_then_success(self):
        b.bind('topic')
        out=self.write([dict(p0='Ask three questions.',p1='Respect their privacy.'),[],
                        dict(p0='Listen without judgement.')])
        self.assertEqual(out['p0'],'Listen without judgement.')
        self.assertIn('invalid_patch_schema',self.calls[-1])

    def test_empty_then_success(self):
        b.bind('topic')
        self.write([dict(p0='Ask twice.',p1='Respect their privacy.'),dict(p0=' '),
                    dict(p0='Listen without judgement.')])
        self.assertIn('empty_patch',self.calls[-1])

    def test_still_unsafe(self):
        b.bind('topic')
        with self.assertRaisesRegex(ServicePaused,'scope_mismatch'):
            self.write([dict(p0='Ask twice.',p1='Respect their privacy.'),dict(p0='Ask twice.'),
                        dict(p0='Listening guarantees success.')])
        self.assertEqual(len(b.read()['manuscripts'][b.identity('topic')]['rounds']),2)
        self.assertFalse(list(Path('.').glob('section-*.json')))

    def test_no_slack(self):
        b.bind('topic')
        for field in ['total','run']:
            state=b.read()
            state['manuscripts'][b.identity('topic')]['total']=30 if field=='total' else 0
            state['runs']['10/1']=[21 if field=='run' else 0,0]
            b.save(state)
            with self.assertRaisesRegex(ServicePaused,'Recovery budget'):
                self.write([dict(p0='Ask twice.',p1='Respect their privacy.')])
            self.assertLessEqual(len(self.calls),1)

    def test_checkpoint(self):
        b.bind('topic')
        old=dict(p0='Ask twice.',p1='Respect their privacy.')
        from repair887 import preflight
        def check(*a,**kw):
            if len(self.calls)==2:
                raise ServicePaused('simulated stop')
            return preflight(*a,**kw)
        with patch('repair887.preflight',check),self.assertRaisesRegex(ServicePaused,'simulated stop'):
            self.write([old,dict(p0='Ask three questions.')])
        b.bind('topic',recovery=True)
        with patch.dict(os.environ,WRITING_RUN='123'):
            out=self.write([dict(p0='Listen without judgement.')])
        self.assertEqual(len(self.calls),1)
        self.assertEqual(out['p1'],old['p1'])
        self.assertIn('previous_response',self.calls[0])
        self.assertEqual(len(b.read()['manuscripts'][b.identity('topic')]['rounds']),2)

    def test_corruption(self):
        b.bind('topic')
        with self.assertRaises(IndexError):
            self.write([dict(p0='Ask twice.',p1='Respect their privacy.')])
        file=next(Path('.').glob('rejected-quantity-*'))
        file.write_text(json.dumps(dict(part={},digest='changed')))
        with self.assertRaisesRegex(ServicePaused,'digest mismatch'):
            self.write([])

    def test_wire_schema(self):
        from repair824 import decode,failures
        from response_guard import InvalidResponse
        prompt='{"slots":{"p0":{}}}'
        self.assertEqual(decode(prompt,'{"p0":"Listen.","detail_p0":"","use_p0":""}'),{'p0':'Listen.'})
        for raw in ('[]','null','{"p0":1}','{"p3":"wrong"}','not json'):
            with self.assertRaises(InvalidResponse):
                decode(prompt,raw)
        for obj,code in [({},'missing_patch_key'),({'p0':None},'invalid_patch_type'),
                         ({'p1':'Other'},'unexpected_patch_key')]:
            self.assertEqual(failures(obj,dict(p0=dict(excerpt='Listen.')))['p0'],code)

    def test_bounds(self):
        from repair824 import reason
        for text,source in [('Try 2.5 hours.','Try 2 hours.'),('Try two minutes.','Try three minutes.'),
             ('Use 30%.','Use 20%.'),('Wait 3 hours.','Wait 3 minutes.'),
             ('Age 15.','Age 16.'),('Try twice.','Try it.'),
             ('Wait 3 to 5 days.','Wait 3 to 4 days.'),('Try 60 minutes.','Try one hour.'),
             ('Wait at least 5 days.','Wait up to 5 days.'),('Ask three questions.','Ask a question.'),
             ('Teens wait 3 days.','Adults wait 3 days.'),('Wait 3 days after class.','Wait 3 days before class.')]:
            with self.subTest(text=text):
                self.assertTrue(reason(text,source))
        for text in ['First, listen.','Ask two questions.','Wait 2.5 hours.','Use 30%.']:
            self.assertIsNone(reason(text,text))

    def test_only_failed_slot_retried(self):
        b.bind('topic')
        self.write([dict(p0='Ask twice.',p1='Wait 15 minutes.'),
                    dict(p0='Listen without judgement.',p1='Wait 30 minutes.'),
                    dict(p1='Respect their privacy.')])
        self.assertNotIn('Listen without judgement.',self.calls[-1])

    def test_reject_invalid_response_inside_wire_path(self):
        from repair824 import decode
        b.bind('topic')
        attempts=[]
        def generate(prompt,stage):
            attempts.append(prompt)
            if len(attempts)==1:
                return dict(p0='Wait 30 minutes.',p1='Respect their privacy.')
            return decode(prompt,'{"p0":42}' if len(attempts)==2 else
                '{"p0":"Listen without judgement.","detail_p0":"","use_p0":""}')
        fields={'p0':dict(excerpt='Listen without judgement.',source_id=1,target_words=50),
                'p1':dict(excerpt='Respect their privacy.',source_id=2,target_words=50)}
        sections.compose(generate,Path('.'),fields,[dict(sources=[1,2])],'topic','Title','')
        self.assertIn('missing_patch_key',attempts[-1])
        self.assertEqual(len(attempts),3)

    def test_structural_numbers(self):
        b.bind('topic')
        result=self.write([dict(p0='Listen without judgement.',p1='Respect their privacy.')])
        self.assertEqual(len(self.calls),1)
        self.assertNotIn('1',result['p1'])
        # Structural citation IDs stay outside prose. Embedded numbers aren't trusted.
        from repair824 import reason
        self.assertIsNotNone(reason('Listen for 2 minutes [1].','Listen.'))


import test_v818
import ready815
import draft817
import queue87
import evidence818
import engine8


class Integration(unittest.TestCase):
    setUp=test_v818.Research.setUp
    verify=test_v818.Research.verify

    def approval(self,category='Personal Growth'):
        root=Path('exported')
        root.mkdir()
        b.atomic(root/'selection.json',dict(automatic=True,category=category,question=self.item['question']))
        b.atomic(root/'delivery.json',dict(title='Title',category=category))
        html='<article><h1>Title</h1><p>Content</p>'
        for i in range(3):
            name=f'{i:024x}.webp'
            import photos
            (root/name).write_bytes(photos.prechecked[str(i)])
            html+=f'<img src="{name}">'
        (root/'article.html').write_text(html+'</article>')
        row=dict(status='READY',digest=queue87.digest(root),kind='new',category=category,run='819',
                 question=self.item['question'])
        b.atomic(Path('approval.json'),row)
        b.atomic(queue87.APPROVALS,[row])
        self.enterContext(patch.dict(os.environ,GITHUB_RUN_ID='819',GITHUB_RUN_ATTEMPT='1',NEW_CATEGORY='Default'))
        self.enterContext(patch('main.google_token',return_value='mock'))
        self.http=self.enterContext(patch('requests.request'))
        return root,Path('approval.json')

    def test_full_default_category(self):
        rows=self.verify()
        self.assertTrue(evidence818.enqueue(self.item,rows,[]))
        with patch.dict(os.environ,GITHUB_ACTIONS='true',EDITOR_MODE='AUTO',STRICT_CATEGORY='true',
                        NEW_CATEGORY='Default',GITHUB_RUN_ID='819'),patch('feasibility85.shortlist',
                        side_effect=lambda items,memo,category:[self.item] if category==self.item['category'] else []), \
                patch('ready815.reserve',return_value=True):
            chosen,verified,attempts=engine8.choose(Mock(side_effect=AssertionError('unexpected model')),[],{})
        self.assertEqual((chosen,len(verified)),(self.item['question'],15))
        root,path=self.approval(attempts[-1]['category'])
        post=draft817.payload(root,self.item['category'])
        self.http.return_value.status_code=200
        self.http.return_value.json.side_effect=[dict(id='12'),dict(status='DRAFT',**post),dict(status='DRAFT',**post)]
        for _ in range(2):
            draft817.save(root,path)
        self.assertEqual([c.args[0] for c in self.http.call_args_list],['POST','GET','GET'])
        self.assertTrue(self.http.call_args_list[0].kwargs['params']['isDraft'])

    def test_unapproved_or_mismatched(self):
        root,path=self.approval()
        with patch.dict(os.environ,NEW_CATEGORY='Hobbies'),self.assertRaises(ValueError):
            draft817.save(root,path)
        (root/'article.html').write_text('changed')
        with self.assertRaises(ValueError):
            draft817.save(root,path)
        b.atomic(path,dict(status='HOLD'))
        with self.assertRaises(ValueError):
            draft817.save(root,path)
        self.http.assert_not_called()

    def test_wrong_auto_selection(self):
        root,path=self.approval()
        b.atomic(root/'selection.json',dict(automatic=True,category='Lifestyle'))
        row=dict(json.loads(path.read_text()),digest=queue87.digest(root))
        b.atomic(path,row)
        b.atomic(queue87.APPROVALS,[row])
        with self.assertRaisesRegex(ValueError,'AUTO selection'):
            draft817.save(root,path)
        self.http.assert_not_called()

    def test_photo_gap(self):
        import photos
        rows=self.verify()
        for name,obj in [('RESERVED',[]),('DENIED',set()),('UNREVIEWED',[])]:
            self.enterContext(patch.object(ready815,name,obj))
        self.enterContext(patch('photos.candidates',return_value=[]))
        leads=self.item['candidates85']
        self.item['candidates85']=leads[:3]
        with patch('photo_test.review_batch',return_value={0,1}) as judge:
            self.assertFalse(ready815.reserve(self.item,rows))
            denied=set(ready815.DENIED)
            self.assertEqual(len(denied),1)
            self.item['candidates85']=leads
            judge.return_value={0}
            self.assertTrue(ready815.reserve(self.item,rows))
            self.assertEqual(len(judge.call_args.args[0]),1)
            self.assertTrue(denied.isdisjoint(h for _,_,h in ready815.RESERVED))
            leads[0][1]['license']='changed'
            judge.return_value=set()
            ready815.reserve(self.item,rows)
            self.assertTrue(all(page['source']!='0' for _,page,_ in ready815.RESERVED))

    def test_changed_file_rechecked(self):
        import photos
        from PIL import Image
        import io
        rows=self.verify()
        for name,obj in [('RESERVED',[]),('DENIED',set()),('UNREVIEWED',[])]:
            self.enterContext(patch.object(ready815,name,obj))
        with patch('photos.candidates',return_value=[]),patch('photo_test.review_batch',return_value={0,1,2}) as judge:
            self.assertTrue(ready815.reserve(self.item,rows))
            data=io.BytesIO()
            Image.new('RGB',(800,500),(0,255,0)).save(data,'WEBP',lossless=True)
            photos.prechecked['0']=data.getvalue()
            judge.return_value=set()
            self.assertFalse(ready815.reserve(self.item,rows))
            self.assertEqual(len(judge.call_args.args[0]),1)

    def test_photo_focus(self):
        pages=[('talk',dict(title=title,source=title)) for title in ['People talking','Mother and teenage daughter talking']]
        self.assertEqual(next(ready815.photo_order(pages,'How can parents talk with teens?',[])),pages[1])

    def test_pinned_writing_from_hold(self):
        self.exercise_hold(False)

    def test_legacy_pinned_writing(self):
        self.exercise_hold(True)

    def exercise_hold(self,legacy):
        import shutil
        import interrupted810
        import runtime812
        import targeted884 as t
        import test_v884
        import resume82
        from checkpoint885 import fingerprint
        q=self.item['question']
        self.enterContext(patch.dict(os.environ,GITHUB_RUN_ID='123',GITHUB_RUN_ATTEMPT='1',
                                    GEMINI_MODEL=b.PRIMARY))
        self.enterContext(patch.dict(runtime812.POLICY,clear=True))
        self.enterContext(patch('photos.staged',[]))
        for name,obj in [('RESERVED',[]),('DENIED',set()),('UNREVIEWED',[])]:
            self.enterContext(patch.object(ready815,name,obj))
        for u,line in zip(self.pages,[
            'Study by preparing flash cards that connect each new term to a familiar example.',
            'Study with past exams to become familiar with the format of different assessment questions.',
            'Study by recording yourself explaining a technical topic and listening back for gaps.']):
            self.pages[u]+='\n'+line
        b.bind(q)
        rows=t.collect(q,self.pages,test_v884.Research.yes,[],reserve=True)
        self.assertEqual(len(rows),18)
        self.assertTrue(evidence818.enqueue(self.item,rows,[]))
        evidence818.claim(q)
        Path('editorial_prompt.txt').write_text('rules')
        rules=resume82.policy(self.item)
        resume82.record(q,'writing',rows,rules=rules)
        b.reserve('prose89')
        indexed=[dict(row,id=i) for i,row in enumerate(t.r.dedupe(rows))]
        import grounded89
        plan=[dict(heading=f'Study method {i}',sources=list(range(i,min(i+5,18)))) for i in range(0,18,5)]
        meta=dict(title='Study')
        root=Path('checkpoint/new89')/b.identity(q)/fingerprint([plan,indexed,meta,rules])
        def write(fn,restored=None):
            return grounded89.compose(fn,rules,dict(brief=q),indexed,meta,restored)
        def first(prompt,stage):
            slots=json.loads(prompt[prompt.index('{'):])['slots']
            if 'Scoped correction' in prompt:
                return dict(p0='Study for 88 days.')
            return {k:'Study for 99 days.' if k=='p0' else v['excerpt'] for k,v in slots.items()}
        from repair887 import preflight
        def stop(*a,**kw):
            if b.read()['manuscripts'][b.identity(q)]['rounds']:
                raise ServicePaused('stop after patch')
            return preflight(*a,**kw)
        with patch('grounded89.evidence_plan',return_value=plan),patch('repair887.preflight',stop),self.assertRaisesRegex(ServicePaused,'stop after patch'):
            write(first)
        reason='Correction HOLD unsupported_duration'
        if legacy:
            # Emulate a V8.23.4 cached transport success, missing the newer patch journal.
            from repair824 import legacy_prompt
            import resilience
            file=next(root.glob('patch824-*-1.json'))
            data=json.loads(file.read_text())['data']
            old=json.loads(next(root.glob('rejected-quantity-*.json')).read_text())['part']
            prompt=legacy_prompt(old,data['slots'],q,data['request']['violations'])
            resilience.cached('prose89',prompt,b.PRIMARY,lambda:data['response'])
            file.unlink()
            reason='Unsupported corrected quantity'
        queue87.enqueue(resume82.load(),'123',reason)
        detail=dict(question=q,stage='writing',run=dict(run_id='123'),
            pause=dict(kind='hold',operation='prose89',reason=reason,next_stage='writing'))
        b.atomic(Path('checkpoint/last-hold84.json'),detail)
        shutil.copytree('checkpoint','source86')
        self.assertFalse(interrupted810.eligible(resume82.load(),detail))
        with patch.dict(os.environ,WRITING_RUN='123',GITHUB_RUN_ID='124'),patch(
                'feasibility85.shortlist',return_value=[dict(self.item,intent=q)]),patch(
                'photo_test.review_batch',return_value={0,1,2}):
            file=Path('source86/pending-auto.json')
            original=json.loads(file.read_text())
            b.atomic(file,dict(original,saved=0))
            with self.assertRaises(ServicePaused):
                interrupted810.pinned([],'123')
            b.atomic(file,original)
            snapshot=Path('source86/targeted884')/b.identity(q)/'123-1.json'
            saved=snapshot.read_bytes()
            snapshot.write_bytes(b'{}')
            with self.assertRaisesRegex(ServicePaused,'snapshot'):
                interrupted810.pinned([],'123')
            snapshot.write_bytes(saved)
            found=interrupted810.pinned([],'123')
            self.assertEqual(found[:2],(q,rows))
            def answer(prompt,stage):
                slots=json.loads(prompt[prompt.index('{'):])['slots']
                return {k:v['excerpt'] for k,v in slots.items()}
            fn=Mock(side_effect=answer)
            draft=write(fn,restored=plan)
            self.assertEqual(len(draft['evidence_log']),18)
            self.assertEqual(fn.call_count,3)
            self.assertIn('previous_response',fn.call_args_list[0].args[0])
            self.assertEqual(draft['evidence_log'][0]['claim'],rows[0]['excerpt'])
