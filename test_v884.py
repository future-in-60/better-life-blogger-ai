import json
import os
import tempfile
import unittest
from unittest.mock import Mock, patch
import targeted884 as t
import queue87
import pipeline84


class Research(unittest.TestCase):
    q = 'How can students plan focused study sessions?'

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir,os.getcwd())
        os.chdir(tmp.name)
        self.lines = ['Study '+s for s in (
            'with a partner who can quiz you on challenging course concepts after class.',
            'in a quiet room where conversations and music will not interrupt your concentration.',
            'the most difficult topics first while your energy levels are still high.',
            'notes can include a running list of questions to discuss with your instructor.',
            'plans should allow time for unexpected changes in work schedules and family obligations.',
            'groups can divide a large chapter into sections and teach each other the material.',
            'for an exam by recalling key terms without looking at the textbook definitions.',
            'sessions benefit from clear goals such as finishing a specific set of practice problems.',
            'materials are easier to find if you keep them together in one folder.',
            'past assignments to identify common mistakes before moving to the next lesson.',
            'breaks give learners an opportunity to stand up and stretch between demanding tasks.',
            'progress can be tracked by marking completed readings on a weekly calendar.',
            'habits take practice so choose a consistent time that fits around your commitments.',
            'a diagram by drawing it from memory and comparing it with the original illustration.',
            'distractions from mobile devices can be reduced by disabling notifications during reading.')]
        self.pages = {'https://'+u+'.edu/article':'\n'.join(self.lines[i::3]) for i,u in enumerate('abc')}

    def seed(self,n=13):
        for u,p in self.pages.items():
            key,_ = t.db.lookup(self.q,u,p,os.getenv('GEMINI_MODEL','default'))
            t.db.store(key,self.q,u,[s for s in self.lines[:n] if s in p])

    @staticmethod
    def yes(prompt,stage):
        docs = json.loads(prompt[prompt.index('{'):])['documents']
        return dict(status='READY FOR REVIEW',blockers=[],excerpts=[k for d in docs.values() for k in d]+['999'])

    def test_thirteen_plus_two(self):
        self.seed()
        gen = Mock(side_effect=self.yes)
        rows = t.collect(self.q,self.pages,gen,[])
        self.assertEqual(len(rows),15)
        self.assertTrue(t.r.sufficient(rows))
        self.assertEqual(gen.call_count,2)
        self.assertNotIn(self.lines[0],gen.call_args_list[0].args[0])
        self.assertEqual(len(t.collect(self.q,self.pages,None,[])),15)

    def test_interrupted_audit(self):
        self.seed()
        def fail(prompt,stage):
            if stage=='excerpts':
                raise RuntimeError('503')
            return self.yes(prompt,stage)
        with self.assertRaisesRegex(RuntimeError,'503'):
            t.collect(self.q,self.pages,fail,[])
        gen = Mock(side_effect=self.yes)
        self.assertEqual(len(t.collect(self.q,self.pages,gen,[])),15)
        self.assertEqual([c.args[1] for c in gen.call_args_list],['excerpts'])

    def test_no_duplicate_or_menu(self):
        u = next(iter(self.pages))
        self.pages[u]+='\n'+self.lines[-1]+'\nStudy resources back to top and navigation links\nRecipes for delicious cakes served at summer parties.'
        self.assertEqual(len(t.ranked(self.q,self.pages,[],set())),15)

    def test_budget(self):
        self.seed()
        with patch.object(t,'remaining',return_value=(11,1)):
            self.assertEqual(len(t.collect(self.q,self.pages,None,[])),13)

    def test_two_institutions(self):
        self.pages.popitem()
        self.assertFalse(t.collect(self.q,self.pages,None,[]))

    def test_no_reuse_for_another_question(self):
        self.seed(15)
        self.assertFalse(t.collect('How to cook beans?',self.pages,None,[]))

    def test_rejected_audit_is_not_promoted_or_repeated(self):
        self.seed()
        def partial(prompt,stage):
            return self.yes(prompt,stage) if stage=='source_check' else dict(excerpts=['1','1','999'])
        self.assertEqual(len(t.collect(self.q,self.pages,partial,[])),14)
        self.assertEqual(len(t.collect(self.q,self.pages,None,[])),14)

    def test_real_drafts_still_blocked(self):
        self.seed()
        path = queue87.ROOT/'held/r/pending-auto.json'
        t.budget.atomic(path,dict(question=self.q,stage='research'))
        self.assertNotIn(self.q,queue87.blocked(t.priorities()))
        self.assertNotIn(self.q,pipeline84.held())
        t.budget.atomic(path,dict(question=self.q,stage='research',draft={'body':'existing'}))
        self.assertIn(self.q,queue87.blocked(t.priorities()))
        self.assertIn(self.q,pipeline84.held())

    def test_short_last_attempt_does_not_replace_better_draft(self):
        from writer import compose
        from quality import audit
        evidence=[dict(id=i,url='https://'+str(i%3)+'.edu/page',excerpt=s)
                  for i,s in enumerate(self.lines)]
        lengths=iter([420,350,290,455])
        def gen(prompt,stage):
            n=next(lengths)
            ids=range(8) if n!=455 else range(7,15)
            return dict(status='READY FOR REVIEW',body='<p>'+('word '*n)+'</p>',
                        evidence_log=[dict(source_id=i,claim='test') for i in ids],blockers=[])
        draft=compose(gen,'',dict(brief=self.q),evidence,{})
        self.assertEqual(audit(draft['body'],[])['words'],875)

    def test_short_draft_needs_supported_supplement(self):
        from supplement86 import expand, ServicePaused
        evidence=[dict(url='https://'+str(i%3)+'.edu/page',excerpt=s)
                  for i,s in enumerate(self.lines)]
        draft=dict(body='<h2>First</h2><h2>Second</h2><h2>Third</h2><p>'+('word '*626)+'</p>',
                   question=self.q,evidence_log=evidence)
        with self.assertRaises(ServicePaused):
            expand(lambda *_:dict(parts=[]),draft,evidence)
        parts=[dict(source=i,text=self.lines[i]) for i in range(4)]
        with self.assertRaises(ServicePaused):
            expand(lambda *_:dict(parts=parts),draft,evidence)
        self.assertEqual(len(draft['evidence_log']),15)

    def test_unspent_is_not_a_failed_manuscript(self):
        with patch.object(t,'remaining',return_value=(11,1)):
            self.assertFalse(t.collect(self.q,self.pages,None,[]))
        self.assertIn(self.q,t.priorities())
        queue87.enqueue(dict(question=self.q,stage='review'),'123','blocked')
        self.assertIn(self.q,queue87.blocked(t.priorities()))
