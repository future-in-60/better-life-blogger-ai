"""Recorded lengths only. Prose and transport below are offline counterexamples."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import budget82 as budget
import repair886
import runtime812 as runtime
import sections811
import writing811
from evaluate816 import history
from resilience import ServicePaused
from scope813 import conflict
from scope817 import changes, distinct
from writing817 import allocate, adjust


class Draft(unittest.TestCase):
    def test_lengths_same_gate(self):
        rows={int(r['run']):r for r in history()}
        for run,words,approved,inside in [(49534153981,1526,True,False),
                (49531782825,1291,False,False),(49530469058,909,True,True)]:
            self.assertEqual((rows[run]['initial'],rows[run]['approved']),(words,approved))
            self.assertEqual(800<=words<=1200,inside)
        initial=json.loads(Path('first817.json').read_text())['initial']
        pairs=initial['target_actual']
        self.assertEqual((initial['words'],len(pairs),sum(a for a,b in pairs),
                          sum(b for a,b in pairs),sum(b>=a for a,b in pairs)),(639,16,917,556,0))
        # Feed observed deviations into the controller, not into a simulated model.
        row={'p0':dict(target_words=60,capacity817=76)}
        for words,expected in [(639,70),(1291,40),(1526,40),(1000,60)]:
            self.assertEqual(adjust(row,words-1000,10)['p0']['target_words'],expected)

    def test_thin_and_rich(self):
        fields=writing811.slots([dict(heading='Choices',sources=list(range(16)))],
            [dict(url='https://school.edu',excerpt='Check labels.' if not i else 'word '*40)
             for i in range(16)],include_example=False)
        total=sum(r['target_words'] for r in fields.values())
        allocate(fields)
        self.assertEqual(fields['p0']['target_words'],16)
        self.assertEqual(total,sum(r['target_words'] for r in fields.values()))
        self.assertEqual([r['source_id'] for r in fields.values()],list(range(16)))
        self.assertEqual(adjust(fields,-500,16)['p0']['target_words'],16)

    def test_flexible_and_legacy_resume(self):
        for flex in (False,True):
            with tempfile.TemporaryDirectory() as d:
                fields={'p0':dict(source_id=0,excerpt='Read both labels. Compare prices.',
                                  qualifiers=[],target_words=24)}
                if flex:
                    allocate(fields)
                args=Path(d),fields,[dict(heading='Compare',sources=[0])],'Which?', 'Title',{}
                def generate(prompt,stage):
                    self.assertEqual('at most one sentence' in prompt,not flex)
                    self.assertEqual('several short sentences' in prompt,flex)
                    raw=json.dumps(dict(p0='Read both labels. Compare prices.',detail_p0='',use_p0=''))
                    return json.loads(writing811.assemble(prompt,raw))
                draft=sections811.compose(generate,*args)
                self.assertEqual(draft,{'p0':'Read both labels. Compare prices.'})
                self.assertEqual(draft,sections811.compose(self.fail,*args))
                path=next(Path(d).glob('section-*.json'))
                path.write_text(json.dumps(dict(part=draft,digest='broken')))
                with self.assertRaisesRegex(ServicePaused,'digest'):
                    sections811.compose(self.fail,*args)

    def test_ordinary_excerpt_budget(self):
        fields=writing811.slots([dict(heading='Compare',sources=list(range(16)))],
            [dict(url='https://school.edu',excerpt='word '*12) for i in range(16)],
            include_example=False)
        allocate(fields)
        self.assertEqual(sum(r['target_words'] for r in fields.values())+49,1000)

    def test_range_is_not_a_prescription(self):
        source='Take two to five slow breaths.'
        self.assertFalse(conflict(source,source))
        self.assertTrue(conflict('Take five breaths.',source))
        self.assertTrue(conflict('Take one to five breaths.',source))

    def test_block_four(self):
        source='Mindfulness may be unsuitable for some people when symptoms worsen.'
        for text in ['Everyone must avoid mindfulness.', 'Mindfulness is unsuitable.',
                     'Mindfulness cures anxiety.', 'Mindfulness will help.']:
            self.assertTrue(conflict(text,source),text)
        self.assertFalse(conflict(source,source))

    def test_block_nine(self):
        source='Before the exercise, adults may take three slow breaths.'
        self.assertFalse(conflict(source,source))
        for text in ['Take three breaths.', 'During the exercise, adults may take three breaths.',
                     'Before the exercise, children should take three breaths.',
                     'Before the exercise, adults may take four breaths.']:
            self.assertTrue(conflict(text,source),text)

    def test_count_bound_to_clause(self):
        for unit in ['minutes','seconds','days','percent','times']:
            text='Use 5 '+unit+'.'
            self.assertTrue(conflict(text,'Only after training, use 5 '+unit+'.'))
            self.assertTrue(conflict(text,'Use 5 breaths.'))
        self.assertTrue(conflict('Take three breaths.','Read three reminders. Take slow breaths.'))

    def test_duplicate_at_adequate_length(self):
        text='Compare the printed labels on the two different containers. '*100
        self.assertGreater(len(text.split()),800)
        with self.assertRaisesRegex(ServicePaused,'Repeated'):
            distinct(text,set())

    def test_changed_only(self):
        c=dict(block=9,claim='Pause.',excerpt='Pause before practice.',url='https://a.edu/')
        draft=dict(evidence_log=[c])
        with self.assertRaisesRegex(ServicePaused,'scope'):
            changes(draft,dict(evidence_log=[dict(c,claim='Pause. Take three breaths.')]))
        self.assertEqual(c['claim'],'Pause.')
        with patch('scope813.conflict',return_value=True) as check:
            changes(draft,draft)
            check.assert_not_called()


class Budget(unittest.TestCase):
    def test_pressure_reserve(self):
        from test_v812 import Failure
        send=Mock(side_effect=[Failure(503),Failure(503),'never'])
        with patch.dict(runtime.POLICY,free_primary=True),patch.object(budget,'check',return_value={'days':{}}), \
             patch.object(budget,'run_check'),patch.object(budget,'pause_model'), \
             patch('ready815.room',side_effect=[7,6]):
            def gen(prompt,stage):
                return runtime.dispatch(stage,send,Mock())
            with self.assertRaises(budget.QuotaStop):
                runtime.reserved(gen,6)('input','prose89')
            self.assertEqual(send.call_count,2)
            self.assertEqual(runtime._RESERVE.get(),0)

    def test_preflight_does_not_charge_round(self):
        draft=dict(question='Exercise',body='<p>Start.</p><p>Pause.</p>',evidence_log=[])
        with tempfile.TemporaryDirectory() as d,patch('budget82.revision') as charge, \
             patch('repair887.preflight',side_effect=ServicePaused('budget')) as check:
            with self.assertRaisesRegex(ServicePaused,'budget'):
                repair886.compose(self.fail,draft,[],[0,1],[],Path(d),fresh=True,round_id='new-1')
            self.assertEqual(sum(check.call_args.args[1].values()),6)
            charge.assert_not_called()

    def test_hold_rounds(self):
        token=budget._article.set(('key',False))
        self.addCleanup(budget._article.reset,token)
        old=['new-0','new-1']
        with patch('budget82.locked'),patch('budget82.read',return_value={
                'manuscripts':{'key':{'rounds':old}}}),patch('budget82.save') as save:
            with self.assertRaises(budget.QuotaStop):
                budget.revision('quantity-next')
            save.assert_not_called()
        self.assertEqual(old,['new-0','new-1'])
