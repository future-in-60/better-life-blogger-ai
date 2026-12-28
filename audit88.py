"""Report state continuity without exposing prompts, manuscript text or credentials."""
import hashlib
import json
import os
import sys
from pathlib import Path
import budget82
import queue87


def snapshot():
    if not budget82.LEDGER.is_file():
        raise ValueError('Missing usage ledger')
    ledger=json.loads(budget82.LEDGER.read_text())
    rows=queue87.approvals()
    counts=ledger.get('manuscripts',{})
    return dict(day=ledger['day'],daily={k:sum(v['stages'].values()) for k,v in ledger.get('days',{}).items()},total=sum(ledger['stages'].values()),
                ledger_sha=hashlib.sha256(budget82.LEDGER.read_bytes()).hexdigest(),
                manuscripts=len(counts),tracked_calls=sum(r['total'] for r in counts.values()),
                history=[r['category'] for r in rows if r['kind']=='new'][-12:],
                approvals=len(rows))


def receipt(root, path):
    row=json.loads(path.read_text())
    if (row['status']!='READY' or row['digest']!=queue87.digest(root)
            or row['run']!=os.environ['GITHUB_RUN_ID'] or row!=queue87.approvals()[-1]):
        raise ValueError('Approval or digest mismatch')
    return dict(verified_digest=row['digest'],kind=row['kind'],category=row['category'])


def readability(root):
    import re
    from bs4 import BeautifulSoup
    doc=BeautifulSoup((root/'article.html').read_text(),'html.parser')
    for tag in doc.select('figure,script,style'):
        tag.decompose()
    paragraphs=doc.select('article p')
    text=[p.get_text(' ',strip=True) for p in paragraphs]
    lengths=[len(s.split()) for p in text for s in re.split(r'(?<=[.!?])\s+',p) if s]
    terms=lambda t:set(re.findall('[a-z]{5,}',t.casefold()))
    topic=terms(doc.h1.get_text()) if doc.h1 else set()
    return dict(paragraphs=len(text),linked=sum(bool(p.select_one('a[href]')) for p in paragraphs),
                duplicates=len(text)-len(set(text)),headings=len(doc.select('article h2')),
                sentences=len(lengths),over35=sum(n>35 for n in lengths),
                lead_title_overlap=len(topic & terms(' '.join(text[:2]))),title_terms=len(topic))


def model_totals(rows):
    # Transport success is distinct from a semantic or editorial approval.
    counts={}
    seen=set()
    for row in rows:
        number=row['attempt']
        if number in seen:
            raise ValueError('Duplicate usage record')
        seen.add(number)
        item=counts.setdefault(row['model_id'],dict(requests=0,responses=0,tokens=0,
            missing_tokens=0,errors={},retries=0,retry_responses=0,fallback_calls=0))
        item['requests']+=1
        error=row.get('error')
        if error:
            item['errors'][error]=item['errors'].get(error,0)+1
        else:
            item['responses']+=1
        if row.get('switch'):
            item['fallback_calls']+=1
        elif row.get('retry_index'):
            item['retries']+=1
            item['retry_responses']+=int(not error)
        if row.get('actual_total') is None:
            item['missing_tokens']+=1
        else:
            item['tokens']+=row['actual_total']
    return counts


if __name__=='__main__':
    phase=sys.argv[1]
    report=dict(phase=phase,**snapshot())
    if phase=='start':
        report['cache']=os.environ['MATCHED_CACHE']
        if not report['cache']:
            raise ValueError('Cache not restored')
    if phase=='end':
        from ready815 import ROOT
        states={}
        for f in ROOT.glob('*/state.json'):
            entry=json.loads(f.read_text())
            states[entry['stage']]=states.get(entry['stage'],0)+1
        events=[e for f in ROOT.glob('*/state.json') for e in json.loads(f.read_text())['events']
                if e['run']==os.getenv('GITHUB_RUN_ID') and e['stage815'] in ('VERIFIED','VISUAL','READY','WRITING')]
        print('::notice::'+json.dumps(dict(stage815='inventory',counts=states,events=events)))
        # Emit the ledger before per-batch notices consume GitHub's display limit.
        print('::notice::'+json.dumps(report))
        from topic814 import finish,summary
        finish(Path('output'))
        if Path('output/hold84.json').exists():
            from ready815 import note
            hold=json.loads(Path('output/hold84.json').read_text())
            q=hold.get('question')
            if q:
                paused=(hold.get('pause') or {}).get('kind') in ('server','quota')
                note(q,'RETRY_WAIT' if paused else 'HOLD')
        summary()
        from supply819 import emit
        emit()
        import inventory820
        inventory820.summary()
        for name in ('usage','research-yield','batches'):
            path=Path('output')/(name+'.jsonl')
            if path.exists():
                rows=[json.loads(line) for line in path.read_text().splitlines()]
                if name=='research-yield':
                    admission=[r for r in rows if r.get('stage')=='research_admission']
                    if admission:
                        print('::notice::'+json.dumps(dict(stock_decisions=admission)))
                if name=='usage':
                    totals=model_totals(rows)
                    budget82.atomic(Path('checkpoint/models812')/(os.getenv('GITHUB_RUN_ID','local')+'-'+os.getenv('GITHUB_RUN_ATTEMPT','1')+'.json'),totals)
                    print('::notice::'+json.dumps(dict(model_totals=totals)))
                for i in range(0,len(rows),6):
                    print('::notice::'+json.dumps({name+'_records':rows[i:i+6]}))
    if phase=='approved':
        report.update(receipt(Path('exported'),Path('verdict/approval.json')))
        from runtime812 import mark
        mark('INSPECT',digest=report['verified_digest'])
        report['readability']=readability(Path('exported'))
        # Distinct source identities only; no raw URLs, excerpts or draft content.
        checked=json.loads(Path('exported/evidence-checked.json').read_text())
        catalog={url for group in json.loads(Path('guides82.json').read_text()).values() for url in group}
        report['outside_catalog']=sorted({hashlib.sha256(e['url'].encode()).hexdigest() for e in checked if e['url'] not in catalog})
        from topic814 import finish,summary
        finish(Path('exported'),True)
        from ready815 import note
        note(json.loads(Path('exported/selection.json').read_text())['question'],'APPROVED')
        mark('APPROVE',digest=report['verified_digest'])
        mark('READY_FOR_REVIEW',digest=report['verified_digest'])
    if phase in ('start','end'):
        from lifecycle82412 import snapshot as inventory
        inventory(phase)
    if phase!='end':
        print('::notice::'+json.dumps(report))
