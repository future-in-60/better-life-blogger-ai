"""Read-only Ready history provenance against isolated stock fixtures."""
import json
from pathlib import Path
import unittest
import test_checkpoint_diagnostic as fixtures
import checkpoint_diagnostic as d


class History(unittest.TestCase):
    setUp = fixtures.Forensics.setUp
    make = fixtures.Forensics.make
    report = fixtures.Forensics.report

    def event(self, run, reason='insufficient evidence', stage='research'):
        d.queue87.enqueue(dict(question=self.q,stage=stage),run,reason)

    def test_run_directories(self):
        self.make()
        self.event('201')
        self.save(Path('checkpoint/held/202-1/pending-auto.json'),dict(question=self.q,stage='writing'))
        self.save(Path('checkpoint/recovery86/203/progress.json'),
                  dict(draft=dict(question=self.q,body='NEVER PRINT'),stage='photos'))
        r=self.report()
        self.assertTrue(r['hold'])
        self.assertEqual(r['first_rejection'],'blocked_question')
        self.assertEqual(r['contributors'],2)
        self.assertFalse(r['self_history_removed'])
        self.assertEqual({x['source'] for x in r['records']},{'queue87','held','recovery86'})
        self.assertNotIn('NEVER PRINT',json.dumps(r))

    def test_two_misses(self):
        self.make()
        self.event('11')
        self.event('12')
        r=self.report()
        self.assertTrue(r['self_history_removed'])
        self.assertTrue(r['legacy_exact'])
        self.assertEqual(r['contributors'],0)
        self.assertEqual(r['final_decision'],'LOCAL_PASS')
        self.assertEqual(len(r['records']),2)

    def test_mixed(self):
        self.make()
        self.event('11')
        self.event('12','in progress')
        r=self.report()
        self.assertTrue(r['protected'] and r['legacy_exact'])
        self.assertFalse(r['self_history_removed'])
        self.assertEqual(r['contributors'],1)
        self.assertEqual(r['first_rejection'],'blocked_question')
        self.assertIn('in progress',d.summary(r))

    def test_unclassified(self):
        self.make()
        self.event('54','private_api_secret')
        self.save(Path('checkpoint/queue87')/self.key/'55.json',dict(question=self.q))
        r=self.report()
        self.assertNotIn('private_api_secret',json.dumps(r))
        self.assertEqual(r['contributors'],2)
        self.assertTrue(all(x['created'] is None for x in r['records']))
        self.assertEqual(r['first_rejection'],'blocked_question')

    def test_matching_diagnostic_shape_not_live_reasons(self):
        self.make()
        self.event('11','in progress')
        self.event('12','archived')
        before=d.tree(Path('checkpoint'))
        r=self.report()
        self.assertEqual(r['research_events'],2)
        self.assertTrue(r['protected'] and r['legacy_exact'])
        self.assertFalse(r['research_miss'] or r['self_history_removed'])
        self.assertEqual(r['first_rejection'],'blocked_question')
        self.assertEqual(r['before'],before)
        self.assertEqual(r['after'],before)
        self.assertEqual(len(json.loads(d.summary(r).split(' ',1)[1])['sources']),2)

    def test_writing_and_approval(self):
        self.make()
        self.event('31')
        self.event('32','HOLD','writing')
        self.save(d.queue87.APPROVALS,[dict(question=self.q)])
        r=self.report()
        self.assertTrue(r['hold'])
        self.assertEqual(r['contributors'],2)
        self.assertEqual(r['first_rejection'],'approved_question')

    def test_independent_stops(self):
        self.make()
        self.event('31')
        self.save(d.ROOT/'claimed'/self.path.name,{})
        self.save(d.ROOT/'hold'/self.path.name,{})
        r=self.report()
        self.assertFalse(r['protected'])
        self.assertEqual(r['first_rejection'],'photo_hold')
        self.assertIn('claimed',r['additional'])

    def test_topics_and_pending(self):
        self.make()
        self.event('31')
        self.save(Path('checkpoint/topics.json'),[dict(question=self.q)])
        r=self.report()
        self.assertFalse(r['protected'])
        self.assertTrue(r['history_block'])
        self.assertEqual(r['first_rejection'],'blocked_question')
        self.assertEqual(r['contributors'],0)
        notice=json.loads(d.summary(r).split(' ',1)[1])
        self.assertTrue(notice['sources'][0]['blocks_exact'])
        self.assertEqual(notice['sources'][0]['source'],'topics')
        self.assertFalse(notice['sources'][1]['blocks_exact'])
        self.save(Path('checkpoint/pending-auto.json'),dict(question=self.q,stage='research'))
        self.assertEqual(self.report()['contributors'],1)

    def test_explicit_hold_status_with_research_stage(self):
        self.make()
        self.save(Path('checkpoint/queue87')/self.key/'77.json',
                  dict(question=self.q, stage='research', status='HOLD', reason='archived'))
        r=self.report()
        self.assertTrue(r['hold'])
        self.assertTrue(r['protected'])
        self.assertEqual(r['first_rejection'],'blocked_question')

    def test_key_mismatch(self):
        self.make()
        self.save(Path('checkpoint/queue87')/('0'*64)/'99.json',
                  dict(question=self.q,stage='research',reason='insufficient evidence'))
        r=self.report()
        self.assertEqual(r['contributors'],1)
        self.assertEqual(r['records'][0]['condition'],'path_mismatch')
        self.assertEqual(r['first_rejection'],'blocked_question')

    def test_legacy_guides(self):
        self.make()
        task=next(t for t in d.load(Path(d.queue87.__file__).with_name('tasks82.json'))
                  if t['guide'] in d.queue87.LEGACY.values())
        traces=[]
        blocked=d.queue87.blocked(research_history=set(),trace=lambda *a:traces.append(a))
        self.assertEqual(blocked,d.queue87.blocked(research_history=set()))
        self.assertIn(task['question'],blocked)
        self.assertTrue(any(t[0]==task['question'] and t[-1]=='legacy_guide' for t in traces))

    def test_research_hold_and_draft(self):
        self.make()
        self.event('41','prewriting photo or budget HOLD')
        self.save(Path('checkpoint/queue87')/self.key/'42.json',
                  dict(question=self.q,stage='research',reason='insufficient evidence',
                       draft={'body':'confidential'}))
        r=self.report()
        self.assertEqual(r['contributors'],2)
        self.assertTrue(r['hold'])
        self.assertIn('draft_present',{x['condition'] for x in r['records']})
        self.assertNotIn('confidential',d.summary(r))

    def test_expiry_and_provenance(self):
        self.make()
        self.event('11')
        r=self.report(now=d.load(self.path)['payload']['created']+d.TTL)
        self.assertEqual(r['first_rejection'],'expired_or_future')
        self.assertEqual(r['records'][0]['run'],'11')

    def test_bounded_summary(self):
        self.make()
        for i in range(8):
            self.event(str(i))
        self.event('21','archived')
        r=self.report()
        notice=json.loads(d.summary(r).split(' ',1)[1])
        self.assertEqual(len(r['records']),9)
        self.assertTrue(notice['sources'][0]['contributes'])
        self.assertEqual(notice['omitted_records'],3)


class Process(unittest.TestCase):
    setUp=fixtures.base.Lifecycle.setUp

    def test_two_research_misses_enter_writer(self):
        from unittest.mock import patch
        original=d.queue87.enqueue
        def pair(state,run,reason):
            original(state,run,reason)
            original(state,'older',reason)
        with patch.object(d.queue87,'enqueue',pair):
            fixtures.base.Lifecycle.transfer(self,'research')
