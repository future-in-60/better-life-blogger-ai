"""Offline counterexamples. Real URL identifiers, invented paragraphs and responses."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import feasibility85
import hybrid816
import review822
import sources81
import supply823
import targeted884
from test_relevance823 import TASKS, page

RABBIT='https://extension.missouri.edu/publications/g9412'
BAD=page(['Keep young rabbits near dense brush and avoid open fields when planning a wildlife enclosure.',
          'Before planting, check open areas for signs of young cottontails feeding in the garden.'])
GUIDE=TASKS['parentteen']
HELP=page(['Ask your adolescent an open-ended question about school when they seem ready to speak.',
           'Listen to your teen without interrupting when they describe a conflict with friends.',
           'Avoid giving advice before asking whether your teenager wants to discuss possible solutions.'])


class Supply(unittest.TestCase):
    def setUp(self):
        root=self.enterContext(tempfile.TemporaryDirectory())
        self.addCleanup(os.chdir,os.getcwd())
        os.chdir(root)
        self.enterContext(patch.dict(os.environ,RESEARCH_STOCK='true',GITHUB_ACTIONS='true',
                                     EDITOR_MODE='AUTO',GITHUB_RUN_ID='8232'))
        self.base={'https://www.unicef.org/guide':page([
            'Ask your teenager about their feelings before offering suggestions about the issue.',
            'Choose a quiet place to talk to your teen when other people are away.']),
            'https://www.betterhealth.vic.gov.au/guide':page([
            'Check with your adolescent about a good time to start a conversation.',
            'Try to listen to your teenager without judging their choices.'])}

    def test_shared_memo_cannot_lend_an_irrelevant_institution(self):
        live,report=supply823.third(GUIDE,self.base,{RABBIT:BAD},[],{})
        self.assertNotIn(RABBIT,live)
        self.assertEqual(report['hosts'],2)
        self.assertFalse(feasibility85.screen(GUIDE,{RABBIT:BAD})[0])

    def test_cross_category_scope(self):
        item=dict(guide='auto456',question='How can you store fresh carrots in the refrigerator?',
                  terms85=['fresh','carrot','refrigerator','storage','store'])
        unrelated=page(['Keep fresh batteries in their original packaging before heading to the store.',
                        'Check the store for fresh batteries before the next outdoor expedition.'])
        valid=page(['Keep carrots in the refrigerator away from cut fruits that release moisture.',
                    'Check stored carrots for signs of damage before using them in a salad.'])
        live,report=feasibility85.screen(item,{'https://a.edu/item':unrelated,'https://b.edu/item':valid})
        self.assertEqual(list(live),['https://b.edu/item'])
        self.assertEqual(report['hosts'],1)

    def test_institutional_index_to_independent_audit(self):
        from unittest.mock import Mock
        from test_v884 import Research
        q=GUIDE['question']
        steps=['offer to go for a walk together','put your phone away during dinner',
               'acknowledge frustration about schoolwork','ask permission before suggesting a solution',
               'let a pause pass without filling it','avoid dismissing concerns about friends',
               'agree on a time to revisit the issue','respect a request for personal space',
               'share an example from your own day','offer a choice of where to meet',
               'avoid checking private messages','use an ordinary car journey to catch up',
               'recognise signs of discomfort','ask about interests outside school',
               'summarise the main concern in their words','check whether they want practical help']
        model=os.getenv('GEMINI_MODEL','default')
        for i,u in enumerate(self.base):
            texts=['When talking with your teen, '+s+'.' for s in steps[i::2]]
            self.base[u]=page(texts)
            key,_=sources81.lookup(q,u,self.base[u],model)
            sources81.store(key,q,u,texts,page=self.base[u],model=model)
        memo=dict.fromkeys(json.loads(Path(__file__).with_name('guides82.json').read_text())[GUIDE['guide']], '')
        memo.update(self.base)
        memo[RABBIT]=BAD
        index=review822.replacement_index({},GUIDE['category'])
        cdc='https://www.cdc.gov/healthy-youth/connecting-conversations/index.html'
        with patch('research.fetch',side_effect=lambda u,log:HELP if u==cdc else ''):
            live,report=supply823.third(GUIDE,self.base,memo,[],index)
        self.assertEqual(report['hosts'],3)
        self.assertIn(cdc,live)
        trace=json.loads(Path('output/source-funnel823.jsonl').read_text().splitlines()[-1])
        self.assertEqual(trace['url'],cdc)
        self.assertEqual(trace['body_sha'],supply823.digest(HELP))
        self.assertEqual(trace['passages'][0],supply823.digest(HELP.splitlines()[0]))
        counts=targeted884.potential(q,live)
        self.assertEqual((counts['verified'],counts['institutions']),(16,2))
        self.assertEqual(hybrid816.admission(counts),'research')
        self.assertFalse(counts['sufficient'])
        gen=Mock(side_effect=Research.yes)
        # The mock does not write to the live request ledger.
        with patch('targeted884.remaining',side_effect=lambda *a,**kw:(gen.call_count,12-gen.call_count)):
            rows=targeted884.collect(q,live,gen,[],reserve=True)
        self.assertEqual([c.args[1] for c in gen.call_args_list],['source_check','excerpts'])
        for call in gen.call_args_list:
            self.assertIn(cdc,call.args[0])
            self.assertNotIn(RABBIT,call.args[0])
        self.assertEqual(len([r for r in rows if r['url']!=cdc]),16)
        self.assertTrue(any(r['url']==cdc for r in rows))

    def test_no_priority_bonus_for_stale_or_unaffordable_leads(self):
        partial=dict(verified=16,institutions=2,verified_by_org={'a':10,'b':6},
                     possible=True,slots=5,estimated_requests=2,signal_by_org={'c':3})
        for bad in [dict(partial,signal_by_org={'a':4}),dict(partial,slots=1),
                    dict(partial,stalled=True),dict(partial,estimated_requests=9)]:
            self.assertGreater(hybrid816.priority(partial),hybrid816.priority(bad))

    def test_deep_permalink_is_only_a_lead(self):
        for path in ('/index.html','/topic/index.html','/topic/search/index.html',
                     '/topic/guide/index.html?tag=1'):
            self.assertFalse(supply823.bridge_article('https://example.edu'+path))
        url='https://example.edu/topic/guide/index.html'
        self.assertTrue(supply823.bridge_article(url))
        index={url:'Parents talk to teens about conversations'}
        with patch('research.fetch',return_value=BAD) as fetch:
            live,report=supply823.third(GUIDE,self.base,{},[],index)
        fetch.assert_called_once()
        self.assertNotIn(url,live)
        self.assertEqual(report['hosts'],2)
