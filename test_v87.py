import io
import json
import os
import tempfile
import unittest
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock,patch

from PIL import Image
import budget82 as budget
import engine8
import feasibility85
import photos
import pipeline84
import queue87
import resume82
from editorial86 import map_claims
from integrity87 import protect
from resilience import ServicePaused


class Offline(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir,os.getcwd())
        os.chdir(tmp.name)
        env=patch.dict(os.environ,EDITOR_MODE='AUTO',NEW_CATEGORY='Default',RESUME_REVIEW='false',
                       GITHUB_RUN_ID='10',GITHUB_RUN_ATTEMPT='1',DELIVERY='preview',
                       GEMINI_DAILY_CAP='400',GEMINI_RPM_CAP='10')
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(budget._article.reset,budget._article.set(None))
        self.clock=1700000000.
        def sleep(seconds):
            self.clock+=seconds
        for p in (patch('budget82.time.time',lambda:self.clock),patch('budget82.time.sleep',sleep),
                  patch('photos.prechecked',{}),patch('photos.staged',[])):
            p.start()
            self.addCleanup(p.stop)

    def row(self):
        return budget.read()['manuscripts'][budget.identity('test')]

    def test_recovery_total_attempts_midnight_and_run_switch(self):
        budget.bind('Test')
        for i in range(20):
            budget.reserve('body')
        state=budget.read()
        self.assertGreaterEqual(min(b-a for a,b in zip(state['starts'],state['starts'][1:])),6.01)
        os.environ['GITHUB_RUN_ID']='11'
        budget.bind(' test  ',True)
        with self.assertRaises(ValueError):
            budget.invoke('visual',Mock(side_effect=ValueError()))
        self.clock+=86400
        for i in range(11):
            budget.reserve('visual')
        self.assertEqual(self.row()['total'],32)
        self.assertEqual(self.row()['recovery'],12)
        self.assertEqual(budget.read()['run_calls'],12)
        with self.assertRaises(budget.QuotaStop):
            budget.invoke('visual',self.fail)
        budget.bind('test')
        with self.assertRaises(budget.QuotaStop):
            budget.reserve('body')
        budget.bind('another')
        os.environ['GITHUB_RUN_ID']='10'
        budget.reserve('body')
        budget.reserve('body')
        with self.assertRaisesRegex(budget.QuotaStop,'per-run'):
            budget.reserve('body')

    def test_parallel_recovery_reservations(self):
        budget.bind('test')
        def reserve(_):
            budget.bind('test',True)
            try:
                budget.reserve('body')
                return 1
            except budget.QuotaStop:
                return 0
        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(sum(pool.map(reserve,range(18))),12)
        self.assertEqual(self.row()['total'],12)
        self.assertEqual(self.row()['recovery'],12)

    def test_unknown_history_and_revision_limit(self):
        with self.assertRaises(budget.QuotaStop):
            budget.bind('legacy',True)
        budget.bind('test')
        budget.revision('new-1')
        budget.revision('new-1')
        self.clock+=86400
        budget.bind('test',True)
        budget.revision('resume-1')
        with self.assertRaises(budget.QuotaStop):
            budget.revision('resume-2')

    def test_default_archives_without_overwriting(self):
        resume82.record('held draft','review',draft={'body':'keep'})
        data=resume82.FILE.read_bytes()
        start=pipeline84.begin()
        self.assertFalse(start['pending'])
        self.assertEqual(Path('checkpoint/held/10-1/pending-auto.json').read_bytes(),data)
        self.assertIn('held draft',queue87.blocked())
        self.assertIn('How can a beginner choose a day hike and pack for a first trip on the trail?',queue87.blocked())

    def test_category_window(self):
        rows=[dict(kind='recovery',category='Relationships')]*12
        for i in range(12):
            rows.append(dict(kind='new',category=queue87.order(rows)[0]))
        self.assertEqual(Counter(r['category'] for r in rows[-12:]),dict.fromkeys(queue87.CATEGORIES,3))
        rows.append(dict(kind='new',category='Lifestyle'))
        self.assertEqual(queue87.order(rows)[0],'Relationships')

    def test_hiking_regression(self):
        rows=[dict(url=f'https://a{i}.edu/p',excerpt=(chr(97+i)+' ')*18) for i in range(16)]
        def draft(words,count):
            return dict(body='<p>'+'word '*(words-count)+''.join(
                f'<a href="{r["url"]}">link</a> ' for r in rows[:count])+'</p>',
                evidence_log=[dict(r,block=0,claim='test') for r in rows[:count]])
        before=draft(764,16)
        original=json.dumps(before)
        with self.assertRaisesRegex(ServicePaused,'764, 16, 16.*540, 2, 2'):
            protect(before,draft(540,2),rows)
        with self.assertRaisesRegex(ServicePaused,'lost evidence'):
            protect(before,draft(810,2),rows)
        self.assertEqual(json.dumps(before),original)
        wrong=dict(body='<p>other</p>'*4+'<p><a href="https://a5.edu/p">trail</a></p>')
        audit=Mock(return_value=dict(claims=[dict(block=4,source=6,claim='trail')]))
        with self.assertRaisesRegex(ServicePaused,'Claim link mismatch block 4 source 6'):
            map_claims(audit,wrong,rows)

    def test_photos_files_licenses_and_duplicates(self):
        from test_photos import Photos
        def candidate(i):
            p=Photos().page()
            info=p['imageinfo'][0]
            info['descriptionurl']+=str(i)
            info['url']+=str(i)
            return 'garden',p
        candidates=[candidate(i) for i in range(6)]
        def webp(color):
            buf=io.BytesIO()
            Image.new('RGB',(800,450),color).save(buf,'WEBP')
            return buf.getvalue()
        red,green,blue=map(webp,('red','green','blue'))
        with patch('photos.download',side_effect=[red,green,green,b'bad',red,green]):
            self.assertEqual(len(feasibility85.usable(candidates)),2)
        candidates[0][1]['imageinfo'][0]['extmetadata'].pop('Artist')
        candidates[1][1]['imageinfo'][0]['extmetadata'].pop('LicenseUrl')
        with patch('photos.download',side_effect=[blue,green,red]) as download:
            self.assertEqual(len(feasibility85.usable(candidates)),3)
            self.assertEqual(download.call_count,3)

    def test_insufficient_files_exclude_topic(self):
        item=dict(category='Hobbies',guide='test',question='Why?',photos85=['garden','plants'])
        found=[(str(i%2),{}) for i in range(6)]
        with patch('feasibility85.collect'),patch('feasibility85.screen',return_value=(
                {},dict(hosts=3,potential=16))),patch('feasibility85.pictures',return_value=found),\
                patch('feasibility85.usable',return_value=found[:2]):
            self.assertEqual(feasibility85.shortlist([item],{},'Hobbies'),[])

    def test_fallback_and_insufficient_research(self):
        rows=[dict(url=f'https://a{i}.edu/p',excerpt='Personal hobbies '+(chr(97+i)+' ')*18) for i in range(15)]
        pages={r['url']:r['excerpt'] for r in rows}
        seen=[]
        def shortlist(items,memo,category):
            seen.append(category)
            if category in ('Relationships','Lifestyle'):
                return []
            return [dict(question=category,category=category,live85=pages,candidates85=[('q',{})]*6,usable=3)]
        with patch('feasibility85.shortlist',side_effect=shortlist),patch('engine8.old.persist'),\
                patch('targeted884.collect',side_effect=[rows[:14],rows]):
            q,_,attempts=engine8.choose(self.fail,[],{})
        self.assertEqual(q,'Hobbies')
        self.assertEqual(seen,['Relationships','Personal Growth','Hobbies','Lifestyle'])
        self.assertFalse(attempts[0]['sufficient'])
        self.assertTrue(attempts[1]['preflight'])
        self.assertIn('Personal Growth',queue87.blocked())

    def test_approval_requires_digest_and_inspection(self):
        root=Path('exported')
        for name,value in [('selection',dict(question='Question')),('delivery',dict(status='PREVIEW READY')),
                           ('run-info',dict(run_id='10'))]:
            budget.atomic(root/(name+'.json'),value)
        queue87.stage(root)
        self.assertEqual(json.loads((root/'delivery.json').read_text())['status'],'HOLD')
        with self.assertRaises(ServicePaused):
            queue87.approve(root,'wrong')
        digest=queue87.digest(root)
        with patch('pipeline84.inspect_result',side_effect=ValueError):
            with self.assertRaises(ValueError):
                queue87.approve(root,digest)
        self.assertFalse(queue87.approvals())
        with patch('pipeline84.inspect_result',return_value=dict(kind='new',category='Hobbies',title='Test')):
            queue87.approve(root,digest)
            queue87.approve(root,digest)
        self.assertEqual(len(queue87.approvals()),1)

    def test_auto_to_inspect_offline(self):
        self.run_new_preview(False)

    def test_new_preview_rejected_block_to_receipt(self):
        self.run_new_preview(True)

    def run_new_preview(self,repair):
        """Exercise real selection, HTML, image file checks and approval with fake providers."""
        import main
        from test_photos import Photos
        from contextlib import ExitStack
        for name in ('brief.txt','editorial_prompt.txt','editorial.json','evidence.json'):
            Path(name).write_bytes(Path(__file__).with_name(name).read_bytes())
        q='How can friends make plans together?'
        resume82.record('old manuscript','review',draft=dict(body='do not change'))
        item=dict(category='Relationships',guide='friends',question=q,photos85=['garden','plants'])
        rows=[dict(url=f'https://a{i}.edu/p',excerpt='Friends '+(chr(97+i)*4+' ')*18) for i in range(15)]
        pages={r['url']:r['excerpt'] for r in rows}
        def candidates(query,*args):
            for i in range(3):
                p=Photos().page()
                p['title']=f'File:Garden plants {query} {i}.jpg'
                info=p['imageinfo'][0]
                info['descriptionurl']+=query+str(i)
                info['url']+=query+str(i)
                yield p
        def image(meta):
            buf=io.BytesIO()
            Image.new('RGB',(800,450),['red','blue','green'][int(meta['url'][-1])]).save(buf,'WEBP')
            return buf.getvalue()
        ready=dict(status='READY FOR REVIEW',blockers=[],rejected=[])
        calls=Counter()
        def fake(prompt,stage):
            calls[stage]+=1
            budget.atomic(Path('output/model-calls.json'),calls)
            if stage=='metadata':
                return dict(ready,title='Planning together',description='test',category='Relationships')
            if stage=='outline89':
                return dict(sections=[dict(heading=h,sources=list(range(i,i+5)))
                                     for i,h in zip((0,5,10),('What matters?','Who decides?','When to meet?'))])
            if stage=='prose89':
                slots=json.loads(prompt[prompt.index('{'):])['slots']
                return {key:('Imagine choosing a place to meet your friend.' if key=='example'
                             else (chr(97+int(key[1:]))*4+' ')*54) for key in slots}
            if stage=='claim_audit':
                payload=json.loads(prompt[prompt.index('{'):])
                claims=[dict(block=int(i),source=k,claim='test') for i,row in payload['blocks'].items()
                        for k in row['allowed_sources']]
                return dict(ready,claims=claims)
            if stage=='block_review':
                if repair and calls[stage]==1:
                    return dict(status='NEEDS REVISION',blockers=['Unclear block 4'],rejected=[4])
                return ready
            if stage=='repair_choices':
                return {'4':['3']}
            if stage=='repair_prose':
                return {'b4_s3':'A clearer explanation. '+('dddd '*52)}
            if stage=='repair_support':
                return dict(excerpts=['b4_s3'])
            if stage=='photo_plan':
                return dict(photos=[])
            self.fail(stage)
        with ExitStack() as stack:
            stack.enter_context(patch.dict(os.environ,GOOGLE_CLIENT_ID='fake',GOOGLE_CLIENT_SECRET='fake',
                                           GOOGLE_REFRESH_TOKEN='fake'))
            for name,value in {'main.request':Mock(return_value=Mock(json=lambda:dict(access_token='fake'))),
                'main.collect':lambda *_:{},'main.fetch':lambda *_:'','main.generate':fake,
                'auto82.rank':lambda *_:[item],
                'feasibility85.collect':lambda *_:pages,
                'feasibility85.screen':lambda *_:(pages,dict(hosts=15,potential=15,coverage={})),
                'targeted884.collect':lambda *_:rows,'photos.candidates':candidates,
                'photos.download':image,'photo_test.visual_verify':lambda *_:True}.items():
                stack.enter_context(patch(name,value))
            main.main()
        root=Path('output')
        if repair:
            self.assertEqual(calls['claim_audit'],2)
            self.assertEqual(calls['block_review'],2)
            self.assertEqual(calls['repair_prose'],1)
            self.assertIn('A clearer explanation.',(root/'article.html').read_text())
        self.assertEqual(json.loads((root/'bindings89.json').read_text())['sources']['4'],[3])
        self.assertEqual(json.loads((root/'delivery.json').read_text())['status'],'HOLD')
        self.assertFalse(queue87.approvals())
        self.assertEqual(pipeline84.inspect_result(root)['kind'],'new')
        self.assertFalse(queue87.approvals())
        queue87.approve(root,queue87.digest(root))
        self.assertEqual(queue87.approvals()[0]['question'],q)
        from audit88 import snapshot, receipt
        self.assertEqual(snapshot()['history'],['Relationships'])
        self.assertEqual(receipt(root,Path('verdict/approval.json'))['kind'],'new')
        (root/'article.html').write_text('tampered')
        with self.assertRaises(ValueError):
            receipt(root,Path('verdict/approval.json'))
        self.assertIn('old manuscript',queue87.blocked())

    def test_default_rejects_all_three_duplicate_sources(self):
        previous=['How can beginners plan a weekend walk?',
                  'How to improve public speaking skills?',
                  'What should I check in a rental agreement?']
        resume82.record(previous[2],'writing')
        queue87.enqueue(dict(question=previous[1],stage='review'),'9','HOLD')
        candidates=[dict(question=q,category='Hobbies') for q in previous]
        def screen(items,*_):
            self.assertEqual(items,[])
            return []
        with patch('auto82.rank',return_value=candidates),patch('feasibility85.shortlist',side_effect=screen):
            q,_,_=engine8.choose(self.fail,[dict(question=previous[0])],{})
        self.assertFalse(q)

    def test_cap_does_not_charge_cache_hits(self):
        from resilience import cached
        budget.bind('test')
        def reserve():
            return budget.invoke('body',lambda:dict(status='READY FOR REVIEW'))
        for _ in range(2):
            cached('body','same question','fixture',reserve)
        self.assertEqual(self.row()['total'],1)

    def test_missing_context_and_global_daily_cap(self):
        with patch.dict(os.environ,REQUIRE_ARTICLE_LEDGER='1',GEMINI_DAILY_CAP='999'):
            with self.assertRaisesRegex(budget.QuotaStop,'context'):
                budget.invoke('body',self.fail)
            budget.bind('test')
            state=budget.read()
            state['stages']={'body':399}
            budget.save(state)
            budget.reserve('body')
            with self.assertRaisesRegex(budget.QuotaStop,'daily'):
                budget.invoke('visual',self.fail)
            self.assertEqual(self.row()['total'],1)
