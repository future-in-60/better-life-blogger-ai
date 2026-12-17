import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch,Mock

import budget82 as b
import engine8
import focus822
import targeted884 as t
import test_v818
import topic814


class Focus(unittest.TestCase):
    setUp=test_v818.Research.setUp

    def test_missing_never_discovers(self):
        with patch.dict(os.environ,FOCUS_GUIDE='auto123',EDITOR_MODE='AUTO',GITHUB_ACTIONS='true',
                        NEW_CATEGORY='Relationships',RESEARCH_STOCK='true'),patch.object(
                topic814,'prepare',side_effect=AssertionError):
            self.assertEqual(engine8.choose(self.fail,[],{},stock_only=True),('',[],[]))

    def test_preserve_and_focus(self):
        q=self.item['question']
        key='auto'+b.identity(q)[:16]
        self.item.update(guide=key,terms85=['study','sessions'],urls=list(self.pages))
        b.bind(q)
        b.reserve('source_check')
        b.atomic(topic814.POOL,{key:dict(task=self.item,verified=12,orgs=3,state='EXHAUSTED',run='1')})
        with patch.dict(os.environ,FOCUS_GUIDE=key,GITHUB_RUN_ID='11',RESEARCH_STOCK='true'):
            from test_v884 import Research
            rows=t.collect(q,self.pages,Research.yes,[],reserve=True)
            self.assertEqual(len(rows),15)
            self.assertEqual(len(list(Path('checkpoint/replay822/11').glob('*.json'))),2)
            with patch('topic814.resumable'),patch('feasibility85.shortlist',return_value=[self.item]):
                selected=focus822.select(key,self.item['category'],[],{q},{})
                self.assertEqual(selected[0]['research893']['verified'],15)
                self.assertFalse(focus822.select(key,'Relationships',[],{q},{}))
