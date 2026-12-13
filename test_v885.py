import hashlib
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import budget82 as b
import checkpoint86 as cp
import checkpoint885 as v
import resume82
from resilience import ServicePaused


class Import884(unittest.TestCase):
    origin='49105134679'

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir,os.getcwd())
        os.chdir(tmp.name)
        Path('editorial_prompt.txt').write_text('Offline policy')
        self.addCleanup(b._article.reset,b._article.set(None))
        env=patch.dict(os.environ,GITHUB_RUN_ID='888',GITHUB_RUN_ATTEMPT='1',CHECKPOINT_RUN=self.origin)
        env.start()
        self.addCleanup(env.stop)
        q='Backyard birds'
        selection=dict(question=q,category='Hobbies',intent='feed',guide='birds',automatic=True)
        ev=[dict(url=f'https://a{i%3}.edu/p',excerpt=(chr(97+i)+' ')*15) for i in range(18)]
        body='<h2>Title</h2>'*3+'<p>'+('body '*1020)+'</p>'+''.join(
            f'<p>Fact{i} <a href="{e["url"]}">source</a></p>' for i,e in enumerate(ev))
        article=dict(body=body,evidence_log=[dict(e,claim='Fact') for e in ev],question=q,
                     title='Title',description='description',status='READY FOR REVIEW',blockers=[])
        state=dict(stage='review',draft=article,question=q,model=b.PRIMARY,saved=time.time(),
                   policy=cp.digest(resume82.policy(selection)),sources=resume82.signature(ev))
        self.key=b.identity(q)
        prior=dict(total=13,recovery=0,rounds=[])
        ledger=dict(run=[self.origin,'1'],runs={self.origin+'/1':[1,0]},run_calls=1,research_calls=0,
                    stages={'claim_audit':1},models={b.PRIMARY:1},manuscripts={self.key:prior},
                    recent=[],day=b.today(),blocked=None)
        b.atomic(Path('source86/gemini-budget.json'),ledger)
        b.atomic(b.LEDGER,ledger)
        sha=hashlib.sha256(b.LEDGER.read_bytes()).hexdigest()
        origins=patch.dict(v.ORIGINS,{self.origin:('abc','birds',1059,18,sha)})
        origins.start()
        self.addCleanup(origins.stop)
        info=dict(version='8.8.4',commit='abc',run_id=self.origin)
        pause=dict(kind='server')
        hold=dict(run=info,stage='review',question=q,pause=pause,review={},
                  delivery=dict(status='HOLD',blogger_write_attempted=False))
        b.atomic(Path('source86/pending-auto.json'),state)
        b.atomic(Path('source86/last-hold84.json'),hold)
        b.atomic(Path('source86/targeted884')/self.key/(self.origin+'-1.json'),dict(question=q,verified=ev))
        for k,value in {'write':article,'run-info':info,'selection':selection,'evidence-checked':ev,
                        'quality':cp.audit(body,article['evidence_log']),'pause':pause,'hold84':hold,
                        'research-diagnostics':[dict(question=q,sufficient=True)],
                        'gemini-budget':dict(ledger,manuscript=prior),'model-calls':ledger['stages']}.items():
            b.atomic(Path('previous/'+k+'.json'),value)
        Path('previous/usage.jsonl').write_text(json.dumps(dict(attempt=1,stage='claim_audit',error='503')))
        self.article=article

    def test_first_call_and_no_double_charge(self):
        calls=[]
        def stop(prompt,stage):
            calls.append(stage)
            raise ServicePaused('503')
        for _ in range(2):
            with self.assertRaisesRegex(ServicePaused,'503'):
                cp.recover_run(self.origin,stop)
        self.assertEqual(calls,['claim_audit']*2)
        self.assertEqual(b.read()['manuscripts'][self.key]['total'],13)
        self.assertEqual(json.loads(Path('output/recovery-input.json').read_text())['body_sha256'],
                         cp.digest(self.article['body']))

    def test_changed_body(self):
        b.atomic(Path('previous/write.json'),dict(self.article,body=self.article['body'].replace('Fact','Fake')))
        with self.assertRaisesRegex(ServicePaused,'draft mismatch'):
            cp.recover_run(self.origin,self.fail)

    def test_missing_link(self):
        path=Path('source86/pending-auto.json')
        state=json.loads(path.read_text())
        state['draft']['body']=self.article['body'].replace('a0.edu','a1.edu')
        b.atomic(path,state)
        b.atomic(Path('previous/write.json'),state['draft'])
        with self.assertRaisesRegex(ServicePaused,'citation mismatch'):
            cp.recover_run(self.origin,self.fail)

    def test_duplicated_usage(self):
        p=Path('previous/usage.jsonl')
        p.write_text(p.read_text()+'\n'+p.read_text())
        with self.assertRaisesRegex(ServicePaused,'duplicated attempts'):
            cp.recover_run(self.origin,self.fail)

    def test_wrong_counters(self):
        ledger=b.read()
        ledger['manuscripts'][self.key]['total']=12
        b.atomic(b.LEDGER,ledger)
        with self.assertRaisesRegex(ServicePaused,'rollback'):
            cp.recover_run(self.origin,self.fail)

    def test_batch_uses_original_text_only_edits_target(self):
        from repair885 import compose
        from editorial83 import blocks
        from blocks864 import parse
        evidence=self.article['evidence_log']
        def generate(prompt,stage):
            if stage=='repair_plan':
                return dict(plans=[dict(block=4,sources=[0])])
            self.assertIn(evidence[0]['excerpt'],prompt)
            return dict(parts=[dict(block=4,source=0,text='Supported replacement.')])
        patch_draft=compose(generate,self.article,evidence,[4],[])
        old=blocks(parse(self.article['body']))
        new=blocks(parse(patch_draft['body']))
        self.assertEqual([i for i,(a,b) in enumerate(zip(old,new)) if str(a)!=str(b)],[4])
        self.assertEqual(new[4].a['href'],evidence[0]['url'])

    def test_batch_invalid_source(self):
        from repair885 import compose
        with self.assertRaisesRegex(ServicePaused,'Invalid planned source'):
            compose(lambda *_:dict(plans=[dict(block=4,sources=[-1])]),self.article,
                    self.article['evidence_log'],[4],[])

    def test_patch_rejection_preserves_original(self):
        from repair885 import audit_patch
        old=cp.digest(self.article['body'])
        with self.assertRaisesRegex(ServicePaused,'Provisional'):
            audit_patch(lambda *_:dict(status='HOLD',claims=[],blockers=['Unsupported'],rejected=[4]),
                        self.article,dict(self.article,body='<p>Unsupported</p>'),self.article['evidence_log'])
        self.assertEqual(cp.digest(self.article['body']),old)

    def test_repair_plan_rejection_reasons(self):
        from repair885 import compose
        for ids,reason in [([], 'No supported evidence'),([0,0],'Duplicate source ID'),([18],'Invalid planned source')]:
            with self.subTest(ids=ids),self.assertRaisesRegex(ServicePaused,reason):
                compose(lambda *_:dict(plans=[dict(block=4,sources=ids)]),self.article,
                        self.article['evidence_log'],[4],[])

    def test_rejected_plan_cannot_replay_from_prompt_cache(self):
        import main
        with patch('main.generate_uncached',return_value=dict(plans=[])) as send:
            for _ in range(2):
                main.generate('same','repair_plan')
            self.assertEqual(send.call_count,2)
