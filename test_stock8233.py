"""Reconstructed counts. All passages, replies and Commons files are synthetic."""
import os
import json
import unittest
from pathlib import Path
from unittest.mock import patch,Mock
import hashlib
import io
import photos
import conversion8233 as conv
import continuity821
import feasibility85
import targeted884
import topic814
import sources81
import test_stock8232 as prior
import test_supply823
import test_photos
import test_v884
from test_relevance823 import TASKS,page


class Conversion(unittest.TestCase):
    setUp=prior.Supply.setUp

    def seed(self,n):
        q=prior.GUIDE['question']
        model=os.getenv('GEMINI_MODEL','default')
        details=[s for _,_,steps in test_supply823.CASES.values() for s in steps][:n]
        for i,u in enumerate(self.base):
            texts=['When talking with your teen, ask how to '+s+'.' for s in details[i::2]]
            self.base[u]=page(texts)
            k,_=sources81.lookup(q,u,self.base[u],model)
            sources81.store(k,q,u,texts,page=self.base[u],model=model)
        return q

    def convert(self,n):
        q=self.seed(n)
        registry=json.loads(sources81.REGISTRY.read_text())
        # A third preflight host already failed screening in the past.
        stale='https://fixture.edu/talk'
        extra='https://www.cdc.gov/healthy-youth/connecting-conversations/index.html'
        pages={**self.base,stale:prior.HELP}
        live,r=feasibility85.screen(prior.GUIDE,pages)
        self.assertEqual(r['hosts'],3)
        old=targeted884.restore(q,live)
        rejected={(stale,t) for t in prior.HELP.splitlines()}
        seen=set(old[6])|rejected
        old[4].parent.mkdir(parents=True,exist_ok=True)
        import audit895
        state=dict(question=q,keys=old[1],seen=sorted(seen),
            pending={},verified=old[3],created=old[5]['created'],events=[])
        state['pending_sha256']=audit895.pending_digest(state)
        state['verified_sha256']=audit895.digest(old[3])
        old[4].write_text(json.dumps(state))
        new=page(['Ask your teenager about the most difficult part of their day before offering advice.',
                  'Listen to your teen in private if their friends are nearby.'])
        with patch('research.fetch',return_value=''):
            live,r=conv.supplement(prior.GUIDE,live,r,{extra:new},[])
        self.assertIn(extra,live)
        self.assertEqual(r['restored'],n)
        self.assertEqual(json.loads(sources81.REGISTRY.read_text()),registry)
        counts=targeted884.potential(q,live)
        self.assertEqual((counts['verified'],counts['institutions']),(n,2))
        self.assertFalse(counts['sufficient'])
        gen=Mock(side_effect=test_v884.Research.yes)
        with patch('targeted884.remaining',side_effect=lambda *a,**k:(gen.call_count,12-gen.call_count)):
            rows=targeted884.collect(q,live,gen,[],reserve=True)
        self.assertEqual([c.args[1] for c in gen.call_args_list],['source_check','excerpts'])
        for call in gen.call_args_list:
            docs=json.loads(call.args[0][call.args[0].index('{'):])['documents']
            self.assertEqual(list(docs),[extra])
        self.assertEqual(len([r for r in rows if r['url']!=extra]),n)
        self.assertEqual(len(targeted884.orgs(rows)),3)
        import evidence818
        self.enterContext(patch.object(photos,'prechecked',{}))
        images=[]
        for i in range(6):
            pic=test_photos.Photos().page()
            info=pic['imageinfo'][0]
            info['descriptionurl']+=str(i)
            info['url']+=str(i)
            data=io.BytesIO()
            photos.Image.new('RGB',(800,500),(i*40,0,0)).save(data,'WEBP',lossless=True)
            photos.prechecked[info['url']]=data.getvalue()
            images.append(('garden',pic))
        item=dict(prior.GUIDE,live85=live,usable=3,candidates85=images)
        self.assertTrue(evidence818.enqueue(item,rows,[]))
        self.assertEqual([x['question'] for x in evidence818.queue(['Relationships'],[])],[q])

    def test_19(self):
        self.convert(19)

    def test_17(self):
        self.convert(17)

    def test_16(self):
        self.convert(16)

    def test_no_mirror_or_subdomain(self):
        q=self.seed(16)
        ext='https://guide.unicef.org/new'
        pages={**self.base,ext:prior.HELP,'https://mirror.edu/guide':next(iter(self.base.values()))}
        self.assertFalse(targeted884.potential(q,pages)['possible'])
        with patch('research.fetch',return_value=''):
            live,r=conv.supplement(prior.GUIDE,*feasibility85.screen(prior.GUIDE,pages),{},[])
        self.assertEqual(r['blocked'],'independent_supply')
        gen=Mock()
        targeted884.collect(q,live,gen,[],reserve=True)
        gen.assert_not_called()

    def test_stock_order(self):
        self.seed(16)
        ordered=conv.intake_order([TASKS['dancing'],prior.GUIDE],['Hobbies','Relationships'])
        self.assertEqual(ordered[0],prior.GUIDE)
        c=dict(possible=True,verified=16,institutions=2,slots=4,conversion_leads=1)
        a=dict(prior.GUIDE,usable=3,research893=c)
        b=dict(a,research893=dict(c,conversion_leads=0,signal_by_org={'a':15,'b':10,'c':7}))
        self.assertLess(continuity821.stock_rank(a,set(),{}),continuity821.stock_rank(b,set(),{}))

    def test_catalogue_urls_are_only_leads(self):
        import supply823
        from source_first import institution
        index=json.loads(Path(__file__).with_name('institutional_leads.json').read_text())
        for key in ['grill','birdwatch','parentteen','volunteerfit','dancing']:
            with self.subTest(key=key), patch('research.fetch',return_value='') as fetch:
                live,r=supply823.third(TASKS[key],{},{},[],index)
                self.assertFalse(live)
                self.assertEqual(r['hosts'],0)
                self.assertTrue(fetch.called)
                if key!='dancing':
                    self.assertEqual(len({institution(c.args[0]) for c in fetch.call_args_list}),2)

    def test_budget_before_network(self):
        self.seed(19)
        with patch('targeted884.remaining',return_value=(11,1)),patch('research.fetch') as fetch:
            _,r=conv.supplement(prior.GUIDE,*feasibility85.screen(prior.GUIDE,self.base),{},[])
        self.assertEqual(r['blocked'],'run_budget')
        fetch.assert_not_called()

    def test_photo_merge(self):
        def sample(i):
            p=test_photos.Photos().page()
            info=p['imageinfo'][0]
            info['descriptionurl']=info['descriptionurl'].replace('Garden',f'Garden{i}')
            info['url']=info['url'].replace('garden',f'garden{i}')
            return p
        item=dict(prior.GUIDE,photos85=['garden','plants'])
        entries=[('garden',sample(i)) for i in range(10)]
        conv.photo_pool(item,entries)
        invalid=sample(6)
        del invalid['imageinfo'][0]['extmetadata']['Artist']
        with patch('photos.commons',return_value=[sample(5),sample(5),invalid]):
            merged,_=conv.photo_pool(item,entries[:5])
        self.assertEqual(len(merged),6)
        self.assertNotIn(invalid,[p for q,p in merged])

    def test_denied_file(self):
        buf=io.BytesIO()
        photos.Image.new('RGB',(750,500)).save(buf,'WEBP')
        data=buf.getvalue()
        with patch('photos.download',return_value=data):
            self.assertFalse(feasibility85.usable([('garden',test_photos.Photos().page())],
                             denied={hashlib.sha256(data).hexdigest()}))


class Rotation(unittest.TestCase):
    setUp=test_supply823.Discovery.setUp

    def test_duplicate_history(self):
        groups={'tomato growing':{i:'Check soil moisture before watering.' for i in [0,1,2]}}
        examples=list(groups['tomato growing'].items())
        path=Path('checkpoint/test.json')
        # Use three different institutional hosts.
        pages=[('url',(str(i),)) for i in range(4)]
        f=conv.fingerprint('tomato growing',examples,pages)
        conv.remember(groups,pages,[dict(ids=[0,1,2])],[dict(reason='existing_identity')],
                      path,{'tomato growing':f})
        h=topic814.load(path)
        def allowed(rows):
            return conv.rotate('tomato growing',conv.fingerprint('tomato growing',rows,pages),h)
        self.assertFalse(allowed([(i,t.upper()) for i,t in reversed(examples)]))
        self.assertTrue(allowed(examples+[(3,'Use mulch to cover dry soil.')]))
        self.assertTrue(allowed(examples+[(0,'Wait until the risk of frost passes.')]))
        self.assertTrue(conv.rotate('tomato storage',conv.fingerprint('tomato storage',examples,pages),h))

    def test_generated_duplicate_not_repaid_after_rotation(self):
        self.enterContext(patch('feasibility85.pictures',return_value=[1,2,3]))
        self.enterContext(patch('budget82.bind'))
        self.enterContext(patch('auto82.excluded',return_value=[]))
        subset={u:t for u,t in self.pages.items() if u.endswith('topic0')}
        def reply(prompt,stage):
            payload=json.loads(prompt[prompt.index('{"categories"'):])
            ids=list(map(int,next(iter(payload['passages'].values()))))
            cat,q,_=test_supply823.CASES['camera tripod']
            return dict(ideas=[dict(question=q,category=cat,ids=ids)],overlaps=[])
        gen=Mock(side_effect=reply)
        previous=[dict(question=test_supply823.CASES['camera tripod'][1])]
        topic814.proposals(gen,subset,{},previous,set())
        self.assertEqual(gen.call_count,1)
        self.assertTrue(topic814.load(topic814.ROOT/'duplicate-groups.json'))
        # Change document numbers, URLs and original punctuation.
        moved={u+'b':t.replace('.','!') for u,t in reversed(list(subset.items()))}
        with patch.dict(os.environ,GITHUB_RUN_ID='824'):
            topic814.proposals(gen,moved,{},previous,set())
        self.assertEqual(gen.call_count,1)
