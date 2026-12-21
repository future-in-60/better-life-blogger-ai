"""Invented instructions, URLs, image results and model replies. No real evidence."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import engine8
import feasibility85
import supply823
import topic814

CASES = {
    'camera tripod': ('Hobbies','How can I set up a camera tripod for outdoor photography?',
        ['spread the legs fully on level ground','tighten each leg lock before mounting equipment',
         'align the quick release plate with the socket','keep the centre column low in a breeze',
         'orient one leg downhill on a slope','inspect the rubber feet for embedded grit',
         'check the rated load before adding a long lens','use the bubble level to straighten the horizon',
         'route cables away from the paths people use','hang ballast only from an approved attachment',
         'shield the lens from stray light during a long exposure','choose a remote shutter for slow exposures',
         'adjust the pan tension for a smooth tracking shot','remove the equipment before carrying the stand',
         'dry each telescoping section before packing it away']),
    'closet shelves': ('Lifestyle','How can I organize closet shelves for easy daily access?',
        ['measure the usable depth with the door shut before buying storage boxes','place everyday items within comfortable reach',
         'keep heavy bags near the floor so they can be lifted safely','reserve the top row for seasonal clothing',
         'label the front of each opaque container','fold sweaters flat to protect the shoulders',
         'leave clearance for the door hinges','sort matching linens by bed size',
         'separate footwear from clean fabrics','check the load rating before stacking boxes',
         'use dividers to keep small piles upright','allow damp towels to dry before storage',
         'keep a separate basket for items awaiting repair','rotate winter accessories when the season changes',
         'leave space for returning freshly washed clothes']),
    'practice journal': ('Personal Growth','How can a practice journal help me track musical progress?',
        ['write a specific goal for the next session','mark the exact measure where mistakes recur',
         'record a baseline tempo before increasing speed','describe how the passage sounds at a slower pace',
         'list the exercises assigned by a teacher','note any changes to your fingering',
         'compare a recording with the previous attempt','schedule a break between difficult passages',
         'track how long each exercise actually takes','use separate columns for rhythm and pitch',
         'highlight one improvement at the end of each week','summarize feedback from a rehearsal partner',
         'add a reminder to revisit neglected pieces','describe which warmup felt most useful',
         'choose the next piece based on the skill you want to develop'])
}


class Discovery(unittest.TestCase):
    def setUp(self):
        root=self.enterContext(tempfile.TemporaryDirectory())
        self.addCleanup(os.chdir,os.getcwd())
        os.chdir(root)
        self.enterContext(patch.dict(os.environ,EDITOR_MODE='AUTO',RESEARCH_STOCK='true',
                                     GITHUB_ACTIONS='true',GITHUB_RUN_ID='823',STRICT_CATEGORY='false'))
        self.pages={}
        for n,(pair,(_,_,steps)) in enumerate(CASES.items()):
            for i in range(3):
                lines=[f'When using the {pair}, {s}.' for s in steps[i::3]]
                context=[
                    'Tripod load ratings refer to the combined weight of the camera body and the attached lens.',
                    'Shelving depth and door clearance vary across built-in wardrobes and freestanding storage furniture.',
                    'A session log provides a written history of the repertoire covered across successive music lessons.'
                ][n]
                lines.extend([context,'The examples here describe a personal setup for a single individual working at home.',
                              'The illustrations accompanying these instructions show the relevant parts in greater detail.'])
                self.pages[f'https://fixture{i}.edu/topic{n}']='\n'.join(lines)

    def test_stock_auto_registers_distinct_questions_without_approval(self):
        def reply(prompt,stage):
            self.assertEqual(stage,'topic814')
            payload=json.loads(prompt[prompt.index('{"categories"'):])
            ideas=[]
            for label,examples in payload['passages'].items():
                pair=next(key for key in CASES if set(key.split())==set(label.split()))
                cat,q,_=CASES[pair]
                ideas.append(dict(question=q,category=cat,ids=list(map(int,examples)),
                                  terms=pair.split(),photos=[pair,*pair.split()]))
            return dict(ideas=ideas,overlaps=[])
        for name,value in [('auto82.rank',[]),('evidence818.supply',[]),('supply819.shared_pages',[]),
                           ('topic814.expand',set()),('budget82.bind',None),('auto82.excluded',[])]:
            self.enterContext(patch(name,return_value=value))
        self.enterContext(patch('topic814.sample',side_effect=lambda memo:memo.update(self.pages)))
        leads=[(str(i),dict(source=str(i))) for i in range(6)]
        self.enterContext(patch('feasibility85.pictures',return_value=leads))
        self.enterContext(patch('feasibility85.usable',return_value=leads[:3]))
        portfolio=self.enterContext(patch('research893.portfolio',return_value=[]))
        engine8.choose(reply,[],{},stock_only=True)
        candidates=portfolio.call_args.args[0]
        self.assertEqual(len(candidates),3)
        for item in candidates:
            self.assertEqual(item['usable'],3)
            self.assertEqual(len(item['live85']),3)
        pool=topic814.load(topic814.POOL)
        self.assertEqual({r['task']['question'] for r in pool.values()},{v[1] for v in CASES.values()})
        self.assertTrue(all('verified' not in r for r in pool.values()))
        reports=[json.loads(x) for x in Path('output/source-funnel823.jsonl').read_text().splitlines()]
        groups=[x for x in reports if x['stage']=='potential']
        self.assertEqual(len(groups),3)
        for g in groups:
            self.assertEqual(g['count'],15)
            self.assertEqual(len({s['url'] for s in g['sources']}),3)
            for s in g['sources']:
                self.assertIn(s['paragraph'],[supply823.digest(t) for t in self.pages[s['url']].splitlines()])
        self.assertFalse(any(json.loads(Path('output/research-stock.json').read_text()).values()))

    def test_mirrors_or_missing_photos_cannot_seed_groups(self):
        pages=topic814.briefs(self.pages)
        with patch('feasibility85.pictures',return_value=[]):
            self.assertFalse(supply823.bundles(pages,self.pages,{},[],{})[0])
        copies=dict.fromkeys(self.pages,next(iter(self.pages.values())))
        with patch('feasibility85.pictures',side_effect=AssertionError):
            self.assertFalse(supply823.bundles(topic814.briefs(copies),copies,{},[],{})[0])

    def test_auto_bridge_checks_actual_text(self):
        item=dict(guide='mock',category='Hobbies',question=CASES['camera tripod'][1],
                  terms85=['camera','tripod','outdoor'])
        pages={k:v for k,v in self.pages.items() if k.endswith('topic0')}
        pages={k:v+'\n'+('Extra background about equipment. '*15) for k,v in pages.items()}
        third=list(pages)[-1]
        two=dict(list(pages.items())[:2])
        with patch('research.fetch',return_value='') as fetch:
            result=supply823.third(item,two,{third:pages[third]},[],{})
            self.assertEqual(result[1]['hosts'],3)
            fetch.assert_not_called()
            result=supply823.third(item,two,{},[],{third:'camera tripod'})
            self.assertEqual(result[1]['hosts'],2)
            fetch.assert_called_once()

    def test_status_is_not_relevance(self):
        for code,expected in [(403,'restricted'),(404,'missing'),(500,'http_error')]:
            self.assertEqual(supply823.reason('',dict(reason=f'HTTP {code} or non-HTML')),expected)
        self.assertFalse(supply823.article('https://unit.edu/'))
        self.assertFalse(supply823.article('https://unit.edu/search/cameras'))
        self.assertTrue(supply823.article('https://unit.edu/photography/tripods'))

    def test_old_excerpts_do_not_hide_new_instructions_on_same_page(self):
        import targeted884
        q=CASES['camera tripod'][1]
        pages=topic814.briefs(self.pages)
        used=[dict(url=u,excerpt=t) for u,page in self.pages.items() if u.endswith('topic0')
              for t in page.splitlines()[:5]]
        path=targeted884.ROOT/topic814.identity(q)/'current.json'
        topic814.atomic(path,dict(question=q,verified=used))
        with patch('feasibility85.pictures',return_value=[1,2,3]):
            groups,_=supply823.bundles(pages,self.pages,{},[dict(question=q)],{})
            self.assertEqual(len(groups),2)
            changed={u:t.replace('spread the legs fully on level ground',
                                 'check that the mounting thread matches the plate before travel')
                     for u,t in self.pages.items()}
            self.assertEqual(len(supply823.bundles(pages,changed,{},[dict(question=q)],{})[0]),3)
        self.assertEqual(topic814.load(path)['verified'],used)
