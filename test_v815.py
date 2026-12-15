import unittest
from unittest.mock import patch
import checkpoint86 as cp

class Recovery(unittest.TestCase):
    def test_no_photo_artifact_only_for_proven_stop(self):
        pause=dict(operation='photo_plan',next_stage='photos',reason='per-run request limit')
        with patch('pathlib.Path.exists',return_value=False):
            self.assertTrue(cp.before_search(cp.BREATH,lambda _:pause))
            self.assertFalse(cp.before_search(cp.TODDLER,lambda _:pause))
            self.assertFalse(cp.before_search(cp.BREATH,lambda _:dict(pause,operation='visual')))
        with patch('pathlib.Path.exists',return_value=True):
            self.assertFalse(cp.before_search(cp.BREATH,lambda _:pause))

import ready815 as ready
import tempfile
from pathlib import Path
from PIL import Image
import io

class Preflight(unittest.TestCase):
    def test_distinct_institutions_before_proposal(self):
        urls=[f'https://a{i}.edu/guide' for i in range(3)]
        pages=[(url,[]) for url in urls]
        memo={u:'\n'.join(f'Check the brush on paper when starting a painting with a different color number {i}.' for i in range(2)) for u in urls}
        self.assertFalse(ready.passages(pages,memo,{'brush':[0,1]}))
        self.assertIn('brush',ready.passages(pages,memo,{'brush':[0,1,2]}))

    def test_preflight_does_not_use_unverified_evidence(self):
        with patch('photo_test.review_batch') as judge:
            self.assertFalse(ready.reserve(dict(question='q'),[]))
            judge.assert_not_called()

    def test_picture_gate_and_hash_dedupe(self):
        images=[]
        for i in range(3):
            out=io.BytesIO()
            Image.new('RGB',(800,550),(i*100,0,0)).save(out,'WEBP')
            images.append(out.getvalue())
        rows=[dict(url=f'https://a{i}.edu/guide',excerpt=' '.join([chr(i+97)*9]*16)) for i in range(15)]
        candidates=[('query',dict(source=str(i),url=str(i))) for i in range(4)]
        item=dict(question='topic',candidates85=candidates,live85={r['url']:r['excerpt'] for r in rows})
        with tempfile.TemporaryDirectory() as d,patch.object(ready,'ROOT',Path(d)),patch('photos.prechecked',{}),patch('photos.metadata',side_effect=lambda m:m),patch('photos.download',side_effect=lambda m:images[int(m['url'])%3]),patch('photos.relevant',return_value=True),patch('ready815.room',return_value=12),patch('photo_test.review_batch',return_value={0,1}) as judge:
            self.assertFalse(ready.reserve(item,rows))
            self.assertEqual(len(judge.call_args.args[0]),3)
            self.assertFalse(ready.RESERVED)
            ready.DENIED.clear()

    def test_protected_tail(self):
        self.assertGreater(ready.minimum('source_check'),ready.minimum('metadata'))
        self.assertGreater(ready.minimum('prose89'),ready.minimum('block_review'))

    def test_insufficient_photo_supply_parks_without_reset(self):
        with tempfile.TemporaryDirectory() as d,patch.object(ready,'ROOT',Path(d)):
            for run in ['one','one','two']:
                with patch.dict('os.environ',GITHUB_RUN_ID=run):
                    ready.note('question','HOLD',reason='photo supply')
                    self.assertEqual(ready.exhausted('question'),run=='two')

    def test_oversize_isolated_repair(self):
        import json
        evidence=[]
        claims=[]
        body=''
        for i in range(16):
            text=' '.join(['detail'+chr(65+i)]*(90 if i<12 else 50))
            e=dict(url=f'https://a{i}.edu/reference',excerpt=text)
            evidence.append(e)
            claims.append(dict(e,block=i,claim=text))
            body+=f'<p>{text} <a href="{e["url"]}">reference</a></p>'
        def shorten(prompt,stage):
            slots=json.loads(prompt[prompt.index('{"slots":'):])['slots']
            return {k:' '.join(v['original'].split()[:44]) for k,v in slots.items()}
        with patch.object(ready,'room',return_value=7),patch('budget82.revision'):
            original=dict(body=body,evidence_log=claims)
            updated=ready.tighten(shorten,original,evidence)
            self.assertEqual(updated['evidence_log'][-1],claims[-1])
            self.assertEqual(updated['body'].count('href='),16)
            self.assertEqual(original['body'],body)
            self.assertNotEqual(body,updated['body'])

class Protections(unittest.TestCase):
    def test_combined_application_question(self):
        import auto82
        prior=[dict(question='How do you write a cover letter that connects your skills to an employer’s needs?')]
        self.assertTrue(auto82.duplicate('How to highlight strengths and skills in cover letters and resumes?',prior))
        self.assertFalse(auto82.duplicate('How can I format a resume for print?',prior))

    def test_visual_retry_reserve_is_scoped(self):
        @ready.protect_writing
        def simulate():
            self.assertEqual(ready.minimum('visual'),8)
            self.assertEqual(ready.minimum('photo_plan'),9)
            raise TimeoutError
        with patch.dict('os.environ',{'CHECKPOINT_RUN':''}):
            self.assertRaises(TimeoutError,simulate)
            self.assertEqual(ready.minimum('visual'),0)

    def test_sparse_candidate_cannot_take_entire_run(self):
        from targeted884 import candidate_cap
        self.assertEqual(candidate_cap(4,11,8,3,0),4)
        self.assertEqual(candidate_cap(4,11,8,3,7),5)
        self.assertEqual(candidate_cap(4,11,13,3,0),11)
        self.assertEqual(candidate_cap(2,2,9,2,9),2)

    def test_reconsider_only_uncooked_close_gap_once(self):
        from topic814 import reconsider
        row=dict(state='EXHAUSTED',verified=13,orgs=4,task=dict(question='q'))
        for item in [dict(row,orgs=2),dict(row,verified=5),dict(row,events=[dict(state='WRITABLE')])]:
            reconsider(item,{'q'})
            self.assertEqual(item['state'],'EXHAUSTED')
        reconsider(row,set())
        self.assertEqual(row['state'],'EXHAUSTED')
        reconsider(row,{'q'})
        self.assertEqual(row['state'],'DISCOVERED')
        row.update(state='EXHAUSTED')
        reconsider(row,{'q'})
        self.assertEqual(row['state'],'EXHAUSTED')

    def test_new_host_must_cover_the_gap(self):
        import re,topic814
        phrase=re.compile('Watercolor')
        lines=[f'Watercolor painting step {i} uses a different shade. Check the paper and allow the pigment to dry thoroughly before continuing.' for i in range(7)]
        self.assertFalse(topic814.gap_supply(dict(verified=8),['\n'.join(lines[:4])]*2,phrase))
        self.assertTrue(topic814.gap_supply(dict(verified=8),['\n'.join(lines)],phrase))

class Efficiency8151(unittest.TestCase):
    def test_no_credit_for_pending(self):
        self.assertGreater(ready.evidence_rank(dict(verified=8,institutions=3)),
                           ready.evidence_rank(dict(pending=40,institutions=0)))
        self.assertLess(ready.evidence_rank(dict(prior=dict(audited=40,conversion=.1))),
                        ready.evidence_rank(dict(direct_orgs=3)))

    def test_interleaved_evidence_matches(self):
        items=[('a',dict(source=str(i),title=t)) for i,t in enumerate(['sky','bird wings','bird'])]
        items.append(('b',dict(source='3',title='nest')))
        with patch('photos.metadata',side_effect=lambda m:m):
            ranked=list(ready.photo_order(items,'bird',[dict(excerpt='wings')]*2))
            self.assertEqual([p['source'] for _,p in ranked],['1','3','2','0'])
            self.assertEqual(next(ready.photo_order(items,'bird',[],{'0'}))[1]['source'],'0')

    def test_sentence_budget_and_inputs(self):
        from sections811 import sentence_plan
        original={'p0':dict(target_words=53,source_id=11,excerpt='source')}
        slot=sentence_plan(original)['p0']
        self.assertEqual(sum(slot['sentence_words']),53)
        self.assertEqual(slot['source_id'],11)
        self.assertNotIn('sentence_words',original['p0'])

    def test_post_screen_retries_debit_candidate_before_audit(self):
        from targeted884 import candidate_slots
        # One common call, then five logical calls with two retries.
        self.assertLessEqual(candidate_slots(6,5,1,(8,4)),0)
        self.assertEqual(candidate_slots(6,5,1,(6,6)),1)
        self.assertEqual(candidate_slots(6,1,1,(2,0)),0)
