"""Synthetic reproduction of the 641-word shape, never a production manuscript."""
import hashlib
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import budget82 as b
import checkpoint86 as cp
import checkpoint885 as v
import resume82
import test_v885
from grounded89 import bindings
from resilience import ServicePaused
from supplement86 import supplement
from writing811 import slots


def fixture():
    ev=[]
    log=[]
    body=''
    for i in range(15):
        letter=chr(97+i)
        row=dict(url=f'https://a{i%4}.edu/p',excerpt=(letter+' ')*15)
        ev.append(row)
        if i in (1,5,9,12):
            body+='<h2>What next?</h2>'
        claim='Consider '+(letter+' ')*36
        log.append(dict(row,claim=claim,block=i+body.count('<h2>')))
        body+=f'<p>{claim}<a href="{row["url"]}">source</a></p>'
    body+='<p>Hypothetical example. Imagine '+('a '*60)+'</p>'
    q='How can you cope with loneliness and find social support after a life change?'
    return dict(body=body,evidence_log=log,bound89=True,question=q,title='Title',
                description='Description',status='READY FOR REVIEW',blockers=[]),ev


def extend(prompt,stage):
    assert stage=='repair_prose'
    fields=json.loads(prompt[prompt.index('{'):])['slots']
    return {k:'Consider the specific detail of this choice when deciding how to respond to '+v['excerpt'].strip()+'.'
            for k,v in fields.items()}


class Writing(unittest.TestCase):
    def test_budget(self):
        _,ev=fixture()
        ev[0]['excerpt']='Only if supported by the guidance, consider a different option before continuing.'
        plan=[dict(heading='What next?',sources=list(range(i,i+5))) for i in range(0,15,5)]
        fields=slots(plan,ev)
        self.assertEqual(fields['p0']['qualifiers'],['before','if','only'])
        self.assertEqual(sum(fields[f'p{i}']['target_words'] for i in range(15))+6+57+15*3,1000)
        self.assertEqual([fields[f'p{i}']['source_id'] for i in range(15)],list(range(15)))

    def test_preserve_links(self):
        d,e=fixture()
        self.assertEqual(cp.audit(d['body'],[])['words'],641)
        result=supplement(extend,d,e)
        self.assertEqual(bindings(result,e),bindings(d,e))
        self.assertTrue(800<=cp.audit(result['body'],[])['words']<=1200)
        for old,new in zip(d['evidence_log'],result['evidence_log']):
            self.assertTrue(new['claim'].startswith(old['claim']))
        self.assertEqual(cp.audit(d['body'],[])['words'],641)

    def test_empty_repetition_and_measurements_hold(self):
        d,e=fixture()
        for text in ('','Repeat this advice.','Wait 30 minutes.'):
            with self.assertRaises(ServicePaused):
                supplement(lambda *a:dict.fromkeys(extend(*a),text),d,e)


class Recovery(unittest.TestCase):
    origin=v.SHORT_RUN
    def setUp(self):
        test_v885.Import884.setUp(self)
        d,ev=fixture()
        q=d['question']
        sel=dict(question=q,category='Relationships',guide='loneliness',automatic=True)
        info=dict(run_id=self.origin,commit=v.SHORT_ORIGIN[0],version='8.10.14')
        key=b.identity(q)
        state=dict(question=q,draft=d,stage='review',saved=cp.time.time(),model=b.PRIMARY,
                   policy=cp.digest(resume82.policy(sel)),sources=resume82.signature(ev))
        prior=dict(total=9,recovery=0,rounds=['new-0'])
        events=['source_check','excerpts','excerpts','source_check','excerpts','metadata','outline89','prose89','repair_parts']
        ledger=dict(b.read(),runs={self.origin+'/1':[9,5]},run_calls=9,research_calls=5,
                    stages={k:events.count(k) for k in events},models={b.PRIMARY:9},manuscripts={key:prior})
        b.atomic(Path('source86/gemini-budget.json'),ledger)
        b.atomic(b.LEDGER,ledger)
        sha=hashlib.sha256(b.LEDGER.read_bytes()).hexdigest()
        origin=patch.object(v,'SHORT_ORIGIN',(*v.SHORT_ORIGIN[:4],sha))
        origin.start()
        self.addCleanup(origin.stop)
        pause=dict(reason='No supported extension',kind='hold',next_stage='review')
        hold=dict(run=info,stage='review',question=q,pause=pause,review={},
                  delivery=dict(status='HOLD',blogger_write_attempted=False))
        b.atomic(Path('source86/pending-auto.json'),state)
        b.atomic(Path('source86/last-hold84.json'),hold)
        b.atomic(Path('source86/targeted884')/key/(self.origin+'-1.json'),dict(question=q,verified=ev))
        for k,value in {'write':d,'run-info':info,'selection':sel,'evidence-checked':ev,
                        'quality':cp.audit(d['body'],d['evidence_log']),'pause':pause,'hold84':hold,
                        'research-diagnostics':[dict(question=q,sufficient=True)],
                        'gemini-budget':dict(ledger,manuscript=prior),'model-calls':ledger['stages']}.items():
            b.atomic(Path('previous/'+k+'.json'),value)
        Path('previous/usage.jsonl').write_text('\n'.join(json.dumps(dict(attempt=i+1,stage=s)) for i,s in enumerate(events)))

    def test_resume_mapping(self):
        calls=[]
        def gen(prompt,stage):
            calls.append(stage)
            if stage=='repair_prose':
                return extend(prompt,stage)
            raise ServicePaused('503')
        for _ in range(2):
            with self.assertRaisesRegex(ServicePaused,'503'):
                cp.recover_run(self.origin,gen)
        self.assertEqual(calls,['repair_prose','claim_audit','claim_audit'])
        self.assertEqual(len(next(iter(b.read()['manuscripts'].values()))['rounds']),2)

    def test_corrupt_ledger(self):
        Path('source86/gemini-budget.json').write_text('{}')
        with self.assertRaisesRegex(ServicePaused,'ledger digest'):
            cp.recover_run(self.origin,self.fail)

    def test_empty_response_remains_hold(self):
        calls=[]
        def empty(prompt,stage):
            calls.append(stage)
            return dict.fromkeys(extend(prompt,stage),'')
        for _ in range(2):
            with self.assertRaisesRegex(ServicePaused,'Additional verified evidence'):
                cp.recover_run(self.origin,empty)
        self.assertEqual(calls,['repair_prose'])


class Prewrite(unittest.TestCase):
    import test_v897
    setUp=test_v897.FollowUp.setUp

    def test_only_one_optional_audit(self):
        import targeted884 as t
        import audit895
        pages={url:'\n'.join('Study '+audit895.digest([url,i])+' for the course by scheduling reading and daily practice in advance.'
                           for i in range(10)) for url in self.pages}
        calls=[]
        def ask(prompt,stage):
            ids=[k for doc in audit895.payload(prompt)['documents'].values() for k in doc]
            calls.append((stage,len(ids)))
            return dict(status='READY FOR REVIEW',blockers=[],excerpts=ids[:{1:29,2:15,3:1}[len(calls)]])
        ev=t.collect(self.q,pages,ask,[])
        self.assertEqual(calls,[('source_check',30),('excerpts',18),('excerpts',11)])
        self.assertEqual(len(ev),16)

    def test_optional_reserve_excludes_first_batch(self):
        import targeted884 as t
        import audit895
        pages={url:'\n'.join('Study '+audit895.digest([url,i])+' for the course by scheduling reading and daily practice in advance.'
                            for i in range(10)) for url in self.pages}
        stages=[]
        def ask(prompt,stage):
            ids=[k for doc in audit895.payload(prompt)['documents'].values() for k in doc]
            stages.append(stage)
            return dict(status='READY FOR REVIEW',blockers=[],excerpts=ids[:29])
        rows=t.collect(self.q,pages,ask,[],True)
        self.assertEqual(stages,['source_check','excerpts','excerpts'])
        self.assertEqual(len(rows),24)
        self.assertEqual(len({r['excerpt'] for r in rows}),24)

    def test_skip_optional_pass_after_complete_checkpoint(self):
        import targeted884 as t
        import audit895
        pages={url:'\n'.join('Study '+audit895.digest([url,i])+' for the course by scheduling reading and daily practice in advance.'
                            for i in range(10)) for url in self.pages}
        def ask(prompt,stage):
            ids=[k for doc in audit895.payload(prompt)['documents'].values() for k in doc]
            return dict(status='READY FOR REVIEW',blockers=[],excerpts=ids[:29])
        rows=t.collect(self.q,pages,ask,[])
        self.assertEqual(len(rows),18)
        restored=t.collect(self.q,pages,self.fail,[],True)
        self.assertEqual({r['excerpt'] for r in rows},{r['excerpt'] for r in restored})

    def test_profile(self):
        import writing811
        d,e=fixture()
        rows=writing811.profile(d,e)
        self.assertEqual(rows[0],[0,0,37,1,[0]])
        self.assertEqual(rows[-1][3:],[0,[]])
        self.assertEqual(rows[-2][1],4)


class InitialMeasurement(unittest.TestCase):
    def test_measure_before_extension(self):
        from writing811 import first_pass
        d,ev=fixture()
        for i,c in enumerate(d['evidence_log']):
            c['source_id']=i
        fields={f'p{i}':dict(target_words=37 if i<5 else 55) for i in range(15)}
        initial=first_pass(d,fields,18)
        updated=supplement(extend,d,ev)
        self.assertGreaterEqual(cp.audit(updated['body'],[])['words'],800)
        self.assertEqual(initial['words'],641)
        self.assertFalse(initial['in_range'])
        self.assertEqual(initial['met'],5)
        self.assertEqual((initial['assigned'],initial['verified_pool']),(15,18))
        self.assertNotIn('https',json.dumps(initial))


class PlanCoverage(unittest.TestCase):
    def test_reconsider_without_automatic_inclusion(self):
        import grounded89
        from unittest.mock import Mock
        offered=[dict(id=i) for i in range(16)]
        def outline(n):
            return dict(sections=[dict(heading='heading',sources=list(range(i,n,4))) for i in range(4)])
        with patch('targeted884.depth_budget',return_value=True):
            gen=Mock(side_effect=[outline(12),outline(15)])
            result=grounded89.evidence_plan(gen,'','q',{},offered)
            self.assertEqual(sum(len(s['sources']) for s in result),15)
            gen=Mock(return_value=outline(12))
            with self.assertRaises(ServicePaused):
                grounded89.evidence_plan(gen,'','q',{},offered)
            self.assertEqual(gen.call_count,2)


class ScopedDraft(unittest.TestCase):
    def test_join_only_matched_application(self):
        import writing811 as w
        from response_guard import InvalidResponse
        prompt=json.dumps(dict(slots=dict(p0={},p1={},example='choice')))
        sample=dict(p0='Point.',detail_p0='Condition.',use_p0='',use_p1='',p1='Choice.',detail_p1='',example='Imagine.')
        self.assertEqual(json.loads(w.assemble(prompt,json.dumps(sample))),
                         dict(p0='Point. Condition.',p1='Choice.',example='Imagine.'))
        for bad in (dict(sample,detail_p2='Unbound.'),dict(sample,detail_p1='Choice.'),
                    dict(sample,p0=''),dict(sample,detail_p0=None)):
            with self.assertRaises(InvalidResponse):
                w.assemble(prompt,json.dumps(bad))
