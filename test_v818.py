"""No network, no provider. Synthetic rows are never publication evidence."""
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

from PIL import Image
import budget82
import evidence818 as e
import photos
import targeted884 as t
import test_v884


class Research(unittest.TestCase):
    def setUp(self):
        directory=self.enterContext(tempfile.TemporaryDirectory())
        self.addCleanup(os.chdir,os.getcwd())
        os.chdir(directory)
        self.addCleanup(budget82._article.reset,budget82._article.set(None))
        self.enterContext(patch.object(photos,'prechecked',{}))
        self.enterContext(patch.object(photos,'metadata',side_effect=lambda p:p))
        self.item=dict(category='Personal Growth',question='How can students plan focused study sessions?',
                       guide='mock',usable=3,candidates85=[],photos85=['desk','book','pencil'])
        for i in range(6):
            data=io.BytesIO()
            Image.new('RGB',(800,500),(i*40,0,0)).save(data,'WEBP',lossless=True)
            photos.prechecked[str(i)]=data.getvalue()
            self.item['candidates85'].append(('desk',dict(url=str(i),source=str(i),
                author='fixture',license='mock',title='desk',description='study')))
        self.lines=['Study '+s for s in (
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
        self.pages=self.item['live85']={'https://'+u+'.edu/article':'\n'.join(self.lines[i::3])
                                       for i,u in enumerate('abc')}

    def verify(self):
        budget82.bind(self.item['question'])
        judge=Mock(side_effect=test_v884.Research.yes)
        rows=t.collect(self.item['question'],self.pages,judge,[],reserve=True)
        self.assertEqual(judge.call_count,2)
        self.assertEqual(len(rows),15)
        return rows

    def test_reverse_supply(self):
        pages={u:'\n'.join('Check study notes. '+s for s in text.splitlines())
               for u,text in self.pages.items()}
        family=dict(category='Personal Growth',terms=['study','notes'],photos=['desk'])
        report,item=e.cluster('taking notes',family,pages)
        self.assertEqual(len(report['potential_by_org']),3)
        self.assertTrue(item)
        self.assertNotIn('verified',report)
        self.assertFalse(e.cluster('taking notes',family,dict.fromkeys(pages,next(iter(pages.values()))))[1])
        self.assertFalse(e.cluster('taking notes',family,self.pages)[1])

    def test_ready_lease(self):
        rows=self.verify()
        self.assertFalse(e.enqueue(self.item,rows[:14],[]))
        self.assertFalse(e.enqueue(self.item,rows,[dict(title=self.item['question'])]))
        self.assertTrue(e.enqueue(self.item,rows,[]))
        self.assertEqual(len(list(e.queue(['Personal Growth'],[]))),1)
        self.assertFalse(list(e.queue(['Hobbies'],[])))
        e.claim(self.item['question'])
        self.assertFalse(list(e.queue(['Personal Growth'],[])))
        self.assertFalse(e.enqueue(self.item,rows,[]))

    def test_registry_required(self):
        rows=[dict(url=u,excerpt=t) for u,p in self.pages.items() for t in p.splitlines()]
        self.assertFalse(e.enqueue(self.item,rows,[]))
        self.assertEqual(sum(e.stock([self.item],[]).values()),0)

    def test_rebuild_and_tamper(self):
        self.verify()
        self.assertEqual(sum(e.stock([self.item],[]).values()),1)
        path=next((e.ROOT/'ready').glob('*.json'))
        data=json.loads(path.read_text())
        data['payload']['verified'].pop()
        path.write_text(json.dumps(data))
        self.assertFalse(list(e.queue(['Personal Growth'],[])))

    def test_live_drift(self):
        rows=self.verify()
        u=next(iter(self.pages))
        self.pages[u]+='\nChanged source.'
        self.assertFalse(e.enqueue(self.item,rows,[]))

    def test_photo_file_not_just_metadata(self):
        rows=self.verify()
        photos.prechecked.clear()
        self.assertFalse(e.enqueue(self.item,rows,[]))

    def test_split_and_mirror(self):
        a,b=self.lines[:2]
        u,v=list(self.pages)[:2]
        page=a+' '+b
        self.assertEqual(list(e.passages(page)),[page])
        rows=[dict(url=u,excerpt=a),dict(url=u,excerpt=b),dict(url=v,excerpt=page)]
        self.assertEqual(len(e.trusted(rows,{u:page,v:page})),1)
        self.assertEqual(len(list(e.distinct([(u,a),(v,' '.join(reversed(a.split())))]))),1)

    def test_independence(self):
        self.assertEqual(len(t.orgs([dict(url='https://'+host+'/') for host in
             ['www.cancer.gov','medlineplus.gov','www.nih.gov','www.myplate.gov','usda.gov']])),2)

    def test_retry_debit_without_yield_penalty(self):
        rows=[dict(url=u) for u in self.pages for i in range(3)]
        events=[dict(status='response',stage='excerpts',new=6)]
        failures=[dict(status='interrupted')]*3
        self.assertEqual(e.opportunities(rows,3,{},events,5),2)
        self.assertEqual(e.opportunities(rows,3,{},events+failures,2),2)
        self.assertEqual(e.opportunities(rows,3,{},events+failures,0),0)
        self.assertEqual(e.opportunities(rows,3,{},events,5,[]),0)
        self.assertEqual(e.opportunities(rows,3,{'1':True},events,1),1)

    def test_low_yield_and_missing_host(self):
        rows=[dict(url='https://a.edu')]*7
        audit=dict(status='response',stage='excerpts',new=0)
        self.assertEqual(e.opportunities(rows,7,{},[audit],10),0)
        self.assertEqual(e.opportunities(rows,0,{},[dict(audit,new=7)],8,[('https://b.edu','x')]*30),0)
        supplied=[('https://a.edu',str(i)) for i in range(48)]+[('https://b.edu','b')]
        self.assertEqual(t.diversity_pool(supplied,rows)[0][1],'b')

    def test_stock_only_real_selection_loop(self):
        import engine8
        from resume82 import FILE
        FILE.parent.mkdir(parents=True,exist_ok=True)
        FILE.write_text('{"question":"Unrelated pending work"}')
        original=FILE.read_bytes()
        self.enterContext(patch.dict(os.environ,GITHUB_ACTIONS='true',EDITOR_MODE='AUTO',
                                     GITHUB_RUN_ID='818',STRICT_CATEGORY='false'))
        self.enterContext(patch('auto82.rank',return_value=[self.item]))
        self.enterContext(patch('queue87.blocked',return_value=[]))
        self.enterContext(patch('builtins.print'))
        for u in self.pages:
            self.pages[u]+='\n'+('Unrelated institutional background information. '*9)
        self.enterContext(patch('feasibility85.collect',return_value=self.pages))
        self.enterContext(patch('feasibility85.pictures',return_value=[
            ('desk' if i%2 else 'book',dict(m,title='desk book'))
            for i,(_,m) in enumerate(self.item['candidates85'])]))
        self.enterContext(patch('topic814.sample'))
        self.enterContext(patch('topic814.prepare',return_value=[]))
        self.enterContext(patch('evidence818.supply',return_value=[]))
        self.enterContext(patch('supply819.shared_pages',return_value=[]))
        self.enterContext(patch('ready815.reserve',side_effect=AssertionError('Visual review started')))
        self.enterContext(patch('queue87.enqueue',side_effect=AssertionError('Manuscript queue changed')))
        self.enterContext(patch('evidence818.claim',side_effect=AssertionError('Draft claimed')))
        judge=Mock(side_effect=test_v884.Research.yes)
        for expected in [2,0]:
            q,rows,_=engine8.choose(judge,[],{},stock_only=True)
            self.assertEqual((q,rows),('',[]))
            self.assertEqual(judge.call_count,expected)
            judge.reset_mock()
            self.assertEqual(json.loads(Path('output/research-stock.json').read_text())['Personal Growth'],1)
            self.assertEqual(FILE.read_bytes(),original)

    def test_stock_mode_rejects_incompatible_inputs(self):
        import main
        from resilience import ServicePaused
        with patch.dict(os.environ,RESEARCH_STOCK='true',GITHUB_ACTIONS='true',
                        EDITOR_MODE='AUTO',DELIVERY='preview'),patch('main.google_token') as token:
            for option in [dict(DELIVERY='draft'),dict(EDITOR_MODE='WRITE'),dict(CHECKPOINT_RUN='1'),
                           dict(STRICT_CATEGORY='true'),dict(ARTICLE_BRIEF='custom'),dict(RESUME_REVIEW='true')]:
                with patch.dict(os.environ,**option), self.assertRaises(ServicePaused):
                    main.main()
            token.assert_not_called()

    def test_stock_returns_before_writing(self):
        import main
        for name in ['brief.txt','editorial.json']:
            Path(name).write_text('{}')
        with patch.dict(os.environ,RESEARCH_STOCK='true',GITHUB_ACTIONS='true',
                        EDITOR_MODE='AUTO',DELIVERY='preview'),patch('main.google_token'), \
             patch('project8122.verify',return_value='offline'),patch('runtime812.prepare'), \
             patch('budget82.check_service'),patch('budget82.check'),patch('main.request') as http, \
             patch('engine8.choose',return_value=('',[],[])) as choose,patch('main.write_article') as write, \
             patch('builtins.print'):
            http.return_value.json.return_value={}
            main.main()
            self.assertTrue(choose.call_args.kwargs['stock_only'])
            write.assert_not_called()
            self.assertEqual([x.args[0] for x in http.call_args_list],['GET']*3)
            self.assertEqual(json.loads(Path('output/delivery.json').read_text())['status'],'RESEARCH ONLY')

    def test_full_queue_no_discovery_and_no_empty_report(self):
        import engine8
        import queue87
        full=dict.fromkeys(queue87.CATEGORIES,3)
        with patch.dict(os.environ,GITHUB_ACTIONS='true',EDITOR_MODE='AUTO',STRICT_CATEGORY='false'), \
             patch('auto82.rank',return_value=[]),patch('queue87.blocked',return_value=[]), \
             patch('evidence818.stock',return_value=full),patch('evidence818.supply') as supply, \
             patch('topic814.prepare') as prepare,patch('builtins.print'):
            self.assertEqual(engine8.choose(self.fail,[],{},stock_only=True),('',[],[]))
            self.assertEqual(json.loads(Path('output/research-stock.json').read_text()),full)
            supply.assert_not_called()
            prepare.assert_not_called()

    def test_stock_catalogue_initial_then_rotate(self):
        from queue87 import CATEGORIES
        with patch('research.fetch',return_value='Accessible, no support.'),patch('builtins.print'):
            for full in (True,False):
                self.assertFalse(e.supply(CATEGORIES,{},[],inventory_run=True))
                result=json.loads(Path('output/catalog818.json').read_text())
                self.assertEqual(result['full'],full)
                self.assertEqual(result['accessible'],result['checked'])
                self.assertEqual(len(result['families']),13 if full else 4)
                if full:
                    self.assertEqual(result['checked'],58)

    def test_diagnose_research_is_not_article_approval(self):
        import runpy,sys,queue87
        root=Path('output')
        root.mkdir()
        budget82.atomic(root/'delivery.json',dict(status='RESEARCH ONLY',blogger_write_attempted=False))
        budget82.atomic(root/'research-stock.json',dict.fromkeys(queue87.CATEGORIES,0))
        with patch.dict(os.environ,RESEARCH_STOCK='true',EDITOR_MODE='AUTO',DELIVERY='preview'), \
                patch.object(sys,'argv',['diagnose_run.py','output']),patch('builtins.print'):
            for stage in ('research','draft','preview'):
                if stage=='draft':
                    (root/'write.json').write_text('{}')
                if stage=='preview':
                    os.environ['RESEARCH_STOCK']='false'
                with self.assertRaises(SystemExit) as result:
                    runpy.run_path(str(Path(__file__).with_name('diagnose_run.py')))
                self.assertEqual(result.exception.code==0,stage=='research')
