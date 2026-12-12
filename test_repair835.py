import unittest
from unittest.mock import Mock
import httpx
from repair835 import repair,duplicate_sentences
from resilience import error_kind,ServicePaused
from bs4 import BeautifulSoup
from response_guard import normalize


class Repairs(unittest.TestCase):
    def setUp(self):
        self.log=[dict(url=f'https://agency{i%3}.gov',excerpt=('refrigerator thermometer '+chr(97+i)+'sample ')*6,claim='test') for i in range(18)]
        self.log=[dict(e,excerpt=e['excerpt']+(' '+chr(97+i)*8)*10) for i,e in enumerate(self.log)]
        links=''.join(f'<a href="{e["url"]}">source</a>' for e in self.log[:3])
        self.draft=dict(title='Food',question='What about a power outage?',evidence_log=self.log,
            body='<h2>Intro</h2><p>Keep this.</p><h2>Decision</h2><p>Hypothetical milk at 42°F for three hours.</p><h2>Later</h2><p>Replace me</p><p>'+links+' word'*820+'</p>')
        self.saved=Mock()

    def run_edit(self,generate,ids):
        return repair(generate,self.draft,dict(rejected=ids,blockers=['Fix']),self.log,self.saved)

    def test_offline(self):
        result=self.run_edit(self.fail,[3])
        self.assertNotIn('42',result['body'])
        self.assertIn('Keep this.',result['body'])
        self.assertEqual(len(result['evidence_log']),18)
        self.assertIsNone(self.saved.call_args.args[1])

    def test_interrupted(self):
        with self.assertRaises(ServicePaused):
            self.run_edit(Mock(side_effect=ServicePaused()),[3,5])
        self.draft,remaining,*_=self.saved.call_args.args
        self.assertEqual(remaining['rejected'],[5])
        call=Mock(return_value=normalize('{"parts":[{"text":"Edited.","source":0}]}','repair_parts'))
        result=self.run_edit(call,[5])
        self.assertIn('Edited.',result['body'])
        self.assertNotIn('42',result['body'])
        self.assertNotIn('word '*100,call.call_args.args[0])
        self.assertEqual(call.call_count,1)

    def test_unsafe(self):
        for html in ['<p>42°F</p>','<p>x</p><p>y</p>','<p><script>x</script></p>','']:
            self.assertIsNone(self.run_edit(Mock(return_value=dict(parts=[dict(text=html,source=0)])),[5]))
        self.saved.assert_not_called()

    def test_duplicate(self):
        text='This sentence should appear exactly once.'
        self.assertEqual(duplicate_sentences(BeautifulSoup('<p>'+text+' '+text+'</p>','html.parser').p).text,text)

    def test_types(self):
        self.assertEqual(error_kind(RuntimeError()),'sdk')
        self.assertEqual(error_kind(httpx.ReadTimeout('test')),'network')
        self.assertEqual(error_kind(Mock(code=503)),'server')

    def test_remove_and_keep_other_indices(self):
        self.draft['body']=self.draft['body'].replace('<p>Replace me','<p>Keep.</p><p>Imagine 45°F.</p><p>Replace me')
        review=dict(rejected=[6,7],blockers=['Block 6: Unverified quantity'])
        call=Mock(return_value=dict(parts=[dict(text='Edited.',source=0)]))
        result=repair(call,self.draft,review,self.log,self.saved)
        self.assertNotIn('45°F',result['body'])
        self.assertIn('Edited.',result['body'])
        self.assertEqual(self.saved.call_args_list[0].args[1]['rejected'],[6])

    def test_anchor_only_in_rejected(self):
        url='https://www.cdc.gov/food-safety/'
        self.log[0]['url']=url
        anchor=f'<a href="{url}">www.cdc.gov</a>'
        self.draft['body']=self.draft['body'].replace('Replace me',anchor).replace('Keep this.',anchor)
        result=self.run_edit(self.fail,[5])
        self.assertEqual(result['body'].count(anchor),1)
        self.assertIn(f'<a href="{url}">CDC power outage guidance</a>',result['body'])
        self.assertEqual(self.saved.call_args.args[-1],'python')

    def test_locked_url_and_log(self):
        self.draft['body']=self.draft['body'].replace('Replace me','<a href="https://agency0.gov">agency0.gov</a>')
        result=repair(self.fail,self.draft,dict(rejected=[5],blockers=['link']),self.log,self.saved,locked=True)
        self.assertEqual(result['evidence_log'],self.log)
        def urls(article):
            return [a['href'] for a in BeautifulSoup(article['body'],'html.parser').select('a')]
        self.assertEqual(urls(result),urls(self.draft))
        self.assertNotEqual(result['body'],self.draft['body'])

    def test_locked_prompt_excludes_other_sources(self):
        self.draft['body']=self.draft['body'].replace('Replace me','Defect <a href="https://agency0.gov">Source</a>')
        call=Mock(return_value=dict(parts=[dict(text='Supported.',source=0)]))
        updated=repair(call,self.draft,dict(rejected=[5],blockers=['Defect']),self.log,self.saved,locked=True)
        self.assertNotIn('agency1.gov',call.call_args.args[0])
        self.assertIn('Supported.',updated['body'])
