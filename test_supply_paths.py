"""Synthetic AUTO pages. No external source or model access."""
import unittest
from unittest.mock import patch

import evidence818
import supply823
import test_supply823 as fixture


class SupplyPaths(unittest.TestCase):
    setUp=fixture.Discovery.setUp

    def test_auto_deep_document_routes(self):
        # Reuse the complete stock AUTO registration assertions for three tasks.
        self.pages={u+'/instructions/index.html':body for u,body in self.pages.items()}
        fixture.Discovery.test_stock_auto_registers_distinct_questions_without_approval(self)

    def test_listing_never_supplies_a_cluster(self):
        for path in ('/', '/index.html','/topic/index.html','/topic/search/index.html',
                     '/resources/results/index.html','/topic/guide/index.html?q=abc'):
            self.assertFalse(supply823.article('https://fixture.edu'+path))

    def test_alternatives_filter_and_rotate(self):
        links={'https://a.edu/search/study-notes':'study notes',
               'https://a.edu/skills/study-notes/index.html':'study notes',
               'https://b.edu/study-notes':'study notes',
               'https://c.edu/study-notes':'study notes'}
        ages={'https://c.edu/study-notes':dict(at=1)}
        with patch('review822.replacement_index',return_value=links):
            urls=list(evidence818.alternatives(dict(terms=['study','notes']),
                      dict(potential_by_org={}),{},ages))
        self.assertEqual(set(urls),set(list(links)[1:]))
        self.assertEqual(urls[-1],'https://c.edu/study-notes')

    def test_new_instructions_after_independence(self):
        links={'https://a.edu/study-notes':'study notes'}
        with patch('review822.replacement_index',return_value=links):
            def leads(counts):
                return list(evidence818.alternatives(dict(terms=['study','notes']),
                            dict(potential_by_org=counts),{},{}))
            self.assertFalse(leads({'a.edu':4,'b.edu':4}))
            self.assertEqual(leads({'a.edu':4,'b.edu':4,'c.edu':4}),list(links))

    def test_empty_group_does_not_return_in_a_different_batch(self):
        import os
        import json
        import topic814
        from unittest.mock import Mock
        model=Mock(return_value=dict(ideas=[],overlaps=[]))
        with patch('feasibility85.pictures',return_value=[1,2,3]),patch('budget82.bind'),patch('auto82.excluded',return_value=[]):
            for n in (1,2):
                pages={u:t for u,t in self.pages.items() if int(u[-1])<n}
                with patch.dict(os.environ,GITHUB_RUN_ID=str(n)):
                    topic814.proposals(model,pages,{},[],set())
        self.assertEqual(model.call_count,2)
        def terms(call):
            prompt=call.args[0]
            return set(json.loads(prompt[prompt.index('{"categories"'):])['passages'])
        first,second=map(terms,model.call_args_list)
        self.assertTrue(first and second and first.isdisjoint(second))

    def test_new_instruction_same_owner(self):
        from conversion8233 import fingerprint
        pages=[('https://a.edu/skills',('a.edu',))]
        def key(text):
            return supply823.empty_group(fingerprint('camera tripod',[(0,text)],pages))
        self.assertEqual(key('Check the tripod legs.'),key('CHECK the tripod legs!'))
        self.assertNotEqual(key('Check the tripod legs.'),key('Check the tripod head before mounting the camera.'))
