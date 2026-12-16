import unittest,os,time,json
from unittest.mock import patch
import inventory820 as inv
import targeted884 as t
import test_v884

class Inventory(unittest.TestCase):
    setUp=test_v884.Research.setUp
    q=test_v884.Research.q

    def test_context(self):
        u=next(iter(self.pages))
        page='\n'.join(self.lines)
        m=os.getenv('GEMINI_MODEL','default')
        key,_=t.db.lookup(self.q,u,page,m)
        t.db.store(key,self.q,u,[self.lines[6]],page=page,model=m)
        self.assertEqual(len(t.restore(self.q,{u:page+'\nOther appendix'})[3]),1)
        self.assertFalse(t.restore(self.q,{u:page.replace(self.lines[5],'For children only')})[3])
        self.assertFalse(t.restore('different',{u:page})[3])
        with patch.dict(os.environ,GEMINI_MODEL='another'):
            self.assertFalse(t.restore(self.q,{u:page})[3])
        data=json.loads(t.db.REGISTRY.read_text())
        data[key]['seal']='bad'
        t.db.REGISTRY.write_text(json.dumps(data))
        self.assertFalse(t.restore(self.q,{u:page+'\nOther appendix'})[3])

    def test_mirror_and_limit(self):
        text='Check study notes before practice unless the instructor limits access.'
        pages={u:text for u in self.pages}
        groups,tags=inv.profiles('study',pages,['study','notes'])
        self.assertEqual(sum(map(len,groups.values())),1)
        self.assertEqual(tags['exception'],1)
        self.assertFalse(t.db.REGISTRY.exists())

    def test_failure_distinct(self):
        inv.log(self.q,[dict(stage='excerpts',status='interrupted')],[],set(),18,{})
        report=json.loads(inv.Path('output/inventory820.json').read_text())[0]
        self.assertEqual(report['calls'],1)
        self.assertIsNone(report['per_normal'])
        self.assertEqual(report['excerpts']['rejected'],{})
