import unittest
import os
from unittest.mock import patch
import hybrid816
import research893


class Regression(unittest.TestCase):
    def test_negation(self):
        text='Choose the marked trail along a quiet shaded stream.'+' Avoid the trail in winter and do not use the bridge near the entrance.'
        self.assertEqual(list(research893.passages(text)),[text])

    def test_reordered(self):
        from conversion8233 import fingerprint
        pages=[('u',['one.edu'])]
        a='Check the soil. Mix compost carefully.'
        b='Mix compost carefully! Check the soil.'
        self.assertEqual(fingerprint('mix soil',[(0,a)],pages),fingerprint('mix soil',[(0,b)],pages))

import tempfile
import json
from pathlib import Path
import intelligence8242 as intel
import budget82
import test_admission8234 as admission
import test_v818 as legacy


class Stock(unittest.TestCase):
    setUp=admission.Admission.setUp
    simulate=admission.Admission.simulate

    def test_auto_replay(self):
        with patch.dict(os.environ,GITHUB_STEP_SUMMARY='summary'):
            self.simulate('birdwatch')
        log=Path('summary').read_text()
        self.assertIn('"stage": "source_check"',log)
        self.assertIn('"stage": "excerpts"',log)
        self.assertIn('evidence818.enqueue:stored',log)
        self.assertIn('portfolio',log)
        self.assertNotIn('direction of flight at sunset',log)
        self.assertEqual(len(list(Path('checkpoint/replay822/8234').glob('*.json'))),2)

    def test_hold_protected(self):
        self.simulate('parentteen','hold')
        self.assertFalse(self.calls)

    def test_repeat_and_reentry(self):
        q='How can gardeners mix potting soil and space tomato plants in containers?'
        u='https://new.edu/article'
        steps=['coarse sand','aged compost','bark chips','leaf mould','rice hulls',
               'clean gravel','vermiculite','washed coir','perlite']
        group={str(i):(u,'Mix '+step+' into the potting soil. Check tomato containers for drainage.') for i,step in enumerate(steps)}
        pages={u:'\n'.join(t for _,t in group.values())}
        intel.record(q,pages,group,'source_check',dict(excerpts=[],rejections=[dict(id=i,reason='irrelevant') for i in group]))
        repeats=[(u+'2','Check tomato containers for drainage! '+t.split('.')[0]+'.') for _,t in group.values()]
        def trial(pairs):
            pairs=intel.select(dict(question=q),pairs,[],[],{u+'2':'\n'.join(t for _,t in pairs)})
            n,m=hybrid816.new_supply(pairs,{},[])
            return hybrid816.admission(dict(verified=6,institutions=3,slots=10,possible=True,
                  fresh_direct=n,fresh_orgs=m,prior=dict(completed=2,per_response=0)))
        self.assertEqual(trial(repeats),'spent')
        self.assertEqual(trial([(u+'2','Check '+x+' for contaminants before mixing tomato potting soil.') for x in steps]),'trial')

    def test_new_intent_and_discovered_link(self):
        q='How can I organize closet shelves for easy daily access?'
        urls=['https://'+x+'.edu/article' for x in 'abc']
        pages=[(u,[]) for u in urls]
        examples={i:'Check closet shelves for clearance before fitting storage bins.' for i in range(3)}
        pool={'old':dict(subject='closet shelves',task=dict(question=q,urls=urls[:2]),state='DISCOVERED',verified=7)}
        self.assertEqual(intel.link({'closet shelves':examples,'repair hinges':examples},pages,pool,[]),{'repair hinges':examples})
        self.assertEqual(pool['old']['task']['urls'],urls)
        self.assertEqual(pool['old']['verified'],7)
        self.assertEqual(len(pool),1)

    def test_categories(self):
        for q,text in [
            ('How should families plan shared meals?', 'Plan shared meals before the family shops for groceries.'),
            ('How can parents talk to teenagers?', 'Ask teenagers about their concerns before giving advice.'),
            ('How can students plan focused study sessions?', 'Study with a partner who can review the notes.'),
            ('How can you identify birds on a walk?', 'Compare the markings of birds before you identify them.')]:
            self.assertTrue(intel.answer(dict(question=q),text))
            self.assertFalse(intel.answer(dict(question=q),'Choose a new desk before setting up a computer.'))

    def test_catalog_cooldown(self):
        row=dict(at=1,failures=2,diagnosis='missing')
        self.assertFalse(intel.due(row,4000))
        self.assertTrue(intel.due(row,86401))
        self.assertTrue(intel.due(dict(row,diagnosis='ReadTimeout'),4000))

    def test_scope_and_mirror(self):
        item=dict(question='How can gardeners prepare potting soil for tomatoes?')
        u='https://new.edu/p'
        text='Prepare potting soil for tomatoes before watering the containers.'
        for page in ('Reprinted from a government bulletin\n'+text,'Do not '+text):
            self.assertFalse(intel.select(item,[(u,text)],[],[],{u:page}))
        self.assertFalse(intel.answer(item,'Potting soil for tomatoes is a popular topic among gardeners.'))
        self.assertTrue(intel.select(item,[(u,text)],[],[],{u:text}))

    def test_tier(self):
        c=dict(possible=True,verified=17,institutions=2,estimated_requests=2,slots=3)
        self.assertEqual(intel.tier(c),'A')
        self.assertEqual(intel.tier(dict(c,verified=6)),'B')
        self.assertEqual(intel.tier(dict(c,slots=1)),'C')


class AutoGrowth(unittest.TestCase):
    setUp=legacy.Research.setUp

    def test_stock_and_next_run(self):
        for u,text in self.pages.items():
            self.pages[u]='\n'.join('When planning study sessions, '+line for line in text.splitlines())
        self.enterContext(patch.dict(os.environ,RESEARCH_STOCK='true'))
        legacy.Research.test_stock_only_real_selection_loop(self)

    def test_barren_auto_rechecks_only_material_change(self):
        import engine8, sources81, targeted884
        from unittest.mock import Mock
        from test_v884 import Research
        self.enterContext(patch.dict(os.environ,RESEARCH_STOCK='true',GITHUB_ACTIONS='true',
                                     EDITOR_MODE='AUTO',STRICT_CATEGORY='false',GITHUB_RUN_ID='8242'))
        q='How can gardeners mix potting soil and space tomato plants in containers?'
        self.item.update(question=q,category='Hobbies',urls=list(self.pages),terms85=['tomato','potting','soil','containers'])
        for name,value in [('auto82.rank',[self.item]),('topic814.prepare',[]),('topic814.sample',None),
                           ('topic814.resumable',[]),('research.web_discover',[]),('evidence818.supply',[]),
                           ('supply819.shared_pages',[]),('feasibility85.collect',self.pages),
                           ('feasibility85.pictures',[('desk' if i%2 else 'book',m)
                             for i,(_,m) in enumerate(self.item['candidates85'])])]:
            self.enterContext(patch(name,return_value=value))
        lines=['When mixing tomato potting soil, '+t for t in (
            'check compost maturity by examining the texture and smell of the organic matter.',
            'avoid heavy clay collected from pathways where soil has been compacted.',
            'choose clean pots with enough drainage holes to prevent standing water.',
            'use a separate measuring bucket for each of the dry ingredients.',
            'keep unused materials sheltered from rain and contamination by animals.',
            'prepare a clean work surface before opening bags of growing medium.',
            'compare the label with local growing requirements before buying new materials.',
            'look for signs of pests in reused containers before adding growing medium.',
            'remove old plant roots from any containers intended for the new seedlings.',
            'check the acidity with a suitable soil test before adding amendments.',
            'consider the size of the mature plant when deciding how far apart to place pots.',
            'use a wide tray to catch loose particles while transferring ingredients.',
            'choose a sheltered location so that dry ingredients are not blown away.',
            'avoid overfilling the container and leave enough space for watering.',
            'keep small plants away from tall varieties that may shade the foliage.')]
        for i,u in enumerate(self.pages):
            page=self.pages[u]=('This publication presents examples of planning decisions for a range of small gardens in urban environments. '*3)+'\n'+'\n'.join(lines[i::3])
            model=os.getenv('GEMINI_MODEL','default')
            k,_=sources81.lookup(q,u,page,model)
            sources81.store(k,q,u,lines[i:6:3],page=page,model=model)
        checkpoint=targeted884.ROOT/budget82.identity(q)/'current.json'
        import time
        budget82.atomic(checkpoint,dict(question=q,created=time.time(),keys={},verified=[],pending={},calls=2,
            seen=[['https://archive.edu/old',x.rstrip('.')+'!'] for x in lines[6:]],events=[]))
        model=Mock(side_effect=Research.yes)
        engine8.choose(model,[],{},stock_only=True)
        model.assert_not_called()
        rows=json.loads(Path('output/stock-admission.json').read_text())
        self.assertEqual(rows[0]['restored'],6)
        self.assertEqual(rows[0]['direct_count'],0)
        self.assertFalse(rows[0]['possible'])
        # Same six sealed facts, different documents and genuinely different actions.
        self.pages['https://extension.edu/methods']='\n'.join(
            'When mixing potting soil for tomato plants, '+step+'.' for step in (
            'check that the bag identifies the materials used in the blend',
            'keep unused peat free of weed seeds and insect eggs',
            'avoid breathing dust by moistening dry ingredients before stirring',
            'choose coarse particles to maintain air spaces in the root zone',
            'compare water retention by filling equal sized pots with sample batches',
            'use a scoop to distribute the fertilizer evenly throughout the medium',
            'remove large woody fragments using a mesh screen over the tray',
            'prepare a written record of all components to reproduce the recipe',
            'look for signs of salt accumulation near the top of the pot',
            'consider the nutrient needs of young transplants before adding manure'))
        os.environ['GITHUB_RUN_ID']='8243'
        engine8.choose(model,[],{},stock_only=True)
        self.assertEqual([c.args[1] for c in model.call_args_list],['source_check','excerpts'])


class Scope(unittest.TestCase):
    def test_location_not_task(self):
        q=dict(question='How can you identify birds on your first birdwatching walk?')
        self.assertIsNone(intel.answer(q,'Before your birdwatching walk, check your shoes and bring enough water.'))
        self.assertTrue(intel.answer(q,'Compare the shape of birds and look for changes in their flight pattern.'))

    def test_byline(self):
        u='https://a.edu/a'
        v='https://b.edu/b'
        q=dict(question='How can students plan focused study sessions?')
        t='Study with a partner who can explain the process and discuss difficult steps.'
        author='Written by Alex Example\n'
        rows=[dict(url=u,excerpt='Choose a quiet study room for focused reading.')]
        self.assertFalse(intel.select(q,[(v,t)],rows,[],{u:author+rows[0]['excerpt'],v:author+t}))
