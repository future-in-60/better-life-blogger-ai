"""Offline reconstructions. No downloaded source text or model decisions."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import engine8
import feasibility85
import sources81
import supply823
import targeted884

TASKS={x['guide']:x for x in json.loads(Path(__file__).with_name('tasks82.json').read_text())}
BIRD='https://www.nps.gov/articles/birding-for-beginners.htm'
SKY='https://science.nasa.gov/skywatching/how-to-start-skywatching/'
# Representative NY DEC path, not a claim about the unavailable original URL.
DEC='https://dec.ny.gov/nature/animals-fish-plants/birds'
WRONG={
 'yogastart':(BIRD,'beginner birding class with an instructor'),
 'dancing':(SKY,'night sky lesson with a partner and warm shoes'),
 'cycling':(BIRD,'road near the bird hide before the light changes'),
 'stars':(DEC,'night bird trail with binoculars in the dark')}
STEPS={
 'yogastart':['Ask the hatha teacher about modifying seated positions',
              'Choose a vinyasa class that accommodates slower transitions'],
 'dancing':['Wear flexible footwear for the ballet lesson',
            'Check whether a partner is needed for the tango class'],
 'cycling':['Inspect the bicycle brakes before leaving home',
            'Signal before changing lanes when cycling in traffic'],
 'stars':['Choose a dark location to observe the Milky Way',
          'Protect your eyes from lights when observing constellations']}
DETAILS=['before leaving the introductory session at the local centre',
         'when discussing the equipment with a qualified professional',
         'if this is your first visit to an unfamiliar location',
         'after consulting the written instructions for the activity',
         'when comparing the different options available to newcomers',
         'before deciding which approach best meets your personal needs']


def page(lines):
    return '\n'.join(lines+['This background paragraph concerns the local community programme and its range of available facilities.',
                             'The accompanying printed guide describes the venue and contains details for groups arriving independently.',
                             'Visitors may consult the introductory materials available in several languages at the reception desk next to the main entrance.',
                             'Further information about public access is available from the event organiser during regular opening hours.',
                             'This document includes a glossary of the terms most frequently encountered during supervised group activities.'])


class Stock(unittest.TestCase):
    def setUp(self):
        tmp=self.enterContext(tempfile.TemporaryDirectory())
        self.addCleanup(os.chdir,os.getcwd())
        os.chdir(tmp)
        self.enterContext(patch.dict(os.environ,EDITOR_MODE='AUTO',RESEARCH_STOCK='true',
            GITHUB_ACTIONS='true',GITHUB_RUN_ID='8231',STRICT_CATEGORY='false'))

    def test_mismatched_subjects_in_screen_and_bridge(self):
        for name,(url,context) in WRONG.items():
            with self.subTest(name=name):
                item=TASKS[name]
                bad=page([f'{verb} the {context} before joining the group.' for verb in ('Choose','Check','Consider')])
                self.assertFalse(feasibility85.screen(item,{url:bad})[0])
                two={f'https://fixture{i}.edu/a':page([s+' '+DETAILS[i] for s in STEPS[name]]) for i in range(2)}
                live,report=supply823.third(item,two,{url:bad},[],{})
                self.assertEqual(report['hosts'],2)
                self.assertNotIn(url,live)
                other='https://another.edu/lesson'
                live,report=supply823.third(item,two,{url:bad,other:page(STEPS[name])},[],{})
                self.assertEqual(report['hosts'],3)
                self.assertIn(other,live)

    def test_reuse_and_independent_lead_without_promoting_it(self):
        for name,count in [('yogastart',10),('dancing',11)]:
            item=TASKS[name]
            q=item['question']
            base={}
            for i in range(2):
                url=f'https://old{i}.edu/guide'
                texts=[f'{STEPS[name][i]} {detail}.' for detail in DETAILS[:count//2+i*(count%2)]]
                base[url]=page(texts)
                model=os.getenv('GEMINI_MODEL','default')
                key,_=sources81.lookup(q,url,base[url],model)
                sources81.store(key,q,url,texts,page=base[url],model=model)
            other='https://independent.edu/course'
            live,report=supply823.third(item,base,{other:page(STEPS[name])},[],{})
            self.assertEqual(report['hosts'],3)
            restored=targeted884.restore(q,live)[3]
            self.assertEqual(len(restored),count)
            self.assertNotIn(other,{x['url'] for x in restored})

    def test_stock_auto_explores_despite_two_unverified_forecasts(self):
        rows=[dict(TASKS[k],live85={}) for k in ('dancing','yogastart')]
        forecast=dict(verified=0,institutions=0,possible=True,slots=12,stalled=False,
                      low_yield=False,screen_depth=3,practical_orgs=3)
        for name,value in [('auto82.rank',rows),('evidence818.supply',[]),('supply819.shared_pages',[]),
                           ('topic814.resumable',[]),('topic814.sample',None),('auto82.excluded',[]),
                           ('targeted884.potential',forecast),('research893.portfolio',[])]:
            self.enterContext(patch(name,return_value=value))
        self.enterContext(patch('feasibility85.shortlist',side_effect=lambda tasks,memo,c:rows if c=='Hobbies' else []))
        with patch('topic814.prepare',return_value=[]) as prepare:
            engine8.choose(self.fail,[],{},stock_only=True)
            self.assertTrue(callable(prepare.call_args.args[2]))

    def test_local_reference_not_page_wide_overlap(self):
        from relevance823 import direct
        good='A yoga class may use seated poses. This class should offer modifications for beginners.'
        wrong='Yoga is one of many local activities. Choose a birding class that provides binoculars.'
        self.assertEqual(direct(TASKS['yogastart'],[good,wrong]),[good])

    def test_exact_prior_page_survives_stricter_screen_but_changed_page_does_not(self):
        item=TASKS['dancing']
        url='https://fixture.edu/instruction'
        texts=['Soft footwear is suitable for this particular routine.',
               'Loose clothing allows practice of this sequence without restriction.']
        body=page(texts)
        model=os.getenv('GEMINI_MODEL','default')
        key,_=sources81.lookup(item['question'],url,body,model)
        sources81.store(key,item['question'],url,texts,page=body,model=model)
        self.assertIn(url,feasibility85.screen(item,{url:body})[0])
        self.assertNotIn(url,feasibility85.screen(item,{url:body.replace('suitable','unsuitable')})[0])

    def test_reserve_and_missing_org(self):
        c=dict(verified=10,institutions=2,possible=True,slots=5,prior={'per_response':1},
               verified_by_org={'a':4,'b':6},signal_by_org={'a':8})
        self.assertFalse(engine8.stock_discovery([c],{},4)[0])
        self.assertTrue(engine8.stock_discovery([c],{},5)[0])
        c['signal_by_org']['independent']=3
        self.assertFalse(engine8.stock_discovery([c],{},5)[0])
        self.assertTrue(engine8.stock_discovery([c],{},8)[0])
        self.assertFalse(engine8.stock_discovery([c],{'Hobbies':1},8)[0])
        self.assertTrue(engine8.stock_discovery([dict(c,stalled=True)],{'Hobbies':1},8)[0])
