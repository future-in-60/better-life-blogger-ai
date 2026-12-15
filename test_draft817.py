import os
import unittest
from unittest.mock import Mock,patch
import draft817 as d

class Save(unittest.TestCase):
    @patch.dict(os.environ,NEW_CATEGORY='Relationships',GITHUB_RUN_ATTEMPT='1')
    @patch('main.google_token',return_value='dummy')
    @patch('draft817.payload',return_value=dict(title='Title',content='Content'))
    @patch('draft817.receipt',return_value=dict(kind='new',category='Relationships'))
    @patch('requests.request')
    def test_private(self,http,receipt,payload,token):
        http.return_value.status_code=200
        http.return_value.json.side_effect=[dict(id='123'),dict(status='DRAFT',**payload.return_value)]
        with patch("builtins.print"):
            d.save(None,None)
        self.assertEqual(http.call_args_list[0].kwargs['params'],{'isDraft':'true'})
        self.assertEqual(http.call_args_list[1].args[0],'GET')
        receipt.return_value['kind']='recovery'
        with self.assertRaises(ValueError):
            d.save(None,None)
        self.assertEqual(http.call_count,2)

    def test_research_with_transport_loss(self):
        from targeted884 import productive_cap,candidate_slots
        events=[dict(status='interrupted')]*3
        self.assertEqual(productive_cap(6,11,9,3,0,3,events),8)
        self.assertEqual(productive_cap(6,11,9,3,0,3,[]),6)
        self.assertEqual(productive_cap(6,11,9,2,0,3,events),6)
        self.assertEqual(candidate_slots(8,3,1,(7,1)),1)

    def test_bridge_needs_live_content(self):
        import feasibility85 as f
        urls=['https://www.cdc.gov/meal-planning','https://www.nih.gov/meal-planning',
              'https://www.fda.gov/grocery-planning']
        item=dict(question='How should grocery planning work?',urls=[])
        pages={u:'old' for u in urls[:2]}
        with patch('topic814.load',return_value=dict.fromkeys(urls,'Grocery planning')), \
             patch('research.fetch',return_value=''),patch.object(f,'screen') as screen:
            f.bridge(item,pages,{},[])
            self.assertEqual(screen.call_args.args[1],pages)
            with patch('research.fetch',return_value='new text') as fetch:
                f.bridge(item,pages,{},[])
                fetch.assert_called_once_with(urls[2],[])
                self.assertEqual(screen.call_args.args[1][urls[2]],'new text')
