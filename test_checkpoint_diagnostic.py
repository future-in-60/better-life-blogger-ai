import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

import checkpoint_diagnostic as d
import test_ready82412 as base
import targeted884

KEY='blogger-auto-v84-52183968659-1'


class Forensics(unittest.TestCase):
    setUp=base.Lifecycle.setUp

    def make(self):
        self.q=base.fixture(self)
        d.budget82.bind(self.q)
        model=os.getenv('GEMINI_MODEL','default')
        for u,p in self.pages.items():
            k,_=d.sources81.lookup(self.q,u,p,model)
            d.sources81.store(k,self.q,u,p.splitlines(),page=p,model=model)
        rows=targeted884.restore(self.q,self.pages)[3]
        self.assertEqual(len(rows),22)
        self.assertTrue(d.leases.enqueue(self.item,rows,[]))
        self.path=next((d.ROOT/'ready').glob('*.json'))
        self.key=self.path.stem
        self.index=d.ROOT/'inventory82412.json'
        self.save=d.budget82.atomic
        self.save(d.budget82.LEDGER,dict(manuscripts={self.key:dict(total=6)}))
        self.save(d.queue87.APPROVALS,[dict(question='A different article')])

    def report(self,target='careerfair',**kw):
        with patch.object(d.budget82,'read',side_effect=AssertionError('ledger initialization')):
            return d.examine(Path.cwd(),KEY,KEY,'true',target,**kw)

    def test_restore(self):
        for actual,hit in [(KEY+'-approved','false'),('',''),(KEY,'false')]:
            r=d.examine(Path.cwd(),KEY,actual,hit,'careerfair')
            self.assertEqual(r['final_decision'],'F')
            self.assertNotIn('ready_files',r)

    def test_intact(self):
        self.make()
        r=self.report(self.key)
        self.assertFalse(r['index_exists'])
        self.assertEqual(r['locally_valid_evidence'],22)
        self.assertEqual(r['final_decision'],'LOCAL_PASS')
        self.assertEqual(r['before'],r['after'])
        self.assertEqual(r['external_sources'],'NOT_CHECKED')

    def test_index(self):
        self.make()
        self.save(self.index,{self.key:dict(guide='careerfair',sha256='wrong')})
        a=self.report()
        self.assertEqual(a['index_check'],'hash_changed')
        self.assertTrue(a['target_digest_valid'])
        self.path.unlink()
        b=self.report()
        self.assertEqual(b['first_rejection'],'missing_file')
        self.assertEqual(d.compare([a,b]),'B_MISSING_LATER')
        self.assertEqual(d.compare([b]),'A_ABSENT_AT_FIRST')
        self.assertIn('missing_unexplained',d.transitions([a,b])[0][self.key])

    def test_corruption(self):
        self.make()
        rec=d.load(self.path)
        rec['payload']['created']=0
        self.save(self.path,rec)
        r=self.report()
        self.assertEqual(r['first_rejection'],'digest_mismatch')
        self.assertIn('expired_or_future',r['inventory'][0]['additional'])
        self.assertEqual(d.compare([r]),'D_CHANGED_OR_INVALID')
        self.path.write_text('{')
        self.assertEqual(self.report()['first_rejection'],'invalid_json')

    def test_partial_expiration(self):
        self.make()
        db=d.load(d.sources81.REGISTRY)
        next(iter(db.values()))['time']=time.time()-d.TTL
        self.save(d.sources81.REGISTRY,db)
        r=self.report()
        self.assertGreater(r['expired_evidence'],0)
        self.assertEqual(r['locally_valid_evidence']+r['expired_evidence'],22)

    def test_miss_and_duplicate(self):
        self.make()
        d.queue87.enqueue(dict(question=self.q,stage='research'),'old','insufficient evidence')
        self.assertTrue(self.report()['self_history_removed'])
        self.save(Path('checkpoint/topics.json'),[dict(question=self.q+'!')])
        self.assertEqual(self.report()['first_rejection'],'related_intent')
        self.save(d.queue87.APPROVALS,[dict(question=self.q)])
        self.assertEqual(self.report()['first_rejection'],'approved_question')

    def test_protections(self):
        self.make()
        a=self.report()
        self.save(d.ROOT/'claimed'/self.path.name,{})
        b=self.report()
        self.assertEqual(b['first_rejection'],'claimed')
        self.assertEqual(d.transitions([a,b])[0][self.key],['claimed'])
        self.save(d.ROOT/'hold'/self.path.name,{})
        self.assertEqual(self.report()['first_rejection'],'photo_hold')
        self.save(d.budget82.LEDGER,dict(manuscripts={self.key:dict(total=24)}))
        self.assertEqual(self.report()['first_rejection'],'writing_budget')

    def test_offline_cli(self):
        self.make()
        for i in range(25):
            (self.path.parent/f'{i:064x}.json').write_text('{}')
        root=Path.cwd()
        dest=root/'generation0'/'checkpoint'
        shutil.copytree('checkpoint',dest)
        before={p:p.read_bytes() for p in dest.rglob('*') if p.is_file()}
        env=dict(os.environ,TARGET='careerfair',RUNNER_TEMP=str(root),KEY0=KEY,KEY1='',KEY2='',
                 MATCH0=KEY,HIT0='true',GITHUB_STEP_SUMMARY=str(root/'summary'))
        proc=subprocess.run([sys.executable,'-B','-c',base.OFFLINE+'import checkpoint_diagnostic as d; d.main()'],
                env=dict(env,PYTHONPATH=str(base.ROOT)),capture_output=True,text=True,check=True)
        first=proc.stdout.splitlines()[0]
        self.assertTrue(first.startswith('::notice::READY_FORENSICS'))
        self.assertIn('"saved_evidence":22',first)
        notice=json.loads(first.split(' ',1)[1])
        self.assertEqual(notice['target_sha256'],d.sha(self.path.read_bytes()))
        self.assertTrue(notice['unchanged'])
        self.assertEqual(sum(x[2] for x in notice['registry']),22)
        self.assertEqual(notice['checkpoint_files'],len(before))
        self.assertNotIn(self.q,first)
        self.assertEqual(d.load(root/'ready-report/forensics.json')['generations'][0]['ready_files'],26)
        self.assertEqual(before,{p:p.read_bytes() for p in dest.rglob('*') if p.is_file()})
        self.assertEqual(self.report('absent')['first_rejection'],'identity_unknown')
        self.assertIn('"target_exists":false',d.summary(self.report('f'*64)))

    def test_coverage_requires_positive_trace(self):
        self.make()
        report=self.report()
        events=[dict(ready82412='start',key=self.key,sha256=report['target_sha256']),
                dict(ready82412='selection',key=self.key,reason='queued')]
        visible=[dict(ready82412='selection',key='other')]
        self.assertEqual(d.notice_coverage(report,events[:1],visible),'NOT_CHECKED')
        self.assertEqual(d.notice_coverage(report,events,events),'VISIBLE')
        self.assertEqual(d.notice_coverage(report,events,visible),'E_QUEUED_NOTICE_ABSENT')

    def test_missing_and_unindexed(self):
        self.make()
        self.save(self.index,{})
        self.assertEqual(self.report()['index_check'],'unindexed')
        self.assertEqual(self.report('absent')['first_rejection'],'target_absent')
        self.path.unlink()
        self.assertFalse(self.report()['target_exists'])

    def test_missing_ledger_stays_missing(self):
        self.make()
        d.budget82.LEDGER.unlink()
        self.assertEqual(self.report()['final_decision'],'UNKNOWN_LEDGER')
        self.assertFalse(d.budget82.LEDGER.exists())
