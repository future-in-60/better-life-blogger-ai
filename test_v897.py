"""Synthetic 49160040339 sequence. No production excerpts or network."""
import contextlib
import io
import json
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import audit895 as audit
import budget82 as b
import main
import research893 as metrics
from resilience import ServicePaused, retry
import targeted884 as t
import test_v893


class ServerError(Exception):
    code=503


class FollowUp(unittest.TestCase):
    setUp=test_v893.ResearchYield.setUp
    snapshot=test_v893.ResearchYield.snapshot

    def interrupted(self,concentrated=False):
        urls=['https://www.cdc.gov/walk','https://school.edu/walk','https://other.edu/walk']
        self.q='How can a beginner turn walking for pleasure into a regular outdoor pastime?'
        b.bind(self.q)
        self.pages=dict.fromkeys(urls,'')
        for i in range(59):
            word=audit.digest(i)[:20]
            self.pages[urls[0 if i<11 else i%3]]+=f'Walking {word} outdoor practice {word} for pleasure along a familiar route {word}.\n'
        _,keys,_,_,self.path,old,_,_=t.restore(self.q,self.pages)
        pending={str(i):(urls[0],s) for i,s in enumerate(self.pages[urls[0]].splitlines()[:11],1)}
        old.update(question=self.q,keys=keys,pending=pending,seen=list(pending.values()),verified=[])
        old['pending_sha256']=audit.pending_digest(old)
        b.atomic(self.path,old)
        attempts=[]
        def send(prompt,stage):
            b.reserve(stage)
            keys=[k for doc in audit.payload(prompt)['documents'].values() for k in doc]
            if not concentrated:
                keys.sort(key=int)
            attempts.append((stage,len(keys)))
            if len(attempts)==3:
                return retry(Mock(side_effect=ServerError()),lambda _:None,sleep=self.fail)
            n=3 if len(attempts)==1 else 14
            return dict(status='READY FOR REVIEW',blockers=[],excerpts=keys[:n],
                        rejections=[dict(id=k,reason='indirect') for k in keys[n:]])
        # Match the fixture timestamp so TTL and daily ledger operate on the same clock.
        now=[old["created"]]
        with patch.dict(os.environ,STOP_ON_LIMIT='1'),patch('budget82.time.time',lambda:now[0]), \
                patch('budget82.time.sleep',lambda n:now.__setitem__(0,now[0]+n)):
            with self.assertRaisesRegex(ServicePaused,'503'):
                t.collect(self.q,self.pages,send,[])
        self.assertEqual(attempts,[('excerpts',11),('source_check',48),('excerpts',14)])

    def test_cdc_and_pending_survive_without_new_charge(self):
        self.interrupted()
        state=self.snapshot()
        self.assertEqual(state['events'][-1]['status'],'interrupted')
        self.assertEqual(len(state['pending']),14)
        self.assertEqual(metrics.distribution(state['verified']),{'cdc.gov':3})
        self.assertEqual(audit.pending_digest(state),state['pending_sha256'])
        before=b.LEDGER.read_bytes()
        for _ in range(2):
            counts=t.potential(self.q,self.pages)
            self.assertEqual(counts['verified'],3)
            self.assertEqual(sum(counts['waiting_by_org'].values()),14)
            self.assertEqual(counts['waiting_by_org'],state['events'][-1]['submitted_by_org'])
            self.assertEqual(counts['institutions'],1)
        self.assertEqual(before,b.LEDGER.read_bytes())
        self.assertEqual(b.read()['manuscripts'][b.identity(self.q)]['total'],3)

    def test_all_pending_from_one_more_institution_is_insufficient(self):
        self.interrupted(concentrated=True)
        counts=t.potential(self.q,self.pages)
        self.assertEqual(counts['potential_orgs'],2)
        self.assertFalse(counts['possible'])
        self.assertEqual(counts['verified'],3)

    def test_mixed_pending_and_approved_denied(self):
        self.interrupted()
        state=self.snapshot()
        row=state['verified'][0]
        state['pending']['1']=[row['url'],row['excerpt']]
        state['pending_sha256']=audit.pending_digest(state)
        b.atomic(self.path,state)
        with self.assertRaisesRegex(ServicePaused,'already verified'):
            t.restore(self.q,self.pages)

    def test_url_or_digest_change_does_not_reuse(self):
        self.interrupted()
        state=self.snapshot()
        key=next(iter(state['pending']))
        url=state['pending'][key][0]
        self.assertFalse(t.restore(self.q,{**self.pages,url:self.pages[url]+'Changed context'})[-1])
        state['pending'][key][0]='https://wrong.edu/'
        b.atomic(self.path,state)
        with self.assertRaisesRegex(ServicePaused,'digest'):
            t.restore(self.q,self.pages)
        state['pending_sha256']=audit.pending_digest(state)
        b.atomic(self.path,state)
        with self.assertRaises(ServicePaused):
            t.restore(self.q,self.pages)

    def test_next_run_can_choose_diverse_candidate_without_losing_pending(self):
        self.interrupted()
        previous=self.path.read_bytes()
        walking=t.potential(self.q,self.pages)
        other=dict(walking,verified=7,institutions=4,pending=0,remaining=120,reachable=120,possible=True)
        candidates=[dict(question=q,live85={},usable=3,candidates85=list(range(7))) for q in (self.q,'study')]
        self.assertTrue(walking['possible'],walking)
        with patch('targeted884.potential',side_effect=[walking,other]):
            self.assertEqual([x['question'] for x in metrics.portfolio(candidates)],['study',self.q])
        self.assertEqual(previous,self.path.read_bytes())
        with patch('targeted884.remaining',return_value=(12,0)):
            self.assertFalse(t.potential(self.q,self.pages)['possible'])

    def test_verified_snapshot_cannot_add_or_drop_evidence(self):
        self.interrupted()
        state=self.snapshot()
        state['verified'].pop()
        b.atomic(self.path,state)
        with self.assertRaisesRegex(ServicePaused,'Verified research digest'):
            t.restore(self.q,self.pages)

    def test_success_headers_are_not_exposed(self):
        secret='private-auth'
        sdk=SimpleNamespace(headers={'x-goog-request-id':secret,'Authorization':secret})
        report=audit.outcome(response=SimpleNamespace(sdk_http_response=sdk))
        self.assertEqual(list(report),['request_id_sha256'])
        self.assertNotIn(secret,json.dumps(report))

    def test_usage_diagnostics_do_not_disclose_text_or_headers(self):
        secret='PRIVATE-MATERIAL'
        error=ServerError(secret)
        error.response=SimpleNamespace(headers={'x-request-id':secret,'Authorization':secret})
        client=Mock()
        client.models.generate_content.side_effect=error
        prompt='Research 893. '+json.dumps(dict(question=secret,documents={secret:{'1':secret}},
                                                 original_paragraphs={'1':secret}))
        output=io.StringIO()
        with patch.dict(os.environ,GITHUB_ACTIONS='true'),contextlib.redirect_stdout(output), \
                patch.object(main,'MODEL_CALLS',main.Counter()),self.assertRaises(ServerError):
            main.invoke_model(client,'excerpts',model=b.PRIMARY,contents=prompt,
                              config=SimpleNamespace(response_json_schema={},max_output_tokens=2048))
        data=Path('output/usage.jsonl').read_text()
        self.assertNotIn(secret,output.getvalue()+data)
        record=json.loads(data)
        self.assertEqual((record['http'],record['sdk_error']),(503,'ServerError'))
        for field in ('prompt_sha256','documents_sha256','schema_sha256','request_id_sha256'):
            self.assertEqual(len(record[field]),64)
        self.assertEqual(record['contexts'],1)
        self.assertEqual(record['context_bytes'],len(secret))
        self.assertGreaterEqual(record['elapsed_ms'],0)
        import runpy,sys
        notices=io.StringIO()
        with patch.object(sys,'argv',['audit88.py','end']),contextlib.redirect_stdout(notices):
            runpy.run_module('audit88',run_name='__main__')
        self.assertIn(record['prompt_sha256'],notices.getvalue())
        self.assertNotIn(secret,notices.getvalue())
