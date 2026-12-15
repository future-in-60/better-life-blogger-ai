"""Simulated failures based on run IDs, not copies of unpublished drafts."""
import json
import unittest
from pathlib import Path
from unittest.mock import Mock,patch

import discovery813 as leads
import editorial83
import scope813 as sc
import targeted884 as research
import test_v884
from resilience import ServicePaused


class Meaning(unittest.TestCase):
    def setUp(self):
        test_v884.Research.setUp(self)

    def test_interview_49420597127(self):
        source='Practice for 10 minutes before the interview.'
        self.assertTrue(sc.conflict('Practice for 30 minutes.',source))
        self.assertTrue(sc.conflict('Each answer should last 10 minutes.',source))
        self.assertFalse(sc.conflict('Practice before your interview.',source))

    def test_untrusted_outline_cannot_add_scope(self):
        text='Students may write notes if invited, unless time is limited.'
        roles=sc.anchored('write notes | Students | at home | unless time is limited | must',text)
        self.assertEqual(roles,dict(core='write notes',audience='Students',exception='unless time is limited'))
        self.assertEqual(sc.anchored('make up facts',text),{})

    def test_resume_49421392202(self):
        source='For a drafting exercise, write three or four sentences about your work.'
        self.assertTrue(sc.conflict('Use two sentences.',source))
        self.assertTrue(sc.conflict('Use three or four sentences in your final resume.',source))
        self.assertFalse(sc.conflict('For this drafting exercise, write three to four sentences.',source))

    def test_scope_roundtrip_and_tampering(self):
        text='Students may write three or four sentences if invited, unless time is limited.'
        ev=[dict(excerpt=text)]
        root=Path('draft')
        fields={'p0':dict(source_id=0,excerpt=text)}
        sc.attach(root,fields,ev,False)
        saved=json.loads(json.dumps(fields))
        sc.attach(root,fields,ev,True)
        self.assertEqual(fields,saved)
        scope=fields['p0']['scope']
        self.assertEqual(scope['quantities'][0]['end'],'four')
        self.assertEqual(scope['markers']['exceptions'],['unless'])
        self.assertEqual(scope['markers']['strength'],['may'])
        self.assertEqual(scope['markers']['audience'],['Students'])
        self.assertEqual(scope['markers']['conditions'],['if'])
        (root/'outline.json').write_text(json.dumps(dict(slots=saved)))
        with self.assertRaises(ServicePaused):
            sc.attach(root,fields,[dict(excerpt='Different words')],True)

    def test_legacy_checkpoint_prompt(self):
        fields={'p0':dict(source_id=0,excerpt='old')}
        sc.attach(Path('draft'),fields,[],True)
        self.assertNotIn('scope',fields['p0'])

    def test_reader_notes_never_clear_rejection(self):
        notes={k:'Uncertain' for k in sc.DIMENSIONS}
        review=Mock(return_value=dict(status='HOLD',rejected=[0],blockers=['Changed purpose'],reader_notes=notes))
        draft=dict(body='<p>Unsupported text.</p>',evidence_log=[],title='Resume',question='How to write it?')
        result=editorial83.review(review,'',draft,[],[])
        self.assertEqual(result['reader_notes'],notes)
        self.assertEqual(result['status'],'HOLD')
        self.assertIn(sc.AUDIT,review.call_args.args[0])

    def test_claim_audit_cannot_clear_changed_object(self):
        from editorial86 import linked_claims
        from bs4 import BeautifulSoup
        nodes=[BeautifulSoup('<p><a href="https://a.edu/x">Link</a></p>','html.parser').p]
        ev=[dict(url='https://a.edu/x',excerpt='Practice for 10 minutes.')]
        with self.assertRaises(ServicePaused):
            linked_claims(nodes,dict(claims=[dict(block=0,source=0,claim='Your response should last 10 minutes.')]),ev)

    def test_depleted_49423170322(self):
        self.q=test_v884.Research.q
        self.pages={u:'\n'.join(x for x in p.splitlines() if x in self.lines[:13]) for u,p in self.pages.items()}
        test_v884.Research.seed(self)
        item=dict(question=self.q,curated=True,live85=self.pages,terms85=['study'])
        counts=research.potential(self.q,self.pages)
        self.assertFalse(counts['possible'])
        self.assertEqual(counts['verified'],13)
        url='https://new.edu/guide'
        page='\n'.join(self.lines[6:]+['Study your most recent mistakes by comparing the individual solutions with your notes from class.'])
        with patch('research.web_discover',return_value=[url,'https://spam.invalid/a']) as discover,patch('research.fetch',return_value=page) as fetch:
            session={}
            result=leads.replenish(item,counts,session)
            self.assertTrue(result['possible'])
            self.assertEqual(result['verified'],13)
            self.assertEqual(result['estimated_requests'],2)
            leads.replenish(dict(item,live85=self.pages),counts,session)
            discover.assert_called_once()
            fetch.assert_called_once()
        gen=Mock(side_effect=test_v884.Research.yes)
        rows=research.collect(self.q,item['live85'],gen,[])
        self.assertGreaterEqual(len(rows),15)
        self.assertEqual([x.args[1] for x in gen.call_args_list],['source_check','excerpts'])

    def test_no_unbounded_search(self):
        item=dict(question='test',curated=True,live85={})
        counts=dict(verified=13,possible=False,slots=2)
        with patch('research.web_discover',return_value=[]) as search:
            session={}
            for q in ['first','second']:
                leads.replenish(dict(item,question=q),counts,session)
            leads.replenish(item,dict(counts,pending=2),{})
            leads.replenish(item,dict(counts,possible=True),{})
            leads.replenish(dict(item,curated=False),counts,{})
            search.assert_called_once()

    def test_scoped_prompt_and_saved_section(self):
        from sections811 import compose
        text='Students may practice answering questions with friends.'
        bad='guaranteed job offer'
        plan=[dict(heading='Practice',sources=[0],points={'0':bad})]
        root=Path('draft')
        ev=[dict(excerpt=text)]
        fields=dict(p0=dict(source_id=0,planned_detail=bad,excerpt=text,target_words=55))
        sc.attach(root,fields,ev,False)
        def send(prompt,stage):
            self.assertNotIn(bad,prompt)
            self.assertIn(text,prompt)
            self.assertIn(sc.RULES,prompt)
            return dict(p0=text)
        compose(send,root,fields,plan,'question','title','rules')
        saved=json.loads(json.dumps(fields))
        sc.attach(root,saved,ev,True)
        self.assertEqual(compose(None,root,saved,plan,'question','title','rules'),dict(p0=text))

    def test_missing_new_scope_does_not_downgrade(self):
        Path('outline.json').write_text(json.dumps(dict(slots=dict(p0=dict(scope={})))))
        with self.assertRaisesRegex(ServicePaused,'Missing evidence scope'):
            sc.attach(Path('.'),{},[],True)

    def test_support_verdict_scope(self):
        from repair887 import support_result
        prompt='Check '+json.dumps(dict(b17_s6=dict(text='Rest.',excerpt='Seek urgent help.')))
        for raw in ('{}','{"b17_s6":"wrong_scope"}','{"b17_s6":"uncertain"}',
                    '{"b17_s6":"uncertain","b17_s6":"entailed"}'):
            with self.assertRaises(ServicePaused):
                support_result(prompt,raw)
        self.assertEqual(support_result(prompt,'{"b17_s6":"entailed"}')['excerpts'],['b17_s6'])

    def test_extend_only_omitted(self):
        import grounded89 as g
        plan=[dict(heading='Heading',sources=list(range(i,14,4))) for i in range(4)]
        prompt=g.OUTLINE+json.dumps(dict(question='q',sources=[dict(id=i) for i in range(15)],
                 previous=plan,omitted=[14],extend=True,plan_points=True))
        self.assertEqual(set(g.outline_schema(prompt)['required']),{'point_14','source_14'})
        for target,n in [('omit',14),('third',15)]:
            result=g.outline_result(prompt,json.dumps(dict(point_14='New condition',source_14=target)))
            self.assertEqual(sum(len(x['sources']) for x in result['sections']),n)
            self.assertEqual(result['sections'][0],plan[0])

    def test_post_outline_reserve(self):
        import os
        key=os.getenv('GITHUB_RUN_ID','local')+'/'+os.getenv('GITHUB_RUN_ATTEMPT','1')
        state=dict(runs={key:[11,9]},stages=dict(excerpts=292))
        with patch.object(research.budget,'read',return_value=state):
            self.assertFalse(research.depth_budget('iron'))
            self.assertTrue(research.depth_budget('iron',outlined=True))
            state['runs'][key][0]=13
            self.assertFalse(research.depth_budget('iron',outlined=True))
