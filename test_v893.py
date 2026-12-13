import json
import os
import tempfile
import unittest
from unittest.mock import patch,Mock

import budget82 as b
import research893 as metrics
import targeted884 as t
import test_v884
from resilience import ServicePaused


class ResearchYield(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(os.chdir,os.getcwd())
        os.chdir(self.tmp.name)
        self.addCleanup(b._article.reset,b._article.set(None))
        self.q='How can students plan focused study sessions?'
        self.pages={f'https://school{i%3}.edu/study':'' for i in range(3)}
        for i in range(15):
            self.pages[f'https://school{i%3}.edu/study']+='Study '+(chr(97+i)*6+' ')*16+'for class.\n'
        self.yes=test_v884.Research.yes
        b.bind(self.q)

    def snapshot(self):
        return json.loads((t.ROOT/b.identity(self.q)/'current.json').read_text())

    def test_many_institutions_low_evidence(self):
        pages={f'https://campus{i}.edu/info':f'Study at home with a calendar for class {i}.' for i in range(7)}
        self.assertFalse(t.potential(self.q,pages)['possible'])
        self.assertFalse(t.collect(self.q,pages,self.fail,[]))

    def test_separate_actions_and_conditions(self):
        first='Choose a quiet study space free from interruptions.'
        second='Schedule study breaks between demanding reading assignments.'
        page=first+' '+second
        self.assertEqual(list(metrics.passages(page)),[first,second])
        conditional=first+' Avoid this study method if your instructor requires group work.'
        self.assertEqual(list(metrics.passages(conditional)),[conditional])
        self.assertEqual(len(t.ranked(self.q,{'https://x.edu/p':page},[],set())),2)
        self.assertFalse(t.ranked(self.q,{'https://x.edu/p':page},[],{('https://x.edu/p',page)}))

    def test_repeated_across_schools_cannot_qualify(self):
        sentence='Study on a regular schedule to plan your work.'
        pages={url:(sentence+'\n')*20 for url in self.pages}
        self.assertFalse(t.collect(self.q,pages,self.fail,[]))

    def test_indirect_audit_and_duplicates(self):
        def analyze(prompt,stage):
            if stage=='source_check':
                return self.yes(prompt,stage)
            return dict(excerpts=[str(i) for i in range(1,14)],rejections=[
                dict(id='14',reason='indirect'),dict(id='15',reason='duplicate')])
        rows=t.collect(self.q,self.pages,analyze,[])
        self.assertEqual(len(rows),13)
        self.assertFalse(t.r.sufficient(rows))
        self.assertEqual(self.snapshot()['events'][-1]['rejections'],{'indirect':1,'duplicate':1})

    def test_restore_after_outage_and_actual_charges(self):
        def send(prompt,stage):
            b.reserve(stage)
            if stage=='excerpts':
                raise ServicePaused('503')
            return self.yes(prompt,stage)
        clock=[1700000000.]
        with patch('budget82.time.time',lambda:clock[0]),patch('budget82.time.sleep',lambda n:clock.__setitem__(0,clock[0]+n)):
            b.bind(self.q)
            with self.assertRaisesRegex(ServicePaused,'503'):
                t.collect(self.q,self.pages,send,[])
            self.assertEqual(len(self.snapshot()['pending']),15)
            self.assertIn(self.q,t.priorities())
            self.assertEqual(self.snapshot()['events'][-1]['status'],'interrupted')
            self.assertEqual(b.read()['research_calls'],2)
            def resume(prompt,stage):
                self.assertEqual(stage,'excerpts')
                b.reserve(stage)
                return self.yes(prompt,stage)
            with patch.dict(os.environ,GITHUB_RUN_ID='retry'):
                b.bind(self.q)
                self.assertEqual(len(t.collect(self.q,self.pages,resume,[])),15)
                self.assertEqual(self.snapshot()['events'][0]['new'],15)
                self.assertEqual(len(t.collect(self.q,self.pages,self.fail,[])),15)
                self.assertEqual(b.read()['research_calls'],1)
                self.assertEqual(b.read()['manuscripts'][b.identity(self.q)]['total'],3)

    def test_changed_body_invalidates_pending(self):
        def interrupted(prompt,stage):
            if stage=='excerpts':
                raise ServicePaused('429')
            return self.yes(prompt,stage)
        with self.assertRaisesRegex(ServicePaused,'429'):
            t.collect(self.q,self.pages,interrupted,[])
        u=next(iter(self.pages))
        self.pages[u]+='Revised page'
        self.assertFalse(t.restore(self.q,self.pages)[-1])

    def test_prefer_nearly_complete_and_exclude_unviable(self):
        candidates=[dict(question=x,live85={},usable=3,candidates85=[1]*6) for x in ('low','high','weak')]
        def forecast(q,pages):
            return dict(verified={'high':13,'low':6,'weak':0}[q],institutions=3,
                        potential_orgs=5,pending=0,remaining=40,possible=q!='weak')
        with patch('targeted884.potential',forecast):
            self.assertEqual([x['question'] for x in metrics.portfolio(candidates)],['high','low'])

    def test_prior_semantic_comparison(self):
        for u,page in self.pages.items():
            key,_=t.db.lookup(self.q,u,page,os.getenv('GEMINI_MODEL','default'))
            t.db.store(key,self.q,u,page.splitlines()[:4])
        def verify(prompt,stage):
            if stage=='excerpts':
                self.assertEqual(len(json.loads(prompt[prompt.index('{'):])['prior']),12)
                return dict(excerpts=['1','2'],rejections=[dict(id='3',reason='duplicate')])
            return self.yes(prompt,stage)
        self.assertEqual(len(t.collect(self.q,self.pages,verify,[])),14)

    def test_conflicting_approval_does_not_pass(self):
        def conflict(prompt,stage):
            result=self.yes(prompt,stage)
            if stage=='excerpts':
                result['rejections']=[dict(id='1',reason='indirect')]
            return result
        self.assertEqual(len(t.collect(self.q,self.pages,conflict,[])),14)

    def test_page_metrics_include_download_without_content(self):
        from source_first import collect
        counts={}
        def fetch(url,log):
            log.append(dict(downloaded=True))
            return '' if 'empty' in url else next(iter(self.pages.values()))
        with patch('source_first.r.fetch',fetch):
            collect(dict(urls=['https://a.edu/empty','https://b.gov/page'],_counts=counts,_downloaded=set()),{},[])
        self.assertEqual(counts,dict(requested=2,downloaded=2,extracted=1))

    def test_original_context_in_bounded_audit(self):
        first='Choose a quiet study space free from interruptions.'
        line=first+' Schedule study breaks between demanding reading assignments.'
        u=next(iter(self.pages))
        group={'7':(u,first)}
        contexts=t.original_paragraphs({u:line},group)
        _,prompt=next(t.batches(self.q,group,'',contexts=contexts))
        data=json.loads(prompt)
        self.assertEqual(data['original_paragraphs']['7'],line)
        self.assertEqual(data['documents'][u]['7'],first)
        self.assertLessEqual(len(prompt.encode()),15000)
        with self.assertRaises(ServicePaused):
            t.original_paragraphs({u:'Unrelated text.'},group)
