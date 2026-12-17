"""Offline examples, not quotations from the historical runs."""
import json
import unittest
from unittest.mock import patch

import audit895
import evidence818
import inventory820
import precision822 as p
import review822
import targeted884
import test_v818
import topic814
from batch841 import batches

Q='How can individuals maintain respectful communication and match their body language during difficult conversations?'
GOOD=[
    'When a conversation becomes tense, pause before responding to the other person.',
    'Ask the speaker to clarify what they meant before drawing conclusions.',
    'Eye contact can vary across cultures, so avoid making assumptions about intent.',
    'Listen to the other person without interrupting while they explain their concerns.',
    'If you disagree, paraphrase what you heard and ask whether you understood correctly.',
    'Check whether your tone of voice matches the words you are using.',
]
NOISE=[
    'When community groups plan language courses, use the application portal.',
    'Related resources for communication and body language: check the navigation menu.',
    'Use the language settings to maintain the body of this document.',
    'When toddlers have difficult conversations, ask your child to name a feeling.',
    'The conference on respectful communication and body language starts on Monday.',
    'Check community notices before the next language class begins.',
]


class Precision(unittest.TestCase):
    setUp=test_v818.Research.setUp

    def test_rank_actions_above_noise(self):
        pairs=[(list(self.pages)[i%3],t) for i,t in enumerate(NOISE+GOOD)]
        self.assertEqual({t for _,t in review822.direct(Q,pairs)},set(GOOD))
        self.assertEqual({t for _,t in inventory820.high_signal(Q,pairs,[])[:6]},set(GOOD))

    def test_qualifiers_retained(self):
        same='Restate what they said in your own words.'
        extra='If the speaker asks for clarification, paraphrase their words.'
        pairs=[('a',same),('b',extra)]
        self.assertEqual(list(p.novel(pairs,[dict(excerpt='Paraphrase their words.')])),pairs[1:])
        self.assertEqual(p.score(Q,'When the speaker is upset, pause before responding.'),3)
        self.assertEqual(p.score('How can adults talk to children during difficult conversations?',NOISE[3]),3)

    def test_lookup_without_rewriting_sources(self):
        previous=dict(verified=[dict(url='https://a.edu/post',excerpt=GOOD[0])],
                      seen=[('https://a.edu/post',GOOD[1])])
        pages={'https://a.edu/post':'\n'.join(GOOD),'https://b.edu/post':'\n'.join(GOOD[2:])}
        before=json.dumps(previous)
        urls,count=p.supplemental(dict(question=Q),pages,previous)
        self.assertEqual((urls,count),(['https://b.edu/post'],4))
        self.assertEqual(before,json.dumps(previous))

    def test_no_reopening_from_repeated_material(self):
        from budget82 import identity,atomic
        task=dict(question=Q,urls=[],terms85=['communication','language'],guide='auto1')
        row=dict(task=task,verified=12,orgs=4,origin='live',state='EXHAUSTED',run='1')
        page='\n'.join(GOOD+NOISE)
        old=dict(verified=[dict(url='https://a.edu/x',excerpt=t) for t in GOOD])
        path=targeted884.ROOT/identity(Q)/'current.json'
        atomic(path,old)
        with patch.object(targeted884,'priorities',return_value={Q}):
            topic814.broaden({'a':row},{'https://b.edu/y':page},[])
            self.assertEqual(row['state'],'EXHAUSTED')
            old['verified']=old['verified'][:2]
            atomic(path,old)
            topic814.broaden({'a':row},{'https://b.edu/y':page},[])
            self.assertEqual(row['state'],'DISCOVERED')
            self.assertEqual(row['verified'],12)
            self.assertEqual(json.loads(path.read_text()),old)

    def test_full_paragraph_and_audit_ids(self):
        page='\n'.join(GOOD+NOISE)
        task=dict(question=Q,guide='auto1',terms85=['communication','language'])
        with patch.object(topic814,'tasks',return_value=[task]):
            pairs=targeted884.ranked(Q,{'https://a.edu/x':page},[],set(),whole=True)
        self.assertTrue(set(GOOD)<={t for _,t in pairs})
        entries={str(i):pair for i,pair in enumerate(pairs,1)}
        group,prompt=next(batches(Q,entries,audit895.VERDICT_PREFIX+review822.POLICY,
            contexts=targeted884.original_paragraphs({'https://a.edu/x':page},entries)))
        self.assertEqual(group,entries)
        self.assertEqual(audit895.payload(prompt)['documents']['https://a.edu/x'],
                         {k:v[1] for k,v in entries.items()})

    def test_scope_filter_and_catalogue(self):
        self.assertFalse(p.dialogue_lead(Q,'parenting teens communication'))
        self.assertFalse(p.dialogue_lead(Q,'dementia communication'))
        index={}
        inventory820.prior_sources(dict(question=Q,category='Relationships'),index)
        self.assertTrue(any('conflict-resolution' in u for u in index))

    def test_topic_and_audience_boundaries(self):
        self.assertFalse(p.intent('How can I listen to music at home?')[1])
        self.assertGreaterEqual(p.score(Q,'Be patient and listen to the speaker before responding.'),2)
        self.assertEqual(p.score(Q,'Ask a patient to discuss treatment options with a doctor.'),0)
        self.assertGreaterEqual(p.score(Q,'If you feel angry, pause before responding.'),2)

    def test_replay_matches_hashes_without_promoting_disputed_passages(self):
        from replay822 import snapshot
        pairs=[['https://a.edu/x',NOISE[0]],['https://b.edu/x',GOOD[0]]]
        a,b=map(audit895.digest,pairs)
        record=dict(question=Q,keys={},seen=pairs,pending={},verified=[],events=[
            dict(stage='source_check',status='response',decisions={a:'irrelevant',b:'supported'},review_ids=[a]),
            dict(stage='excerpts',status='response',decisions={b:'supported'})])
        record['pending_sha256']=audit895.pending_digest(record)
        record['verified_sha256']=audit895.digest([])
        self.assertEqual(snapshot(record),dict(flag_irrelevant=1,flag_still_high=0,
            audited_supported=1,supported_lower_rank_risk=0))
        self.assertEqual(record['verified'],[])
        pairs[0][1]='changed'
        with self.assertRaises(ValueError):
            snapshot(record)
