"""Offline AUTO, synthetic registry, pages, Commons bytes and model replies."""
import io
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import budget82 as b
import engine8
import evidence818
import hybrid816
import photos
import ready815
import sources81
import test_photos
import test_v884
from test_relevance823 import TASKS,page

class Admission(unittest.TestCase):
    def setUp(self):
        import tempfile
        root=self.enterContext(tempfile.TemporaryDirectory())
        self.addCleanup(os.chdir,os.getcwd())
        os.chdir(root)
        self.addCleanup(b._article.reset,b._article.set(None))
        self.enterContext(patch.dict(os.environ,EDITOR_MODE='AUTO',RESEARCH_STOCK='true',
            GITHUB_ACTIONS='true',GITHUB_RUN_ID='8234',STRICT_CATEGORY='false'))
        self.enterContext(patch.object(photos,'prechecked',{}))
        self.calls=[]

    def simulate(self,key='parentteen',case='',*,replacement=None):
        n,count,potential,prefix={
            'parentteen':(16,15,19,'When talking to a teen, ask about '),
            'birdwatch':(17,8,28,'When identifying birds on a walk, look for '),
            'grill':(19,9,24,'Before grilling food, check ')}[key]
        # Synthetic independent clauses exercise transport, not claim quality.
        details=('seasonal changes in daily routines|patterns of activity around the home|'
            'specific changes during cold weather|how different surroundings affect choices|'
            'sudden changes in movement nearby|the best time to observe quietly|'
            'local restrictions on access to parks|signs of discomfort in crowded settings|'
            'differences between familiar and unfamiliar places|what happens after a loud noise|'
            'unexpected interruptions to the usual schedule|whether distractions affect attention|'
            'the distance between nearby groups|what to do if conditions worsen|'
            'where to find an appropriate shelter|how to recognise warning signals|'
            'the location of safe entry points|damage to the equipment in storage|'
            'available space for cleaning utensils|the position of exposed surfaces|'
            'the arrangement of separate containers|barriers to a clear view|'
            'unusual markings on the outer edge|a narrow patch of dark colour|'
            'changes in posture while resting|the outline visible from below|'
            'the direction of flight at sunset|a repeated call near water').split('|')
        lines=[prefix+t+'.' for t in details]
        q=TASKS[key]['question']
        urls=['https://one.edu/a','https://two.edu/b','https://three.edu/c']
        if case=='alias':
            urls[2]='https://mirror.one.edu/c'
        item=dict(TASKS[key],urls=urls[:2],curated=True)
        pages={}
        model=os.getenv('GEMINI_MODEL','default')
        for i,u in enumerate(urls[:2]):
            texts=lines[i:n:2]
            pages[u]=page(texts)
            k,_=sources81.lookup(q,u,pages[u],model)
            sources81.store(k,q,u,texts,page=pages[u],model=model)
        fresh=lines[n:potential]
        if replacement is not None:
            fresh=replacement
            potential=n+len(fresh)
        if case=='hold':
            b.atomic(evidence818.ROOT/'hold'/(b.identity(q)+'.json'),dict(reason='visual hold'))
        if case=='mirror':
            fresh=lines[:3]
        if case=='irrelevant':
            fresh=['Choose a garden tool before you start digging the new vegetable bed.']*3
        pages[urls[2]]=page(fresh)
        if case=='missing':
            pages[urls[2]]=''
        if case=='expired':
            data=json.loads(sources81.REGISTRY.read_text())
            for entry in data.values():
                entry['time']=0
            b.atomic(sources81.REGISTRY,data)
        if case=='changed':
            pages[urls[0]]='Missing original content.'
        if case in ('run','manuscript'):
            state=b.read()
            state.setdefault('runs',{})['8234/1']=[12,12] if case=='run' else [0,0]
            state.setdefault('manuscripts',{})[b.identity(q)]=dict(total=32 if case=='manuscript' else 6,recovery=0,rounds=[])
            b.save(state)
        if key=='birdwatch' or case=='visual':
            for run in ('1','2'):
                with patch.dict(os.environ,GITHUB_RUN_ID=run):
                    ready815.note(q,'HOLD',reason='photo supply')
            if case=='visual':
                ready815.note(q,'VISUAL',passed=0,batches=2)
        if case in ('spent','unchanged'):
            hybrid816.park(q,dict(supply_hashes=[hybrid816.fingerprint(t) for t in
                (fresh[:-1] if case=='spent' else fresh)]))
        pics=[]
        for i in range(5 if case=='photos' else count):
            pic=test_photos.Photos().page()
            info=pic['imageinfo'][0]
            info['descriptionurl']+=str(i)
            info['url']+=str(i)
            buf=io.BytesIO()
            photos.Image.new('RGB',(800,500),(i*32%256,0,0)).save(buf,'WEBP',lossless=True)
            photos.prechecked[info['url']]=buf.getvalue()
            pics.append((['garden','plants'][i%2],pic))
        for name,value in [('auto82.rank',[item]),('auto82.excluded',[]),('evidence818.supply',[]),
                           ('supply819.shared_pages',[]),('topic814.prepare',[]),('topic814.sample',None),
                           ('topic814.resumable',[]),('research.web_discover',[]),
                           ('feasibility85.pictures',pics),('review822.replacement_index',{urls[2]:q})]:
            self.enterContext(patch(name,return_value=value))
        self.enterContext(patch('research.fetch',side_effect=lambda u,log:pages.get(u,'')))
        def model_call(prompt,stage):
            self.calls.append(stage)
            docs=json.loads(prompt[prompt.index('{'):])['documents']
            if case!='expired':
                self.assertEqual(list(docs),[urls[2]])
            # Simulate the charged request counter in the isolated test ledger.
            state=b.read()
            usage=state.setdefault('runs',{}).setdefault('8234/1',[0,0])
            usage[0]+=1
            usage[1]+=1
            b.save(state)
            reply=test_v884.Research.yes(prompt,stage)
            if case==stage or case=='expired':
                reply['excerpts']=[]
            return reply
        engine8.choose(model_call,[],{},stock_only=True)
        decisions=json.loads(Path('output/stock-admission.json').read_text())
        stock=list(evidence818.queue([item['category']],[]))
        if case in ('','spent'):
            self.assertEqual(self.calls,['source_check','excerpts'])
            row,=decisions
            self.assertEqual(row['calls'],self.calls)
            self.assertEqual(row['decision'],'evidence818.enqueue:stored')
            self.assertEqual((row['stored'],row['restored'],row['verified_orgs']),(n,n,2))
            self.assertEqual((row['preflight_hosts'],row['potential'],row['files']),(3,potential,3))
            self.assertEqual(row['supplement'],'audit_required')
            self.assertEqual(row['charged'],2)
            records=[json.loads(line) for line in Path('output/source-funnel823.jsonl').read_text().splitlines()]
            hashes=lambda step:{r['excerpt'] for r in records if r.get('step')==step}
            self.assertTrue(hashes('excerpts'))
            self.assertTrue(hashes('excerpts')<=hashes('source_check')<=hashes('potential')<=hashes('supplement'))
            self.assertEqual([s['question'] for s in stock],[q])
            row=json.loads(next((evidence818.ROOT/'ready').glob('*.json')).read_text())['payload']
            self.assertEqual(len(row['distribution']),3)
            self.assertEqual(sum(e['url'] in urls[:2] for e in row['verified']),n)
            if key=='birdwatch':
                # Recheck the sealed queue through the next live preflight.
                from feasibility85 import shortlist
                with patch.dict(os.environ,RESEARCH_STOCK='false',GITHUB_RUN_ID='8235'):
                    live=shortlist(stock,{},item['category'])
                    self.assertTrue(ready815.exhausted(q))
                    self.assertFalse(ready815.photo_blocked(live[0]))
                    self.assertEqual(evidence818.stock(live,[])[item['category']],1)
                    self.assertTrue(ready815.photo_blocked(dict(live[0],usable=2)))
        else:
            self.assertFalse(stock)
            if case=='expired':
                self.assertEqual(decisions[0]['restored'],0)
                self.assertEqual(decisions[0]['loss'],{'expired_or_clock':16})
            if case=='visual':
                self.assertEqual(decisions[0]['decision'],'ready815.exhausted:photo_history')
            self.assertEqual(self.calls,{'expired':['source_check'],'source_check':['source_check'],'excerpts':['source_check','excerpts']}.get(case,[]))

    def test_bird(self): self.simulate('birdwatch')
    def test_parent(self): self.simulate()
    def test_grill(self): self.simulate('grill')
    def test_spent(self): self.simulate(case='spent')
    def test_stale(self): self.simulate(case='unchanged')
    def test_hold(self): self.simulate(case='hold')
    def test_visual(self): self.simulate(case='visual')
    def test_missing(self): self.simulate('birdwatch','missing')
    def test_alias(self): self.simulate(case='alias')
    def test_mirror(self): self.simulate(case='mirror')
    def test_irrelevant(self): self.simulate(case='irrelevant')
    def test_photos(self): self.simulate(case='photos')
    def test_changed(self): self.simulate('grill','changed')
    def test_expired(self): self.simulate(case='expired')
    def test_manuscript(self): self.simulate(case='manuscript')
    def test_run(self): self.simulate(case='run')
    def test_screen(self): self.simulate(case='source_check')
    def test_audit(self): self.simulate(case='excerpts')
