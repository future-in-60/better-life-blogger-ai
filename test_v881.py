import json
import unittest
from unittest.mock import patch,Mock
from types import SimpleNamespace
import batch841 as batch
import budget82
from resilience import ServicePaused


class Batches(unittest.TestCase):
    def test_roundtrip_multibyte(self):
        entries={str(i):(f'https://u{i//40}.edu/p','é'*290+str(i)) for i in range(120)}
        seen=[]
        for group,prompt in batch.batches('Q',entries,batch.SELECT):
            self.assertLessEqual(len(prompt.encode()),batch.MAX_BYTES)
            docs=json.loads(prompt[len(batch.SELECT):])['documents']
            for url,items in docs.items():
                for k,text in items.items():
                    self.assertEqual(entries[k],(url,text))
                    seen.append(k)
        self.assertEqual(seen,list(entries))

    def test_dedup_cross_batch_injection_and_hold(self):
        pages={f'https://u{i}.edu/p':'\n'.join(
            'A useful step for study planning and practice with well defined learning goals '+chr(65+i*7+j)*80
            for j in range(7)) for i in range(3)}
        pages['https://u0.edu/p']+='\n'+pages['https://u1.edu/p'].splitlines()[0]
        checked=[]
        audited=[]
        def generate(prompt,stage):
            docs=json.loads(prompt[prompt.index('{'):])['documents']
            ids=[k for group in docs.values() for k in group]
            (checked if stage=='source_check' else audited).extend(ids)
            if '1' in ids:
                return dict(status='HOLD',blockers=['not relevant'],excerpts=ids)
            return dict(status='READY FOR REVIEW',blockers=[],excerpts=ids+ids+['1','999'])
        with patch.object(batch,'MAX_ITEMS',5),patch('sources81.store'):
            rows=batch.collect('study',pages,generate,[])
        self.assertEqual(len(set(checked)),21)
        self.assertEqual(len(checked),21)
        self.assertEqual(audited,checked[5:])
        self.assertEqual(len(rows),16)
        self.assertTrue(all(r['excerpt'] in pages[r['url']] for r in rows))
        self.assertTrue(batch.r.sufficient(rows))

    def test_oversized_single_excerpt(self):
        with self.assertRaises(ServicePaused):
            list(batch.batches('Q',{'2':('url','x'*16000)},batch.SELECT))

    def test_report_unknown_on_error_and_real_usage(self):
        reports=[]
        def capture(msg,**kwargs):
            reports.append(json.loads(msg.split('::notice::')[-1])['usage'])
        state=dict(run_calls=1,tokens=[[0,59500]])
        with patch('budget82.locked'),patch('budget82._reserve',return_value=state),\
                patch('budget82.save'),patch('builtins.print',capture):
            for code in (503,429):
                err=RuntimeError('per minute')
                err.code=code
                with self.assertRaises(RuntimeError):
                    budget82.invoke('source_check',Mock(side_effect=err),estimate=59500,input_bytes=49260)
                self.assertEqual(reports[-1]['error'],str(code))
                self.assertIsNone(reports[-1]['actual_total'])
                self.assertEqual(state['tokens'][0][1],59500)
            meta=SimpleNamespace(prompt_token_count=510,candidates_token_count=40,total_token_count=560)
            budget82.invoke('source_check',lambda:SimpleNamespace(usage_metadata=meta),estimate=6500,input_bytes=2404)
            self.assertEqual(reports[-1]['actual_total'],560)
            self.assertEqual(reports[-1]['reserved_tpm'],6500)
            self.assertEqual(state['tokens'][0][1],560)

    def test_document_boundary_not_two_item_tail(self):
        entries={str(i):(f'https://a{i//38}.edu/guide','text '+str(i)) for i in range(114)}
        sizes=[len(g) for g,_ in batch.batches('question',entries,batch.SELECT)]
        self.assertEqual(sizes,[38,38,38])

    def test_complete_attempt_trace(self):
        from pathlib import Path
        import tempfile,contextlib,io
        with tempfile.TemporaryDirectory() as d, patch.dict('os.environ',GITHUB_ACTIONS='true'), \
                patch('budget82.REPORT',Path(d)/'report.json'),patch('budget82.locked'), \
                patch('budget82._reserve',side_effect=[dict(run_calls=i) for i in range(1,13)]),contextlib.redirect_stdout(io.StringIO()):
            for i in range(12):
                budget82.invoke('source_check',lambda:None,estimate=4000,input_bytes=100)
            saved=[json.loads(s) for s in (Path(d)/'usage.jsonl').read_text().splitlines()]
            self.assertEqual([r['attempt'] for r in saved],list(range(1,13)))
            self.assertTrue(all(r['actual_total'] is None for r in saved))
