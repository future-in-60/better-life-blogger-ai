import json
import unittest
from pathlib import Path

import budget82 as budget
import repair824
import sections811
import test_v87
from resilience import ServicePaused


class ScopeWriting(unittest.TestCase):
    setUp = test_v87.Offline.setUp

    def test_scope_codes(self):
        cases = [
            ('unsupported_effect', 'Check the role.', 'This guarantees success.'),
            ('stronger_claim', 'You may ask about training.', 'You must ask about training.'),
            ('audience_mismatch', 'Students can apply online.', 'Anyone can apply online.'),
            ('condition_mismatch', 'If eligible, apply online.', 'Apply online.'),
            ('comparison_mismatch', 'Allow up to 5 minutes.', 'Allow at least 5 minutes.'),
            ('quantity_context_mismatch', 'Practice for 5 minutes.', 'Your answer should last 5 minutes.'),
            ('missing_exception', 'Apply online unless exempt.', 'Apply online.'),
            ('geographic_scope_mismatch', 'In Canada, students can apply.', 'Students can apply.'),
        ]
        for code, source, claim in cases:
            with self.subTest(code=code):
                self.assertEqual(repair824.reason(claim, source), code)

    def test_paraphrase(self):
        self.assertIsNone(repair824.reason('In Canada, students may submit an application online.',
                                           'Students in Canada can apply online.'))

    def test_sections_share_budget(self):
        budget.bind('topic')
        root = Path('.')
        (root/'chunks812.json').write_text('[[1],[2],[3]]')
        fields = {f'p{i}': dict(source_id=i+1, target_words=45, excerpt=f'Students may ask about {s}.')
                  for i,s in enumerate(['training','travel','insurance'])}
        prompts = []
        replies = iter([{'p0':'Everyone must ask about training.'},{'p0':'Students may ask about training.'},
                        {'p1':'All people can ask about travel.'},{'p1':'Students can ask about travel.'},
                        {'p2':'Anyone can ask about insurance.'}])

        def generate(prompt, stage):
            prompts.append(prompt)
            return next(replies)

        with self.assertRaisesRegex(ServicePaused,'Correction budget exhausted'):
            sections811.compose(generate,root,fields,[dict(sources=[1,2,3])],'topic','Title','')
        self.assertEqual(len(prompts),5)
        self.assertEqual(len(list(root.glob('section-*.json'))),2)
        self.assertIn('Students may ask about training.',prompts[-1])
        self.assertIn('audience_mismatch',prompts[3])
        self.assertEqual(len(budget.read()['manuscripts'][budget.identity('topic')]['rounds']),2)

    def test_retry_binding(self):
        budget.bind('topic')
        fields = {'p0':dict(source_id=16, target_words=50, excerpt='In Canada, students may apply online.'),
                  'p1':dict(source_id=17, target_words=50, excerpt='Check the deadline.')}
        prompts = []
        replies = iter([{'p0':'Students may apply online.','p1':'Check the deadline.'},
                        {'p0':'In Canada, students must apply online.'},
                        {'p0':'In Canada, students may apply online.'}])

        def generate(prompt,stage):
            prompts.append(json.loads(prompt[prompt.index('{'):]))
            return next(replies)

        result = sections811.compose(generate,Path('.'),fields,[dict(sources=[16,17])],'topic','Title','')
        self.assertEqual(result['p1'],'Check the deadline.')
        self.assertEqual(prompts[0]['slots']['p0']['limits82411']['region'],['in canada'])
        self.assertEqual(prompts[1]['violations'][0]['code'],'geographic_scope_mismatch')
        self.assertEqual(prompts[2]['violations'][0]['source_id'],16)
        self.assertEqual(prompts[2]['violations'][0]['code'],'stronger_claim')
        self.assertEqual(list(prompts[2]['slots']),['p0'])

    def test_changed_condition_same_measure(self):
        self.assertEqual(repair824.reason('Wait 3 days after class.', 'Wait 3 days before class.'),
                         'condition_mismatch')

    def test_partial_patch_preserves_accepted_slot(self):
        budget.bind('topic')
        fields = {'p0':dict(source_id=1,target_words=40,excerpt='Students may apply.'),
                  'p1':dict(source_id=2,target_words=40,excerpt='Check the role.')}
        prompts = []
        replies = iter([dict(p0='Anyone can apply.',p1='This guarantees success.'),
                        dict(p0='Students can apply.',p1='This guarantees success.'),
                        dict(p1='Check the role.')])

        def generate(prompt, stage):
            prompts.append(json.loads(prompt[prompt.index('{'):]))
            return next(replies)

        result = sections811.compose(generate,Path('.'),fields,[dict(sources=[1,2])],'topic','Title','')
        self.assertEqual(result['p0'],'Students can apply.')
        self.assertEqual(list(prompts[-1]['slots']),['p1'])
        self.assertEqual(prompts[-1]['errors'],{'p1':'unsupported_effect'})
