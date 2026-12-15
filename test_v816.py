import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

import hybrid816 as h
import ready815
import targeted884
import topic814
from evaluate816 import history, stats


class Hybrid(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir,os.getcwd())
        os.chdir(tmp.name)

    def test_preserve_history_split(self):
        rows=history()
        self.assertEqual(len(set(r['run'] for r in rows)),53)
        self.assertEqual(sum(r['recovery'] for r in rows),4)
        self.assertEqual([stats(v)['approved'] for v in ('813','814','815')],[11,6,2])

    def test_stopped_plant_pool_needs_distinct_supply(self):
        row=next(r for r in history() if r['run']=='49550346514')
        count=row['coverage'][0]['verified']
        self.assertEqual(count,11)
        q='How should a gardener prepare soil?'
        h.park(q,dict(supply_hashes=[h.fingerprint('used')]))
        lines=[dict(excerpt=s) for s in [' USED ','new A','new B','new C','new C']]
        self.assertFalse(h.fresh_supply(q,lines,count,{},False))
        self.assertTrue(h.fresh_supply(q,lines+[dict(excerpt='new D')],count,{},False))
        self.assertTrue(h.fresh_supply(q,[],count,{'1':'pending'},False))
        self.assertTrue(h.fresh_supply(q,[],count,{},True))

    def test_terminal_with_thirteen_cannot_be_reopened_by_hint(self):
        q='How should a beginner prepare canvas?'
        row=dict(state='EXHAUSTED',verified=13,orgs=3,task=dict(question=q))
        with patch('targeted884.priorities',return_value={q}):
            topic814.refill({},dict(key=row),[])
        self.assertEqual(row['state'],'EXHAUSTED')

    def test_source_terms_preserve_question(self):
        q='How can readers organize a community library?'
        text='Organize the community library by placing each book on a shelf within easy reach.'
        task=dict(question=q,guide='auto00',terms85=['books','shelves','reading'])
        with patch('topic814.tasks',return_value=[task]):
            self.assertTrue(targeted884.ranked(q,{'https://example.edu/page':text},[],set()))

    def test_completed_supply_outranks_screen_depth(self):
        a=dict(verified=15,institutions=3,sufficient=True)
        b=dict(verified=13,institutions=5,direct_orgs=5,pending=30)
        self.assertGreater(h.priority(a),h.priority(b))

    def test_retry_charge_includes_every_attempt(self):
        self.assertLessEqual(targeted884.candidate_slots(6,4,1,(10,2)),0)

    def test_overrun_is_not_initial_success(self):
        from writing811 import first_pass
        for run in ['49531782825','49534153981']:
            n=next(r['initial'] for r in history() if r['run']==run)
            result=first_pass(dict(body='<p>'+'word '*n+'</p>',evidence_log=[]),{},0)
            self.assertFalse(result['in_range'])

    def test_overlap_held_question(self):
        prior=[dict(question='How can people explain their skills in a cover letter?',stage='HOLD')]
        self.assertTrue(topic814.related('How can applicants show experience in cover letters and resumes?',prior))

    def test_failed_refill_same_pages_no_second_charge(self):
        memo={f'https://school{i}.edu/brush':f'Choose a watercolor brush with long bristles to lay an even wash on paper {i}.\nCheck the brush for loose hairs before applying any paint to the surface {i}.' for i in range(3)}
        pages=[(u,[u,'brush',['brush'],10]) for u in memo]
        with patch.dict(os.environ,GITHUB_ACTIONS='true',GITHUB_RUN_ID='one'),patch('topic814.briefs',return_value=pages),patch('targeted884.remaining',return_value=(0,12)),patch('budget82.bind'):
            with patch('builtins.print'):
                from unittest.mock import Mock
                send=Mock(return_value=dict(ideas=[]))
                self.assertFalse(topic814.proposals(send,memo,{},[],set()))
                os.environ['GITHUB_RUN_ID']='two'
                self.assertFalse(topic814.proposals(send,memo,{},[],set()))
                send.assert_called_once()

    def test_two_visual_plus_three_deferred_rechecked_together(self):
        import photos
        raw={}
        options=[]
        for i in range(9):
            out=io.BytesIO()
            Image.new('RGB',(800,500),(i*25,10,30)).save(out,'WEBP',lossless=True)
            raw[str(i)]=out.getvalue()
            options.append(('scene'+str(i%3),dict(source=str(i),url=str(i),title='frame '+str(i))))
        rows=[dict(url=f'https://a{i}.edu/guide',excerpt=' '.join([chr(i+97)*9]*16)) for i in range(15)]
        item=dict(question='topic',candidates85=options,live85={r['url']:r['excerpt'] for r in rows})
        with patch('photos.prechecked',{}), patch('photos.metadata',side_effect=lambda m:m),patch('photos.download',side_effect=lambda m:raw[m['url']]),patch('photos.relevant',return_value=True),patch('ready815.room',return_value=12),patch('photo_test.review_batch',return_value={0,1}) as judge,patch.object(ready815,'RESERVED',[]),patch.object(ready815,'UNREVIEWED',[]),patch.object(ready815,'DENIED',set()),patch.object(photos,'staged',options),patch('photos.candidates',return_value=[]):
            self.assertTrue(ready815.reserve(item,rows))
            self.assertEqual((len(ready815.RESERVED),len(ready815.UNREVIEWED)),(2,3))
            judge.assert_called_once()
            Path('output').mkdir(exist_ok=True)
            Path('output/write.json').write_text(json.dumps(dict(body='<p>actual text</p>')))
            judge.return_value=set()
            with patch('photos.inspect_metadata',side_effect=lambda p:(p,None)):
                _,count=photos.add_photos('<h2>Reader</h2>','title','preview',verifier=lambda *_:True)
            self.assertEqual(count,0)
            self.assertEqual(len(judge.call_args.args[0]),5)
            self.assertIn('actual text',judge.call_args.args[1])

    def test_manuscript_reserve_is_not_taken_from_research_cap(self):
        import budget82
        q='A partly researched question'
        state=dict(stages={},manuscripts={budget82.identity(q):dict(total=20)})
        with patch('budget82.read',return_value=state):
            self.assertEqual(targeted884.remaining(q,protect=True)[1],3)
            self.assertEqual(targeted884.remaining('Fresh',protect=True)[1],12)

    def test_same_link_count_and_unfetched_tail(self):
        seen=[topic814.identity('https://first.edu/info')]
        pages=['https://first.edu/info','https://new.edu/info']
        self.assertEqual(topic814.untried(pages,seen),pages[1:])
        self.assertEqual(topic814.untried(pages,len(pages)),pages)

    def test_pending_screen_reaches_live_checks_before_category_cut(self):
        from budget82 import atomic, identity
        q='A temporarily interrupted question'
        pending=dict(task=dict(question=q),state='TEMPORARY',checks=9,verified=0)
        other=[dict(task=dict(question=str(n)),state='DISCOVERED') for n in range(4)]
        path=targeted884.ROOT/identity(q)/'current.json'
        for name in ('foreign',q):
            atomic(path,dict(question=name,pending={str(i):['url','text'] for i in range(21)}))
            chosen=sorted(other+[pending],key=topic814.intake_order)[:4]
            self.assertEqual(pending in chosen,name==q)
        self.assertEqual(pending['verified'],0)
