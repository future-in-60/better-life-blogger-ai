import json
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

import auto82
import research
from blogger_diagnostic import diagnose


class AutomaticSelection(unittest.TestCase):
    def test_four_categories_and_five_distinct_questions(self):
        history = []
        for _ in range(5):
            item = auto82.rank([], history, {}, {}, 1)[0]
            self.assertFalse(auto82.duplicate(item['question'], history))
            history.append(dict(question=item['question'],category=item['category']))
        self.assertEqual(len({x['category'] for x in history[:4]}), 4)

    def test_topic_family(self):
        history = [{'title':q} for q in auto82.PRIOR]
        for title in ['Kitchen waste for home composting', 'When to transplant seedlings', 'Planning a vegetable garden layout']:
            self.assertTrue(auto82.duplicate(title,history))
        self.assertFalse(auto82.duplicate('How to grow a pollinator habitat',history))

    def test_intent_signal_and_cooldown(self):
        signal = {'queries':[{'keys':['study routine exam']} ]}
        item = auto82.rank([], [], signal, {}, 1)[0]
        self.assertEqual(item['guide'],'study')
        state = {item['question']:dict(retry_after=60)}
        self.assertNotIn(item, auto82.rank([], [], signal, state, 1))

    def test_sources(self):
        for item in auto82.rank([], [], {}, {}, 1):
            self.assertTrue(all(research.allowed(u) for u in item['urls']))
            self.assertGreaterEqual(len({auto82.institution(u) for u in item['urls']}),3)

    @patch('blogger_diagnostic.requests.request')
    def test_readonly_target(self, request):
        response = Mock(ok=True,status_code=200)
        response.json.return_value={'blogUserInfos':[{'blog':{'id':'123'}}]}
        request.return_value=response
        report=diagnose('private_token','123',lambda *_:None)
        self.assertTrue(report['checks']['blogs']['target_found'])
        self.assertTrue(all(call.args[0]=='GET' for call in request.call_args_list))
        self.assertNotIn('private_token',json.dumps(report))

    def test_quota_ceiling(self):
        from resilience import retry
        error=RuntimeError('RequestsPerDayPerProjectPerModel')
        error.code=429
        events=[]
        with self.assertRaises(RuntimeError):
            retry(Mock(side_effect=error),events.append,sleep=lambda *_:self.fail('daily retry'))
        self.assertEqual(events[0]['quota_window'],'day')
        self.assertFalse(events[0]['retry'])

    def test_combined_source_check_requires_second_audit(self):
        from engine8 import select
        url='https://www.example.edu/article'
        text='Prepare the study materials before starting your first review session.'
        verdict=dict(status='READY FOR REVIEW',blockers=[],excerpts=['1','2'])
        gen=Mock(side_effect=[verdict,dict(excerpts=['2'])])
        self.assertEqual(select('study',{url:text},gen,[],combine=True),[])
        self.assertEqual(gen.call_count,2)
