"""Fresh processes, only checkpoint/ transferred. Synthetic registry, no external calls."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import budget82
import evidence818
import queue87
import sources81
import test_v8248

ROOT = Path(__file__).resolve().parent
OFFLINE = """
import sys
def deny(event,args):
    if event in ('socket.connect','socket.getaddrinfo'):
        raise AssertionError('offline')
sys.addaudithook(deny)
"""


def fixture(case):
    task = next(t for t in json.loads((ROOT/'tasks82.json').read_text()) if t['guide']=='careerfair')
    case.item.update(question=task['question'],guide='careerfair',terms85=['study'])
    # The subject ID exercises the real task and history. Text is synthetic.
    case.lines.extend('Study '+s for s in (
        'how to present a portfolio of your previous creative projects at the fair.',
        'the list of employers and identify those who hire graduates from your department.',
        'the location map to find recruiters in the hall before doors open.',
        'the description of an internship and prepare a question about its duties.',
        'your introduction with a friend and ask for feedback on clarity.',
        'the contact details to address your thank you note to the correct person.',
        'the application deadline and record it in your personal calendar.'))
    case.pages.clear()
    for i,host in enumerate(('uga','berkeley','umn','kennesaw','rutgers')):
        case.pages['https://'+host+'.edu/fixture']='\n'.join(case.lines[i::5])
    case.item['candidates85'][-1]=('study desk',case.item['candidates85'][-1][1])
    return case.item['question']


def produce():
    case=test_v8248.Ready('test_empty')
    restored=Path.cwd()
    case.setUp()
    try:
        os.chdir(restored)
        q=fixture(case)
        run=case.entry()
        with patch('research.fetch',side_effect=lambda u,log:case.pages[u]), \
             patch('feasibility85.pictures',return_value=case.item['candidates85']), \
             patch('feasibility85.refresh_shortfall',side_effect=lambda i,c:c), \
             patch('ready815.reserve',return_value=True):
            try:
                run()
            except RuntimeError as exc:
                if str(exc)!='entered writer':
                    raise
        case.generate.assert_not_called()
        if case.writer.called:
            assert len(case.writer.call_args.args[2]['checked_source_excerpts'])==22
            print('WRITER',budget82.identity(q))
        else:
            assert json.loads(Path('output/delivery.json').read_text())['status']=='NO_READY'
            print('STOPPED')
    finally:
        case.doCleanups()


class Lifecycle(unittest.TestCase):
    setUp=test_v8248.Ready.setUp

    def transfer(self,history):
        import targeted884
        q=fixture(self)
        budget82.bind(q)
        model=os.getenv('GEMINI_MODEL','default')
        for u,p in self.pages.items():
            key,_=sources81.lookup(q,u,p,model)
            sources81.store(key,q,u,p.splitlines(),page=p,model=model)
        if history:
            queue87.enqueue(dict(question=q,stage='research'),'old','insufficient evidence')
        self.assertEqual(len(targeted884.restore(q,self.pages)[3]),22)
        self.enterContext(patch.dict(os.environ,RESEARCH_STOCK='true',GITHUB_ACTIONS='true'))
        self.assertEqual(evidence818.stock([self.item],[],target=1)['Personal Growth'],1)
        path=next((evidence818.ROOT/'ready').glob('*.json'))
        original=path.read_bytes()
        receipt=json.loads(Path('output/ready82412.jsonl').read_text().splitlines()[-1])
        self.assertEqual(receipt['key'],budget82.identity(q))
        self.assertEqual(receipt['count'],22)
        self.assertEqual(receipt['sha256'],hashlib.sha256(original).hexdigest())
        if history=='hold':
            queue87.enqueue(dict(question=q,stage='writing'),'later','HOLD')
        if history=='approved':
            budget82.atomic(queue87.APPROVALS,[dict(question=q,category='Personal Growth',kind='new')])
        env=dict(os.environ,PYTHONPATH=str(ROOT),EDITOR_MODE='AUTO',GITHUB_ACTIONS='true',
                 GITHUB_RUN_ID='101',RESEARCH_STOCK='true',READY_ONLY='false')
        def invoke(code,cwd):
            result=subprocess.run([sys.executable,'-B','-c',OFFLINE+code],cwd=cwd,env=env,
                                  capture_output=True,text=True,timeout=40)
            self.assertEqual(result.returncode,0,result.stderr[-1400:]+result.stdout[-600:])
            return result.stdout
        audit="import runpy;sys.argv=['audit88',%r];runpy.run_module('audit88',run_name='__main__')"
        end=invoke(audit%'end','.')
        self.assertEqual(original,path.read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            archive=shutil.make_archive(tmp+'/cache','tar','.', 'checkpoint')
            shutil.unpack_archive(archive,tmp,filter='data')
            self.assertEqual(original,(Path(tmp)/path).read_bytes())
            if history=='legacy':
                (Path(tmp)/evidence818.ROOT/'inventory82412.json').unlink()
            if history=='missing':
                (Path(tmp)/path).unlink()
            if history=='changed':
                bad=json.loads(original)
                bad['payload']['verified'].pop()
                (Path(tmp)/path).write_text(json.dumps(bad))
            env.update(GITHUB_RUN_ID='102',MATCHED_CACHE='blogger-auto-v84-101-1',
                       READY_ONLY='true',RESEARCH_STOCK='false')
            start=invoke(audit%'start',tmp)
            index=json.loads((evidence818.ROOT/'inventory82412.json').read_text())
            self.assertEqual(index[receipt['key']],dict(guide='careerfair',status='stored',
                                                     count=22,sha256=receipt['sha256']))
            comparison={'changed':'changed','missing':'missing_file','legacy':'unindexed'}.get(history,'match')
            self.assertIn('"comparison":"'+comparison+'"',start)
            self.assertIn(receipt['sha256'],end)
            outcome=invoke('from test_ready82412 import produce;produce()',tmp)
            if history in ('approved','hold','changed','missing'):
                self.assertIn('STOPPED',outcome)
                self.assertIn({'changed':'digest_mismatch','missing':'empty_directory','approved':'approved_question'}.get(history,'blocked_question'),outcome)
            else:
                self.assertIn('WRITER '+budget82.identity(q),outcome)
            return start,end

    def test_self_history(self): self.transfer('research')
    def test_pre_index_checkpoint(self): self.transfer('legacy')
    def test_clean(self): self.transfer(None)
    def test_writing_hold(self): self.transfer('hold')
    def test_approved(self): self.transfer('approved')
    def test_missing_file(self): self.transfer('missing')
    def test_changed_file(self): self.transfer('changed')

    def test_exact_question_only(self):
        from topic814 import related
        q=fixture(self)
        miss=evidence818.ResearchMiss(question=q)
        prior=[miss,dict(question=q)]
        self.assertEqual(evidence818.ready_prior(q,prior),[dict(question=q)])
        variant=q+' Please explain.'
        self.assertTrue(related(variant,evidence818.ready_prior(variant,[miss])))
