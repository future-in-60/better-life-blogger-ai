import json
import os
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace

import audit895 as a
import budget82 as b
import main
import research893
import targeted884 as t
import test_v893
from resilience import retry, ServicePaused
from schemas import schema_for


class InterruptedAudit(unittest.TestCase):
    setUp = test_v893.ResearchYield.setUp
    snapshot = test_v893.ResearchYield.snapshot

    def interrupt(self):
        prompts = []
        def send(prompt, stage):
            if stage == 'source_check':
                value = self.yes(prompt,stage)
                value['excerpts'] = value['excerpts'][:11]
                return value
            prompts.append(prompt)
            raise ServicePaused('503')
        with self.assertRaisesRegex(ServicePaused,'503'):
            t.collect(self.q,self.pages,send,[])
        self.assertEqual(len(self.snapshot()['pending']),11)
        self.assertFalse(self.snapshot()['verified'])
        return prompts[0]

    def test_repeat_exact_11_including_legacy(self):
        first = self.interrupt()
        self.assertEqual(first,self.interrupt())
        path=t.ROOT/b.identity(self.q)/'current.json'
        state=self.snapshot()
        del state['pending_sha256']
        b.atomic(path,state)
        self.assertEqual(first,self.interrupt())
        info=a.describe(first,{},'model',2048)
        self.assertEqual((info['items'],info['contexts']),(11,0))
        self.assertNotIn(self.q,json.dumps(info))

    def test_id_swap_stops_without_overwrite(self):
        self.interrupt()
        state=self.snapshot()
        d=state['pending']
        i,j=list(d)[:2]
        d[i],d[j]=d[j],d[i]
        b.atomic(t.ROOT/b.identity(self.q)/'current.json',state)
        with self.assertRaisesRegex(ServicePaused,'digest'):
            t.collect(self.q,self.pages,self.fail,[])
        self.assertEqual(self.snapshot(),state)

    def test_same_documents_with_and_without_context(self):
        docs=a.payload(self.interrupt())['documents']
        entries={k:(url,text) for url,doc in docs.items() for k,text in doc.items()}
        first=next(iter(entries))
        url,text=entries[first]
        page=text+' Check local conditions before starting.'
        contexts=t.original_paragraphs({url:page},{first:(url,text)})
        def build(ctx):
            prompt=next(t.batches(self.q,entries,t.AUDIT,contexts=ctx))[1]
            return a.describe(prompt,{},'model',2048)
        plain,full=build({}),build(contexts)
        self.assertEqual(full['documents_sha256'],plain['documents_sha256'])
        self.assertEqual(full['contexts'],1)
        self.assertGreater(full['prompt_bytes'],plain['prompt_bytes']+len(page.encode()))
        with self.assertRaises(ServicePaused):
            t.original_paragraphs({url:'unrelated'},{first:(url,text)})

    def test_schema_sdk(self):
        from google.genai.types import GenerateContentConfig
        schema=research893.rejection_schema(schema_for('excerpts'))
        cfg=GenerateContentConfig(response_mime_type='application/json',
                                  response_json_schema=schema,max_output_tokens=2048)
        self.assertEqual(cfg.response_json_schema,schema)
        self.assertEqual(schema['required'],['excerpts','rejections'])
        self.assertEqual(schema['properties']['excerpts'],dict(type='array',items=dict(type='string')))
        self.assertEqual(schema['properties']['rejections'],dict(type='array',items=dict(
            type='object',required=['id','reason'],properties=dict(id=dict(type='string'),
            reason=dict(type='string',enum=['indirect','duplicate','incomplete','other'])))))

    def test_bad_responses_no_promotion(self):
        prompt=self.interrupt()
        key=next(iter(self.snapshot()['pending']))
        for obj in ([key],{},dict(excerpts=[key]),dict(excerpts=[key],rejections=[
                dict(id=key,reason='duplicate')]),dict(excerpts=['999'],rejections=[]),
                dict(excerpts=[],rejections=[dict(id=key,reason='bad')])):
            with self.subTest(obj=obj),patch('resilience.cached',return_value=obj):
                with self.assertRaises(ServicePaused):
                    t.collect(self.q,self.pages,main.generate,[])
                self.assertEqual(len(self.snapshot()['pending']),11)
                self.assertFalse(self.snapshot()['verified'])
        for raw,finish in [('','STOP'),('[]','STOP'),('{"excerpts":[],"rejections":[]}','MAX_TOKENS')]:
            with self.assertRaises(ServicePaused):
                a.validate_raw(prompt,SimpleNamespace(text=raw,candidates=[SimpleNamespace(finish_reason=finish)]))

    def test_503_single_charge(self):
        self.interrupt()
        err=Exception()
        err.code=503
        send=Mock(side_effect=err)
        events=[]
        def outage(prompt,stage):
            b.reserve(stage)
            retry(send,events.append,sleep=self.fail,fallback=self.fail)
        with patch.dict(os.environ,STOP_ON_LIMIT='1'), self.assertRaisesRegex(ServicePaused,'503'):
            t.collect(self.q,self.pages,outage,[])
        send.assert_called_once()
        self.assertFalse(events[0]['retry'])
        for _ in range(2):
            self.assertEqual(len(t.restore(self.q,self.pages)[-1]),11)
        self.assertEqual(b.read()['manuscripts'][b.identity(self.q)]['total'],1)

    def test_valid_decision_and_private_diagnostics(self):
        prompt=self.interrupt()
        keys=list(self.snapshot()['pending'])
        decision=dict(excerpts=keys[:1],rejections=[dict(id=k,reason='indirect') for k in keys[1:]])
        client=Mock()
        client.models.generate_content.return_value=SimpleNamespace(text=json.dumps(
            {'id_'+k:'supported' if k==keys[0] else 'indirect' for k in keys}),candidates=[])
        def invoke(stage,send,**kwargs):
            return send()
        with patch.object(b,'client',return_value=client),patch.object(b,'invoke',invoke), \
                patch.object(main,'save') as save,patch.object(main,'MODEL_CALLS',main.Counter()):
            self.assertEqual(main.generate(prompt,'excerpts'),decision)
            self.assertEqual(main.generate(prompt,'excerpts'),decision)
            client.models.generate_content.assert_called_once()
            info=next(c.args[1] for c in save.call_args_list if c.args[0]=='audit-request-1.json')
            self.assertEqual(info['items'],11)
            self.assertEqual(info['max_output_tokens'],2048)
            self.assertNotIn('school',json.dumps(info))
