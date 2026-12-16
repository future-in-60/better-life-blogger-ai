"""Local fixtures. No model verdicts or publication evidence."""
import json
import unittest
from pathlib import Path
from unittest.mock import Mock
import audit895
import budget82
import continuity821
import evidence818
import review822
import scope813
import sections811
import targeted884
import test_v818
from batch841 import batches
from resilience import ServicePaused


class Inventory(unittest.TestCase):
    setUp=test_v818.Research.setUp

    def test_same_policy_two_pass_disagreement_never_promotes(self):
        q=self.item['question']
        budget82.bind(q)
        requests=[]
        def judge(prompt,stage):
            requests.append(prompt)
            keys=audit895.verdict_schema(prompt)['required']
            verdicts={k:'supported' for k in keys}
            if stage=='excerpts':
                verdicts[keys[0]]='duplicate'
                verdicts[keys[1]]='irrelevant'
            result=audit895.verdicts(prompt,Mock(text=json.dumps(verdicts),candidates=[]))
            return dict(result,status='READY FOR REVIEW',blockers=[])
        rows=targeted884.collect(q,self.pages,judge,[],reserve=True)
        self.assertEqual(len(rows),13)
        self.assertEqual(len(requests),2)
        self.assertTrue(all(review822.POLICY in p for p in requests))
        state=json.loads((targeted884.ROOT/budget82.identity(q)/'current.json').read_text())
        first,last=state['events']
        self.assertEqual(first['decisions'].keys(),last['decisions'].keys())
        self.assertEqual(last['verifier_disagreement'],2)
        self.assertEqual(last['rejections'],dict(duplicate=1,irrelevant=1))
        self.assertFalse(evidence818.enqueue(self.item,rows,[]))
        self.assertFalse(targeted884.potential(q,self.pages)['possible'])

    def test_context_never_credited(self):
        text=self.lines[0]
        page='In winter only.\n'+text+' Except during exams.'
        entries={'2':('url',text)}
        contexts=targeted884.original_paragraphs({'url':page},entries)
        _,prompt=next(batches('q',entries,'',contexts=contexts))
        self.assertIn('Except',audit895.payload(prompt)['original_paragraphs']['2'])
        self.assertEqual(audit895.payload(prompt)['documents']['url']['2'],text)
        full={'3':('url',page.splitlines()[1])}
        self.assertEqual(review822.surroundings({'url':page},full)['3']['before'],'In winter only.')

    def test_no_raw_volume_bonus(self):
        q='How can I plan study sessions?'
        good='Plan study sessions around classes and keep a record of breaks.'
        ranked=list(review822.direct(q,[('weak','Use the navigation menu.')]*100+[('school',good)]))
        self.assertEqual(ranked,[('school',good)])
        a=dict(category='Lifestyle',question=q,research893=dict(signal_by_org={'a':1}))
        b=dict(a,research893=dict(signal_by_org={'a':1,'b':1,'c':1}))
        self.assertLess(continuity821.stock_rank(b,set(),{}),continuity821.stock_rank(a,set(),{}))
        self.assertLess(review822.expected({'x':dict(screened=100,selected=1,audited=1,new=1)},'x'),
                        review822.expected({},'x'))

    def test_source_selection_never_counts_as_approval(self):
        index=review822.replacement_index({},'Lifestyle')
        self.assertTrue(index)
        self.assertFalse(evidence818.cluster('washing clothes',dict(category='Lifestyle',
            terms=['washer','detergent']),{})[1])

    def test_stable_scope_and_selective_correction(self):
        q=self.item['question']
        budget82.bind(q)
        fields={'p1':dict(source_id=7,excerpt='In Maine, plant in April.'),
                'p2':dict(source_id=9,excerpt='Keep a record.')}
        generator=Mock(return_value={'p1':fields['p1']['excerpt']})
        draft={'p1':'Plant in April.','p2':'Keep a record.'}
        fixed=sections811.fix_quantity(draft,fields,q,1,generator,Path('.'),'part')
        self.assertEqual(fixed['p2'],draft['p2'])
        self.assertNotIn('Keep a record.',generator.call_args.args[0])
        detail=json.loads(next(Path('.').glob('scope-failure-*.json')).read_text())['details'][0]
        self.assertEqual((detail['slot'],detail['source_id'],detail['generated']),('p1',7,draft['p1']))

    def test_scope_vetoes(self):
        for text,source in [
            ('Plant 4 cm deep.','Plant 4 inches deep.'),
            ('Store for 7 days at 15°C.','Store for 7 days. For drying use 15°C.'),
            ('All varieties will mature in 60 days.','Early varieties may mature in 60 days.'),
            ('You must mulch.','Mulching is recommended.'),
            ('Use 55°F.','Use 50°F.')]:
            with self.subTest(text=text):
                self.assertTrue(scope813.conflict(text,source))
                self.assertFalse(scope813.conflict(source,source))

    def test_recovery_eight_not_nine(self):
        from repair887 import preflight
        q=self.item['question']
        budget82.bind(q)
        budget82.bind(q,recovery=True)
        state=budget82.read()
        state['manuscripts'][budget82.identity(q)]=dict(total=17,recovery=4,rounds=[])
        costs=dict(correction=1,sections=2,claims=1,editor=1,photos=3)
        self.assertEqual(preflight(q,costs,state)['available'],8)
        with self.assertRaises(ServicePaused):
            preflight(q,dict(costs,sections=3),state)

    def test_possible_false_negative_only_flagged(self):
        pair=('https://example.edu','Plan study sessions around your work schedule.')
        result=dict(rejections=[dict(id='1',reason='irrelevant')])
        event=review822.diagnostics({'1':pair},result,set(),False,'How can I plan study sessions?')
        self.assertEqual(event['review_count'],1)
        self.assertEqual(list(event['decisions'].values()),['irrelevant'])
        self.assertEqual(event['verifier_disagreement'],0)

    def test_previous_funnel_rejections_not_relabelled(self):
        # Historical aggregates only, no attempt to synthesize the missing excerpts.
        history={'a':dict(screened=95,selected=2,audited=2,new=1),
                 'b':dict(screened=33,selected=8,audited=8,new=0)}
        self.assertNotEqual(review822.expected(history,'a'),review822.expected(history,'b'))
        baseline=review822.expected(history,'b')
        history['b']['reject_extraction_error']=8
        self.assertLess(review822.expected(history,'b'),baseline)

    def test_changed_page_does_not_erase_zero_yield_or_unlock_generic_leads(self):
        from unittest.mock import patch
        q=self.item['question']
        events=[dict(stage='source_check',status='response',items=21,selected=0,
                     request=i,new=0) for i in (1,2)]
        old=dict(question=q,keys={'a':'old'},events=events)
        restored=(self.pages,{'a':'new'},[],[],None,old,set(),{})
        with patch.object(targeted884,'restore',return_value=restored), patch.object(
                targeted884,'remaining',return_value=(0,12)):
            counts=targeted884.potential(q,self.pages)
        self.assertEqual(counts['prior']['completed'],2)
        self.assertTrue(counts['low_yield'])
        self.assertFalse(counts['possible'])
