"""Isolated fixtures, no production checkpoints or external requests."""
import io
import json
import os
from pathlib import Path
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import pipeline8244
import test_admission8234 as auto
import test_photos
import test_supply823 as stock
import topic814
import supply823
import source_first
import research


class Photos(unittest.TestCase):
    setUp=stock.Discovery.setUp

    def test_group_recovers_with_scoped_actions(self):
        pages={u:t for u,t in self.pages.items() if u.endswith('topic0')}
        queries=[]
        def results(query):
            queries.append(query)
            if query!='check rated load':
                return
            for i in range(5):
                p=test_photos.Photos().page()
                p['title']='File:Check load '+('camera tripod' if i<4 else 'cargo train')
                p['imageinfo'][0]['descriptionurl']+=str(i)
                if i==3:
                    p['imageinfo'][0]['extmetadata'].pop('Artist')
                yield p
        with patch('photos.candidates',side_effect=results):
            groups,_=supply823.bundles(topic814.briefs(pages),pages,{},[],{})
        self.assertTrue(groups,queries)
        self.assertLessEqual(len(queries),10)
        rows=[json.loads(l) for l in Path('output/source-funnel823.jsonl').read_text().splitlines()]
        check=next(r for r in rows if r.get('stage')=='photo_probe' and r['accepted'])
        self.assertEqual(check['accepted'],3)
        self.assertEqual(check['excluded'],dict(missing_author=1,subject=1))

    def test_volunteer_leads(self):
        urls=json.loads(Path(__file__).with_name('guides82.json').read_text())['volunteerfit']
        leads=[u for u in urls if u.endswith(('/opportunities/','/tips-for-finding-the-right-service-opportunity/','/volunteering-toolkit'))]
        self.assertEqual(len(set(leads)),3)
        self.assertEqual(len({source_first.institution(u) for u in leads}),3)
        self.assertTrue(all(research.allowed(u) for u in leads))
        with patch('research.fetch',return_value='') as fetch:
            self.assertEqual(source_first.collect(dict(guide='volunteerfit',question='Volunteer?',urls=urls),{},[]),{})
        self.assertTrue(set(leads)<={c.args[0] for c in fetch.call_args_list})


class Admission(unittest.TestCase):
    setUp=auto.Admission.setUp
    simulate=auto.Admission.simulate

    def test_late_eligible_in_public_trace(self):
        self.simulate(case='source_check')
        data=json.loads(Path('output/pipeline8244.json').read_text())
        row,=data['candidates']
        docs={str(i)*16:dict(org='unit.edu',submitted=int(i==7),extracted=True) for i in range(8)}
        row['documents']=docs
        data['candidates']=[dict(row,guide='other',eligible=False,selected=False,documents={},
            decision='shortlist:institution_gap') for _ in range(30)]+[row]
        data['total']=31
        out=io.StringIO()
        with redirect_stdout(out):
            pipeline8244.notices(data)
        raw=out.getvalue()
        self.assertIn(row['decision'],raw)
        self.assertIn('parentteen',raw)
        self.assertIn('7777777777777777',raw)
        self.assertNotIn('https://',raw)
        self.assertIn('"omitted_candidates":7',raw)
        self.assertIn('"omitted_documents":2',raw)

    def test_auto_trace(self):
        self.simulate()
        row,=json.loads(Path('output/pipeline8244.json').read_text())['candidates']
        self.assertEqual((row['restored'],row['verified_orgs'],row['files']),(16,2,3))
        self.assertEqual(row['fresh'],row['delivered'])
        self.assertEqual(row['fresh_orgs'],1)
        self.assertEqual(row['prior']['completed'],0)
        self.assertTrue(row['eligible'] and row['ready'])

    def volunteer(self,spent):
        from test_relevance823 import TASKS,page
        import engine8, sources81, hybrid816
        import test_v884
        # All hosts and instructions here are invented for this fixture.
        urls=['https://fixture%d.edu/guide'%n for n in range(3)]
        item=dict(TASKS['volunteerfit'],urls=urls,curated=True)
        q=item['question']
        steps=['travel expenses','the expectations of the coordinator','access to the building',
               'required safety training','the planned activities','local language requirements',
               'weekend shifts','the minimum age','available supervision','the application process',
               'the duties of a mentor','an initial visit','how cancellations are handled',
               'a trial shift','the time needed for preparation','training in new skills',
               'the length of the commitment','how to arrange a different schedule']
        lines=['Ask about '+s+' before you commit to a volunteer role.' for s in steps]
        docs=dict(zip(urls,map(page,[lines[:11],lines[11:15],lines[15:]])))
        model=os.getenv('GEMINI_MODEL','default')
        k,_=sources81.lookup(q,urls[0],docs[urls[0]],model)
        sources81.store(k,q,urls[0],lines[:11],page=docs[urls[0]],model=model)
        if spent:
            hybrid816.park(q,dict(submitted_hashes=[h for t in lines[11:] for h in hybrid816.supply_keys(t)]))
        import photos
        pics=[]
        for i in range(15):
            pic=test_photos.Photos().page()
            pic['title']='File:Volunteer training.jpg'
            info=pic['imageinfo'][0]
            info['descriptionurl']+=str(i)
            info['url']+=str(i)
            buf=io.BytesIO()
            photos.Image.new('RGB',(800,500),(i*16,0,0)).save(buf,'WEBP',lossless=True)
            photos.prechecked[info['url']]=buf.getvalue()
            pics.append((['volunteer','training'][i%2],pic))
        for name,value in [('auto82.rank',[item]),('auto82.excluded',[]),('evidence818.supply',[]),
                           ('supply819.shared_pages',[]),('topic814.prepare',[]),('topic814.sample',None),
                           ('topic814.resumable',[]),('research.web_discover',[]),
                           ('feasibility85.pictures',pics),
                           ('review822.replacement_index',{})]:
            self.enterContext(patch(name,return_value=value))
        self.enterContext(patch('research.fetch',side_effect=lambda u,log:docs.get(u,'')))
        def generate(prompt,stage):
            import budget82
            state=budget82.read()
            usage=state.setdefault('runs',{}).setdefault('8234/1',[0,0])
            usage[0]+=1
            usage[1]+=1
            budget82.save(state)
            self.calls.append(stage)
            return test_v884.Research.yes(prompt,stage)
        engine8.choose(generate,[],{},stock_only=True)
        row,=json.loads(Path('output/pipeline8244.json').read_text())['candidates']
        self.assertTrue(row['eligible'])
        self.assertEqual(row['restored'],11)
        return row

    def test_volunteer_spent(self):
        row=self.volunteer(True)
        self.assertFalse(self.calls)
        self.assertEqual((row['potential'],row['preflight_hosts'],row['files']),(18,3,3))
        self.assertEqual((row['fresh'],row['unspent'],row['required_fresh']),(7,0,4))
        self.assertEqual(row['decision'],'potential:spent_or_no_new_supply')

    def test_volunteer_fresh(self):
        row=self.volunteer(False)
        self.assertEqual(self.calls,['source_check','excerpts'])
        self.assertTrue(row['ready'])
