import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch

import budget82 as budget
import editorial86
import grounded89
import queue87
import repair887
from resilience import ServicePaused


class NewDraft(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir,os.getcwd())
        os.chdir(tmp.name)
        self.addCleanup(budget._article.reset,budget._article.set(None))
        self.q='How can students plan their week?'
        self.ev=[dict(url=f'https://school{i%3}.edu/page',excerpt=(chr(97+i)+' ')*18,id=i)
                 for i in range(18)]

    def test_same_page_wrong_excerpt(self):
        draft=dict(bound89=True,body='<p>Read the syllabus <a href="https://school0.edu/page">source</a></p>'
                   '<p>Hypothetical example. Imagine choosing a study space.</p>',
                   evidence_log=[dict(self.ev[0],claim='Read the syllabus',block=0)])
        def fake(prompt,stage):
            payload=json.loads(prompt[prompt.index('{'):])
            self.assertEqual(payload['blocks']['0']['allowed_sources'],[0])
            self.assertEqual(payload['blocks']['1']['allowed_sources'],[])
            return dict(status='READY FOR REVIEW',blockers=[],rejected=[],
                        claims=[dict(block=0,source=3,claim='Read the syllabus')])
        with self.assertRaisesRegex(ServicePaused,'outside planned'):
            editorial86.map_claims(fake,draft,self.ev)

    def test_outline_fails_before_generation(self):
        for ids in [list(range(13)),[0]*15,list(range(14))+[18]]:
            gen=Mock(return_value=dict(sections=[dict(heading='Plan',sources=ids[i::3]) for i in range(3)]))
            with self.assertRaises(ServicePaused):
                grounded89.compose(gen,'',dict(brief=self.q),self.ev,{})
            self.assertEqual(gen.call_count,1)

    def test_hypothetical_number_or_link(self):
        for value in ('Do this for 45 minutes.','<a href="url">source</a>'):
            with self.assertRaises(ServicePaused):
                grounded89.example_text(value)

    def test_fresh_never_spends_recovery(self):
        budget.bind(self.q)
        state=budget.read()
        row=state['manuscripts'][budget.identity(self.q)]
        row.update(total=19,recovery=6)
        budget.atomic(budget.LEDGER,state)
        with self.assertRaisesRegex(ServicePaused,'fresh'):
            repair887.preflight(self.q,dict(prose=1),fresh=True)
        with self.assertRaisesRegex(ServicePaused,'budget'):
            repair887.preflight(self.q,repair887.estimate(6))
        self.assertEqual(budget.read()['manuscripts'][budget.identity(self.q)],row)

    def test_hold_preserved_with_research_priority(self):
        tasks=json.loads(Path(__file__).with_name('tasks82.json').read_text())
        questions={t['question'] for t in tasks if t['guide'] in ('birds','procrastination')}
        for i,q in enumerate(questions):
            queue87.enqueue(dict(question=q,stage='review'),str(i),'HOLD')
        self.assertTrue(questions and questions<=queue87.blocked(questions))
        legacy={t['question'] for t in tasks if t['guide'] in queue87.LEGACY.values()}
        self.assertTrue(legacy<=queue87.blocked(questions))

    def test_missing_approval_inputs_remain_cached(self):
        import pipeline84
        start=dict(history=[])
        selection=dict(question=self.q,automatic=True)
        calls=dict(metadata=1,outline89=1,prose89=1,block_review=1)
        self.assertEqual(pipeline84.classify(start,selection,calls,False),'cached')
        calls['claim_audit']=1
        self.assertEqual(pipeline84.classify(start,selection,calls,True),'recovery')

    def test_fresh_interruption_preserves_plan_and_original(self):
        budget.bind(self.q)
        budget.revision('new-0')
        evidence=[dict(url=f'https://college{i%3}.edu/page',excerpt=(chr(97+i)*4+' ')*18)
                  for i in range(15)]
        body=''.join(f'<p>{(chr(97+i)*4+" ")*54}<a href="{e["url"]}">source</a></p>'
                     for i,e in enumerate(evidence))
        body+='<p>Hypothetical example. Imagine a choice.</p>'
        draft=dict(question=self.q,bound89=True,body=body,status='HOLD',blockers=['unclear'],
                   evidence_log=[dict(e,block=i,claim='test') for i,e in enumerate(evidence)])
        review=dict(rejected=[4],blockers=['unclear'])
        calls=[]
        def generate(prompt,stage):
            calls.append(stage)
            if stage=='repair_choices':
                return {'4':['4']}
            if stage=='repair_prose':
                return {'b4_s4':'A practical decision. '+('eeee '*50)}
            if stage=='repair_support':
                if calls.count(stage)==1:
                    raise ServicePaused('503')
                return dict(excerpts=['b4_s4'])
            self.assertEqual(stage,'claim_audit')
            return dict(status='READY FOR REVIEW',rejected=[],blockers=[],
                        claims=[dict(source=i,block=i,claim='test') for i in range(15)])
        with self.assertRaisesRegex(ServicePaused,'503'):
            grounded89.repair(generate,draft,evidence,review)
        original=next(Path('checkpoint/new89').rglob('original.json'))
        self.assertEqual(json.loads(original.read_text()),draft)
        budget.revision('new-0')
        revised,_=grounded89.repair(generate,draft,evidence,review)
        self.assertEqual(calls,['repair_choices','repair_prose','repair_support','repair_support','claim_audit'])
        self.assertIn('A practical decision.',revised['body'])
        self.assertEqual(draft['body'],body)
        row=budget.read()['manuscripts'][budget.identity(self.q)]
        self.assertEqual(row['rounds'],['new-0'])
        self.assertEqual(row['recovery'],0)
