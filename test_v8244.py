"""Synthetic AUTO trials. No live article data or credentials."""
import json
import os
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import audit895
import budget82 as budget
import hybrid816
import targeted884
import test_admission8234 as fixture
import test_v8243 as previous
import sources81
from test_relevance823 import TASKS,page


class Transfer(unittest.TestCase):
    setUp=fixture.Admission.setUp
    simulate=fixture.Admission.simulate

    def history(self,q,u):
        # The URL was indexed during a barren investigation. No passage from it
        # ever reached a model. The source now contains new advice.
        old=dict(calls=2,question=q,created=time.time(),keys={u:'earlier-page'},pending={},
                 verified=[],seen=[],events=[dict(stage='source_check',request=i,
                    status='response',items=18,selected=0,new=0) for i in (1,2)])
        old['pending_sha256']=audit895.pending_digest(old)
        budget.atomic(targeted884.ROOT/budget.identity(q)/'current.json',old)

    def bridge(self,guide,line):
        self.history(TASKS[guide]['question'],'https://three.edu/c')
        self.simulate(guide,replacement=[line])
        audit=json.loads(Path('output/pipeline8244.json').read_text())
        candidate,=audit['candidates']
        self.assertEqual(candidate['mode'],'trial')
        self.assertTrue(candidate['ready'])
        self.assertEqual(candidate['delivered'],1)
        self.assertEqual(candidate['registered'],1)
        self.assertEqual(candidate['unknown'],0)
        self.assertEqual(sum(candidate['outcomes'].values()),candidate['unique'])
        stages=candidate['stages']
        self.assertGreater(stages['rank']['inputs'],stages['rank']['unique'])
        self.assertEqual(stages['source_check']['inputs'],1)
        self.assertEqual(candidate['unique_direct'],1)
        trace=audit['passages'][candidate['question_id']]
        record,=[r for r in trace.values() if r.get('submitted')]
        self.assertEqual(record['result'],'verified')
        self.assertTrue(all(record.get(k) for k in ('source','org','page','claim','excerpt','context')))
        self.assertTrue(all(record['stages'][k]=='pass' for k in
            ('rank','select','provider','potential','trial','source_check','excerpts','registered')))
        self.assertEqual(audit['groups']['requests'],0)
        self.assertNotIn(line,json.dumps(audit))

    def test_indexed_bird(self): self.bridge('birdwatch',previous.BIRD[0])
    def test_indexed_grill(self): self.bridge('grill',previous.GRILL[0])

    def test_context_survives_second_gate(self):
        q=TASKS['birdwatch']['question']
        docs={}
        model=os.getenv('GEMINI_MODEL','default')
        for i,u in enumerate(('https://one.edu/a','https://two.edu/b')):
            lines=['When identifying birds on a walk, look for '+s+'.' for s in (
                'a white stripe above the eye|an unusual movement near the ground|a contrasting patch of dark colour|'
                'the pattern of feathers near the neck|a sudden change in the direction of flight|'
                'the length of the curved tail|distinctive calls near the edge of a pond|'
                'how the wings move during takeoff|the distance between several individuals|'
                'the size relative to a familiar species|how the head moves on landing|'
                'the position of the feet while perched|a flash of red around the beak|'
                'variation in wing markings during winter').split('|')[i::2]]
            docs[u]=page(lines)
            k,_=sources81.lookup(q,u,docs[u],model)
            sources81.store(k,q,u,lines,page=docs[u],model=model)
        docs['https://three.edu/c']=page(previous.BIRD[:1])
        stats=targeted884.potential(q,docs)
        self.assertEqual((stats['verified'],stats['remaining']),(14,1))
        self.assertEqual(stats['fresh_direct'],1)

    def test_photo_hold_preserved(self):
        self.simulate(case='hold')
        row,=json.loads(Path('output/pipeline8244.json').read_text())['candidates']
        self.assertTrue(row['photo']['hold'])
        self.assertFalse(row['photo']['retry'])
        self.assertFalse(row['ready'])

    def test_no_leads(self):
        self.simulate('birdwatch','missing')
        row,=json.loads(Path('output/pipeline8244.json').read_text())['candidates']
        self.assertEqual(row['delivered'],0)
        self.assertEqual(row['decision'],'shortlist:independent_supply')

    def test_spent_equivalence(self):
        for subject in ('tomato','pepper'):
            q=f'How do you grow {subject} plants in containers?'
            advice=[f'Check {subject} pots for {issue}. Use clean tools.' for issue in ('salt','root rot')]
            hybrid816.park(q,dict(supply_hashes=[k for t in advice for k in hybrid816.supply_keys(t)]))
            repeat=[dict(excerpt='Use clean tools! '+t.split('.')[0]+'!') for t in advice]
            self.assertFalse(hybrid816.fresh_supply(q,repeat,13,{},False))
            self.assertTrue(hybrid816.fresh_supply(q,[dict(excerpt=t.replace('pots','seedlings'))
                for t in advice],13,{},False))

    def test_access_diagnostics(self):
        from supply823 import access_state
        for code,state in [(404,'missing'),(403,'restricted'),(503,'temporary_service'),(200,'extraction')]:
            result=access_state('',dict(http=code,reason=f'HTTP {code} or non-HTML'))
            self.assertEqual(result['outcome'],state)
        for name in ('ReadTimeout','ConnectTimeout','ConnectionError'):
            self.assertEqual(access_state('',dict(reason=name))['outcome'],name)
        self.assertTrue(access_state('Live text',dict(redirects=1))['redirected'])

    def test_rejection_survives_provider_change(self):
        import intelligence8242 as intel
        u='https://first.edu/document'
        v='https://replacement.edu/other'
        for topic in ('tomato','pepper'):
            q=f'How can gardeners prepare {topic} plants for containers?'
            t=f'Check {topic} plants for root damage. Choose containers with proper drainage.'
            intel.record(q,{u:t},{'1':(u,t)},'source_check',dict(excerpts=[],
                        rejections=[dict(id='1',reason='irrelevant')]))
            moved='Choose containers with proper drainage! '+t.split('.')[0]+'.'
            self.assertEqual(intel.select(dict(question=q),[(v,moved)],[],[],{v:moved}),[])

    def test_visual_history(self):
        self.simulate('birdwatch','visual')
        row,=json.loads(Path('output/pipeline8244.json').read_text())['candidates']
        self.assertEqual(row['photo']['reason'],'visual_block')
        self.assertEqual(row['delivered'],0)

    def test_rejected_trial(self):
        self.history(TASKS['grill']['question'],'https://three.edu/c')
        self.simulate('grill','excerpts',replacement=previous.GRILL[:1])
        row,=json.loads(Path('output/pipeline8244.json').read_text())['candidates']
        self.assertEqual(row['outcomes']['audit_rejected'],1)
        self.assertEqual(row['registered'],0)
        self.assertFalse(row['ready'])

    def test_empty_group_notice(self):
        import pipeline8244,io
        from contextlib import redirect_stdout
        self.simulate('birdwatch','missing')
        data=json.loads(Path('output/pipeline8244.json').read_text())
        stream=io.StringIO()
        with redirect_stdout(stream):
            pipeline8244.notices(data)
        output=stream.getvalue()
        self.assertIn('group8243',output)
        self.assertIn('flow8244',output)
        self.assertNotIn('https://',output)
        self.assertNotIn('question',output)

    def test_empty_proposal_rotation(self):
        import topic814
        from unittest.mock import Mock
        model=Mock(return_value=dict(ideas=[],overlaps=[]))
        for run in range(3):
            pages=[(f'https://{c}.edu/guide{run}',(c+'.edu','birds',['birds'],6)) for c in 'abc']
            texts=[s.replace('.','!') if run else s for s in previous.BIRD]
            if run==2:
                texts[0]='Compare the colour of the wing bars on a sparrow with your field guide.'
            groups={'identifying birds':dict(enumerate(texts))}
            with patch('topic814.briefs',return_value=pages),patch('supply823.bundles',return_value=(groups,{})), \
                 patch('auto82.excluded',return_value=[]),patch('budget82.bind'),patch.dict(os.environ,GITHUB_RUN_ID=str(run)):
                topic814.proposals(model,{u:page(texts) for u,_ in pages},{},[],set())
            self.assertEqual(model.call_count,(1,1,2)[run])


import test_v818
class Categories(unittest.TestCase):
    setUp=test_v818.Research.setUp

    def run_task(self,category,topic,hold=False):
        import engine8,evidence818
        from unittest.mock import Mock
        from test_v884 import Research
        self.enterContext(patch.dict(os.environ,RESEARCH_STOCK='true',GITHUB_ACTIONS='true',
            EDITOR_MODE='AUTO',STRICT_CATEGORY='false',GITHUB_RUN_ID='8244',NEW_CATEGORY='Default'))
        q='How can beginners plan '+topic+' safely?'
        self.item.update(category=category,question=q,urls=list(self.pages))
        docs={}
        for i in range(6 if hold else 3):
            url=f'https://provider{i}.edu/article'
            lines=['When planning '+topic+', check '+t for t in self.lines[i::6 if hold else 3]]
            docs[url]=page(lines)
            if hold:
                model=os.getenv('GEMINI_MODEL','default')
                k,_=sources81.lookup(q,url,docs[url],model)
                sources81.store(k,q,url,lines,page=docs[url],model=model)
        if hold:
            self.item['live85']=docs
            self.assertTrue(evidence818.enqueue(self.item,targeted884.restore(q,docs)[3],[]))
            evidence818.suspend(q,'visual or budget hold')
        for name,value in [('auto82.rank',[self.item]),('topic814.prepare',[]),('topic814.sample',None),
                ('topic814.resumable',[]),('research.web_discover',[]),('evidence818.supply',[]),
                ('supply819.shared_pages',[]),('feasibility85.collect',docs),
                ('feasibility85.pictures',[('desk' if i%2 else 'book',dict(m,title='desk book'))
                      for i,(_,m) in enumerate(self.item['candidates85'])])]:
            self.enterContext(patch(name,return_value=value))
        judge=Mock(side_effect=Research.yes)
        with patch('engine8.stock_discovery',wraps=engine8.stock_discovery) as discovery:
            engine8.choose(judge,[],{},stock_only=True)
            discovery.assert_called_once()
        row,=json.loads(Path('output/pipeline8244.json').read_text())['candidates']
        if hold:
            self.assertEqual(row['restored'],15)
            self.assertTrue(row['photo']['hold'])
            self.assertFalse(row['ready'])
            judge.assert_not_called()
        else:
            self.assertEqual([c.args[1] for c in judge.call_args_list],['source_check','excerpts'])
            self.assertTrue(row['ready'])
            self.assertEqual(row['registered'],15)
            self.assertEqual(json.loads(Path('output/research-stock.json').read_text())[category],1)

    def test_growth(self): self.run_task('Personal Growth','study sessions')
    def test_lifestyle(self): self.run_task('Lifestyle','kitchen storage')
    def test_relationships(self): self.run_task('Relationships','family meetings')
    def test_hobbies(self): self.run_task('Hobbies','dance lessons')
    def test_photo_gap_six_providers(self): self.run_task('Personal Growth','small tasks',True)
