"""Synthetic checkpoints only. No network, production data, or publication."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from contextlib import ExitStack
import checkpoint86 as cp
from blocks864 import commit, inventory, parse, remove_duplicate
from grounded864 import revise
from resilience import ServicePaused
from budget82 import atomic
from quality import audit
from editorial83 import blocks


class Edits(unittest.TestCase):
    def setUp(self):
        self.row=dict(url='https://example.edu/a',excerpt='Keep conditions intact.')
        self.body='<p>First</p><p>Second</p>'
        self.draft=dict(body=self.body,evidence_log=[],question='test')

    def test_identical_is_not_collateral(self):
        with self.assertRaisesRegex(ServicePaused,'Unchanged replacement at 1'):
            commit(self.draft,[],parse(self.body),1,[])

    def test_collateral(self):
        with self.assertRaisesRegex(ServicePaused,'Non-target block changed at 0'):
            commit(self.draft,[],parse('<p>Changed</p><p>New</p>'),1,[])

    def test_count_change(self):
        with self.assertRaisesRegex(ServicePaused,'Unexpected block count'):
            commit(self.draft,[],parse(self.body+'<p>New</p>'),1,[])

    def test_reindex_duplicate_and_protect_unique_claims(self):
        html='<p><a href="https://example.edu/a">A</a></p>'
        draft=dict(body=html*2+html.replace('>A<','>B<'),
                   evidence_log=[dict(self.row,claim=c,block=i) for i,c in enumerate('AAB')])
        from blocks864 import merge_pending
        result,pending=merge_pending(draft,[self.row],[1,2])
        self.assertEqual(pending,[1])
        self.assertEqual([(c['claim'],c['block']) for c in result['evidence_log']],[('A',0),('B',1)])
        draft['evidence_log'][1]['claim']='unique'
        with self.assertRaisesRegex(ServicePaused,'unique evidence'):
            remove_duplicate(draft,[self.row],1,0)

    def test_reject_invented_plan_and_condition_change(self):
        plan=dict(parts=[dict(source=0,text='If it rains, turn back.')])
        other=dict(parts=[dict(source=0,text='If it snows, turn back.')])
        row=dict(self.row,excerpt=plan['parts'][0]['text'])
        with self.assertRaisesRegex(ServicePaused,'exact evidence'):
            revise(Mock(return_value=other),self.draft,[row],0,[])
        with self.assertRaisesRegex(ServicePaused,'conditions'):
            revise(Mock(side_effect=[plan,other]),self.draft,[row],0,[])

    def test_table_cells_remain_in_row(self):
        self.draft['body']='<table><tr><td class="old">A</td><td>B</td></tr></table>'+self.body
        parts=dict(parts=[dict(source=0,text=self.row['excerpt'])]*2)
        result=revise(Mock(return_value=parts),self.draft,[self.row],0,[])
        self.assertEqual(len(parse(result['body']).select('tr > td')),2)
        self.assertTrue(result['body'].endswith(self.body))
        self.assertEqual([c['block'] for c in result['evidence_log']],[0,0])


class Routes(unittest.TestCase):
    def exercise_route(self,run,deny=False):
        origin,stage,words,n=cp.BASELINES[run]
        words=words or 824  # Exercise final length unknown, synthetic only.
        evidence=[dict(url=f'https://test{i}.edu/page',excerpt=(chr(97+i)+' ')*18+'fixture') for i in range(n)]
        ids=cp.PENDING[run]
        targets=[0,16,18] if run=='49012316787' else ids
        html=['<p>Old</p>' for _ in range(19)]
        for j in (1,3,5):
            html[j]=f'<h2>Section {j}</h2>'
        for i in range(15):
            j=[k for k in range(19) if k not in (1,3,5)][i]
            html[j]=f'<p>Sample <a href="{evidence[i]["url"]}">link</a></p>'
        html[-2]='<p>'+'fixture '*(words-audit(''.join(html),[])['words']+audit(html[-2],[])['words'])+'</p>'
        draft=dict(body=''.join(html),title='Test',question='Test?',evidence_log=[])
        self.assertEqual(audit(draft['body'],[])['words'],words)
        review=dict(status='HOLD',blockers=['fixture'],rejected=list(ids))
        progress=dict(key=cp.digest('ps'+draft['body']),draft=draft,stage=stage,review=review,
                      pending=list(ids),round=1)
        original=json.dumps(progress)
        folder=Path('checkpoint/recovery86')/run
        base=folder/f'{origin}-{stage}-1.json'
        changes=[]
        audits=[]
        with tempfile.TemporaryDirectory() as root,ExitStack() as stack:
            stack.callback(os.chdir,os.getcwd())
            os.chdir(root)
            atomic(base,progress)
            atomic(folder/'progress.json',progress)
            atomic(Path('source86/pending-auto.json'),dict(stage='review',policy='p',sources='s'))
            atomic(Path('previous/research-diagnostics.json'),[dict(question='Test?',sufficient=True)])
            stack.enter_context(patch.dict(os.environ,GITHUB_RUN_ID='99999999999'))
            stack.enter_context(patch('checkpoint86.validate',return_value=(dict(question='Test?',category='Lifestyle'),draft,evidence,review)))
            stack.enter_context(patch('checkpoint86.resume82.policy',return_value='rules'))
            final=stack.enter_context(patch('checkpoint86.editorial83.review',side_effect=ServicePaused('stop before approval')))
            def generate(prompt,stage):
                data=json.loads(prompt[prompt.index('{'):])
                if stage=='repair_parts':
                    if 'sources' in data:
                        if deny:
                            return dict(parts=[])
                        i=data['index']
                        changes.append(i)
                        k=(13+len(changes)-1 if run=='49011903493' else
                           15 if data['append'] else sum(x not in (1,3,5) for x in range(i)))
                        self.assertIn(str(k),data['sources'])
                        return dict(parts=[dict(source=k,text=evidence[k]['excerpt'])])
                    k=data['selected'][0]['source']
                    return dict(parts=[dict(source=k,text=(chr(65+k)+' ')*(50 if data['append'] else 6))])
                self.assertEqual(stage,'claim_audit')
                entries=data['blocks']
                limit=13+len(changes) if run=='49011903493' else 16
                claims=[]
                for i,row in entries.items():
                    for k in row['allowed_sources']:
                        if k<limit and not any(c['source']==k for c in claims):
                            claims.append(dict(block=int(i),source=k,claim='fixture'))
                audits.append(len(claims))
                return dict(status='READY FOR REVIEW',claims=claims,blockers=[],rejected=[])
            stop='No evidence plan' if deny else 'stop before approval'
            with self.assertRaisesRegex(ServicePaused,stop):
                cp.recover_run(run,generate)
            self.assertEqual(json.loads(base.read_text()),json.loads(original))
            saved=json.loads((folder/'progress.json').read_text())
            if deny:
                final.assert_not_called()
                self.assertEqual(saved['stage'],'mapping')
                self.assertEqual(len(saved['draft']['evidence_log']),13)
                return
            final.assert_called_once()
            self.assertEqual(saved['stage'],'final-review')
            self.assertGreaterEqual(audits[-1],15)
            if run=='49011903493':
                self.assertEqual(audits,[13,14,15])
            self.assertEqual([i for i in changes if i<19],targets)
            after=blocks(parse(saved['draft']['body']))
            for i,node in enumerate(blocks(parse(draft['body']))):
                if i not in targets:
                    self.assertEqual(str(node),str(after[i]))

    def test_sleep(self):
        self.exercise_route('49012316787')

    def test_exercise(self):
        self.exercise_route('49011903493')

    def test_exercise_hold(self):
        self.exercise_route('49011903493',True)

    def test_hike(self):
        self.exercise_route('49012612942')


class Preview(unittest.TestCase):
    def test_offline_inspect_and_tampering(self):
        import hashlib
        from PIL import Image
        from pipeline84 import inspect_result
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def save(name,value):
                atomic(root/(name+'.json'),value)
            records=[]
            figures=''
            license_url='https://creativecommons.org/licenses/by/4.0/'
            for i,color in enumerate(('red','blue','green')):
                path=root/'fixture.webp'
                Image.new('RGB',(32,32),color).save(path)
                digest=hashlib.sha256(path.read_bytes()).hexdigest()
                name=digest[:24]+'.webp'
                path.rename(root/name)
                url=f'https://commons.wikimedia.org/wiki/File:Test{i}.jpg'
                records.append(dict(src=name,license=license_url,source=url,author='Fixture',
                                    attribution='Fixture',visual_approved=True,sha256=digest))
                figures+=f'<figure><img src="{name}" alt="test"><figcaption>Fixture <a href="{url}">test</a><a href="{license_url}">license</a></figcaption></figure>'
            save('photo-diagnostics',dict(photos=records,visual_review_enabled=True))
            evidence=[dict(url=f'https://test{i}.edu/page',excerpt=(chr(97+i)+' ')*15) for i in range(15)]
            body=''.join(f'<p>Hypothetical {"fixture "*54}<a href="{e["url"]}">link</a></p>' for e in evidence)
            body+='<h2>One</h2><h2>Two</h2><h2>Three</h2>'
            draft=dict(body=body,question='fixture',evidence_log=[dict(e,block=i,claim='fixture') for i,e in enumerate(evidence)])
            save('write',draft)
            save('evidence-checked',evidence)
            save('block-index',inventory(draft,evidence))
            save('run-info',dict(version='8.6.4'))
            save('recovery-progress',dict(stage='photos'))
            save('resumed',{})
            save('start',dict(history=[]))
            save('selection',dict(question='fixture',automatic=True,category='Hobbies'))
            save('research-diagnostics',[dict(question='fixture',sufficient=True)])
            passed=dict(status='READY FOR REVIEW',blockers=[],rejected=[])
            save('review',passed)
            save('claim-audit',dict(passed,claims=[dict(block=i,source=i,claim='fixture') for i in range(15)]))
            save('delivery',dict(status='PREVIEW READY',blogger_write_attempted=False,title='Fixture',
                                 description='test',category='Hobbies'))
            html=f'<html lang="en"><head><title>Fixture</title><meta name="description" content="test"></head><body><article><h1>Fixture</h1>{figures}{body}</article></body></html>'
            path=root/'article.html'
            path.write_text(html)
            self.assertEqual(inspect_result(root)['kind'],'recovery')
            path.write_text(html.replace('Hypothetical','Altered',1))
            with self.assertRaisesRegex(ValueError,'block structure'):
                inspect_result(root)
            path.write_text(html.replace(license_url,'invalid',1))
            with self.assertRaisesRegex(ValueError,'license'):
                inspect_result(root)
            path.write_text(html)
            (root/records[0]['src']).write_bytes(b'damaged')
            with self.assertRaisesRegex(ValueError,'checksum'):
                inspect_result(root)
