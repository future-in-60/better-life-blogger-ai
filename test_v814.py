import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from bs4 import BeautifulSoup
import topic814 as t
import grounded89


class Discovery(unittest.TestCase):
    def setUp(self):
        self.index={f'https://school{i}.edu/tips/watercolor-painting':'watercolor painting' for i in range(4)}
        self.folder=TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.pool=Path(self.folder.name)/'pool.json'

    def test_org_threshold_and_history(self):
        self.assertFalse(t.clusters(dict(list(self.index.items())[:2])))
        pool={}
        self.assertFalse(t.refill(self.index,pool,[dict(title='A first lesson in watercolor painting')]))
        keys=t.refill(self.index,pool,[])
        self.assertTrue(keys)
        self.assertEqual(pool[keys[0]]['state'],'DISCOVERED')
        self.assertFalse(t.refill(self.index,pool,[]))

    def test_private_urls_never_collected(self):
        with patch.dict(os.environ,GITHUB_ACTIONS='true',EDITOR_MODE='AUTO'),patch.object(t,'_links',{}):
            soup=BeautifulSoup(''.join(f'<a href="{x}">Watercolor painting</a>' for x in
                ['/painting','https://untrusted.example/painting','/account','/abc?private=true','/article#token']), 'html.parser')
            t.capture('https://school.edu/main',soup)
            self.assertEqual(list(t._links),['https://school.edu/painting'])

    def test_persisted_distinct_stages(self):
        with patch.object(t,'POOL',self.pool):
            pool={}
            key=t.refill(self.index,pool,[])[0]
            t.atomic(self.pool,pool)
            t.update(key,'SOURCE_CHECKED',hosts=4)
            t.update(key,'RESEARCHABLE',verified=0,usable=3)
            self.assertEqual(t.load(t.POOL)[key]['verified'],0)
            self.assertEqual(t.tasks()[0]['category'],'Hobbies')
            t.update(key,'RESEARCHING',run=os.getenv('GITHUB_RUN_ID','local'))
            row=t.load(t.POOL)[key]
            self.assertEqual(row['run'],row['events'][-1]['run'])
            t.update(key,'EXHAUSTED')
            t.update(key,'APPROVED')
            self.assertEqual(t.load(t.POOL)[key]['state'],'EXHAUSTED')

    def test_supplement_only_missing(self):
        offered=[dict(id=i,url=f'https://school{i%2 if i<15 else 2}.edu/notes',excerpt=f'Item {i} '+chr(65+i)*12+' instructions about cleaning a brush carefully before painting a new layer of color.') for i in range(16)]
        def generate(prompt,stage):
            data=json.loads(prompt[prompt.index('{"question":'):])
            if not data.get('extend'):
                return dict(sections=[dict(heading='Brush cleaning',sources=list(range(i,15,4))) for i in range(4)])
            self.assertEqual(data['omitted'],[15])
            self.assertIn('first',data['lexical_hints']['15'])
            data['previous'][3]['sources'].append(15)
            return dict(sections=data['previous'])
        with patch('targeted884.depth_budget',return_value=True),patch('grounded89.sufficient',return_value=True):
            plan=grounded89.evidence_plan(generate,'','q',{},offered)
            self.assertEqual(plan[3]['sources'],[3,7,11,15])

    def test_scene_priority_without_metadata_approval(self):
        from photos import priority_phrases
        result=priority_phrases([('plate',0),('family meal',1),('family',2)],'How can I prepare a family meal?')
        self.assertEqual(result[0],('family meal',1))
        self.assertEqual(len(result),3)

    def test_replenish_only_with_live_sources(self):
        pool={}
        key=t.refill(self.index,pool,[])[0]
        row=pool[key]
        row.update(state='EXHAUSTED',verified=10,run='prior')
        fresh='https://another.edu/practical'
        with patch('targeted884.priorities',return_value={row['task']['question']}):
            t.broaden(pool,{fresh:'one unrelated page'},[])
            self.assertEqual(row['state'],'EXHAUSTED')
            text='\n'.join(f'Watercolor painting step {i} uses a different shade. Check the paper and allow the pigment to dry thoroughly before continuing.' for i in range(7))
            t.broaden(pool,{fresh:text},[])
            self.assertIn(fresh,row['task']['urls'])
            self.assertEqual(row['state'],'DISCOVERED')
            self.assertEqual(row['verified'],10)

    def test_public_inventory_respects_robots_and_host(self):
        from unittest.mock import MagicMock
        def response(text):
            obj=MagicMock()
            obj.__enter__.return_value=obj
            obj.status_code=200
            obj.iter_content.return_value=[text.encode()]
            return obj
        policy='User-agent: *\nDisallow: /private/\nSitemap: https://school.edu/index.xml'
        body=''.join(f'<loc>https://{s}</loc>' for s in ['school.edu/music','school.edu/private/painting','foreign.edu/painting','school.edu/painting?id=token'])
        with patch('requests.get',side_effect=[response(policy),response(body)]):
            self.assertEqual(t.sitemap('school.edu'),{'https://school.edu/music':'music'})

    def test_proposal_cannot_invent_or_approve_sources(self):
        pages=[(url,['school','title',['painting','brush'],10]) for url in self.index]
        idea=dict(question='How can I clean a brush between painting sessions?',category='Hobbies',
                  terms=['brush','painting','invented'],photos=['brush','paint','brushes'],ids=[0,1,2])
        pool={}
        self.assertFalse(t.accept([dict(idea,ids=[0,1,999])],pages,pool,[],['Hobbies']))
        key=t.accept([idea],pages,pool,[],['Hobbies'])[0]
        self.assertEqual(pool[key]['state'],'DISCOVERED')
        self.assertEqual(pool[key]['task']['terms85'],['brush','painting'])
        self.assertFalse(t.accept([idea],pages,pool,[],['Hobbies']))

    def test_trim_preserves_rare_institution_and_headings(self):
        rows=[dict(id=i,url='https://school'+str(i if i>=18 else 0)+'.edu/facts') for i in range(20)]
        prompt=json.dumps(dict(question='q',sources=rows))
        result={name:name for name in grounded89.SECTIONS}
        result['opening_source']='source_0'
        for i in range(20):
            result['source_'+str(i)]=grounded89.SECTIONS[i%4]
        selected=grounded89.outline_result(prompt,json.dumps(result))['sections']
        ids=[i for s in selected for i in s['sources']]
        self.assertEqual(len(ids),18)
        self.assertTrue({0,18,19}<=set(ids))

    def test_hold_intent_survives_an_extra_clause(self):
        held=next(task for task in t.tasks_from_catalogue() if task['guide']=='routine')
        self.assertTrue(t.related('How can you build a regular exercise habit and structure daily physical activity?', [held]))

    def test_same_focus_before_research(self):
        prior=[dict(title='How to Grow Strawberries and Choose Plants')]
        row=dict(task=dict(question='Which pots are best?'),subject='strawberry plants fruit')
        self.assertTrue(t.same_focus(row,prior,{}))
        self.assertFalse(t.same_focus(dict(row,subject='photography lenses'),prior,{}))

    def test_overlap_veto_only_for_known_fresh_ids(self):
        pool={'new':dict(state='DISCOVERED'),'saved':dict(state='RESEARCHABLE',run='prior'),'approved':dict(state='APPROVED')}
        self.assertEqual(t.exclude_overlaps(['new','missing','saved','approved'],set(pool),pool),['new'])
        self.assertEqual(pool['new']['state'],'DUPLICATE')
        self.assertEqual(pool['saved']['state'],'RESEARCHABLE')
        self.assertEqual(pool['approved']['state'],'APPROVED')

    def test_lacking_institutions_stays_out_of_pool(self):
        pages=[(url,['school','title',['painting','brush'],10]) for url in self.index]
        idea=dict(question='How can I clean a brush between painting sessions?',category='Hobbies',
                  terms=['brush','painting'],photos=['brush','paint','brushes'],ids=[0,1])
        self.assertEqual(t.accept([idea],pages,{},[],['Hobbies']),[])
