"""Read-only import of 8.8.4 AUTO previews, including pre-audit outages."""
import hashlib
import json
from collections import Counter
from pathlib import Path

import budget82
import editorial83
from blocks864 import inventory, require
from quality import audit
from research import dedupe, sufficient
from source_first import institution

SHORT_RUN='49199497805'
SHORT_ORIGIN=('c3203b5e8da8f1e774029a45ecf1a788154323b5','loneliness',641,15,
              '6d14cf6015552cf25b87457bb47e177b5aab1dd6cdc3e9d89aee86c93f718e77')

# End-of-run ledger hashes from the original workflow notices, not portable reports.
ORIGINS = {
    '49105134679': ('a05217b7c7510d6a66902e7c6d6f990e1cce7e35','birds',1059,18,
                    'cd85a28df0d8a83a6aa0996a1332977141602022f61350160876637ae7698209'),
    '49104865805': ('c5040f31e9bd54af2b3e4ec6dbfb7aa76562d1a1','procrastination',629,15,
                    '1caa28682849b8e6bc7c60c0a58f89539df15eea5e2fff3983ecbeee81c7b01a'),
}


def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def validate_usage(run,question,read,expected):
    ledger = Path('source86/gemini-budget.json').read_bytes()
    require(hashlib.sha256(ledger).hexdigest()==expected,'Original ledger digest mismatch')
    original = json.loads(ledger)
    key = budget82.identity(question)
    prior = original['manuscripts'][key]
    current = budget82.read()
    active = current['manuscripts'][key]
    report = read('gemini-budget')
    require(report['manuscript']==prior and original['run']==report['run']==[run,'1']
            and all(original[k]==report[k] for k in ('run_calls','research_calls','stages','models')),
            'Usage report mismatch')
    require(all(current['runs'].get(k)==v for k,v in original['runs'].items())
            and active['total']-prior['total']==active['recovery']-prior['recovery']>=0
            and active['rounds'][:len(prior['rounds'])]==prior['rounds'],
            'Usage or revision history rollback')
    events = [json.loads(line) for line in Path('previous/usage.jsonl').read_text().splitlines()]
    require([e['attempt'] for e in events]==list(range(1,report['run_calls']+1))
            and Counter(e['stage'] for e in events)==read('model-calls')
            and original['runs'][run+'/1']==[len(events),sum(e['stage'] in budget82.RESEARCH for e in events)],
            'Missing or duplicated attempts')
    return events[-1],prior


def validate(run,state,read):
    from main import clean
    require(run in ORIGINS or run==SHORT_RUN,'Unregistered origin')
    commit,guide,words,count,ledger = SHORT_ORIGIN if run==SHORT_RUN else ORIGINS[run]
    selection = read('selection')
    require(read('run-info')['commit']==commit and selection['guide']==guide,'Origin mismatch')
    q = selection['question']
    draft = state['draft']
    article = read('write')
    evidence = read('evidence-checked')
    urls = {e['url'] for e in evidence}
    body = editorial83.deduplicate(clean(article['body'],urls))
    require(dict(article,body=body)==draft and state['stage']=='review','Normalized draft mismatch')
    log = draft['evidence_log']
    links = {url for row in inventory(draft,evidence) for url in row['links']}
    require(audit(body,log)['words']==words and len(dedupe(log))==len(dedupe(evidence))==len(evidence)==count
            and sufficient(log) and len({institution(e['url']) for e in log})>=3
            and all(c['url'] in links and c['claim'].strip() for c in log),'Draft or citation mismatch')
    key = budget82.identity(q)
    research = json.loads((Path('source86/targeted884')/key/(run+'-1.json')).read_text())
    require(research['question']==q and research['verified']==evidence,'Research snapshot mismatch')
    last,prior = validate_usage(run,q,read,ledger)
    hold = read('hold84')
    require(hold==json.loads(Path('source86/last-hold84.json').read_text())
            and hold['delivery']['status']=='HOLD' and not hold['delivery']['blogger_write_attempted'],
            'HOLD snapshot mismatch')
    if run==SHORT_RUN:
        from grounded89 import bindings
        require(q=='How can you cope with loneliness and find social support after a life change?'
                and draft.get('bound89') and len(bindings(draft,evidence)['sources'])==15
                and len({institution(e['url']) for e in log})==4
                and last['stage']=='repair_parts' and not last.get('error')
                and prior==dict(total=9,recovery=0,rounds=['new-0'])
                and hold['pause']==read('pause') and hold['pause']['reason']=='No supported extension'
                and not hold['review'] and not state.get('review') and not state.get('findings')
                and not draft['blockers'],'Unexpected short draft checkpoint')
        review={}
    elif guide=='birds':
        require(last['stage']=='claim_audit' and last.get('error')=='503'
                and hold['pause']==read('pause') and hold['pause']['kind']=='server'
                and not hold['review'] and not state.get('review') and not state.get('findings')
                and not prior['rounds'] and not draft['blockers'],'Unexpected pre-audit state')
        review = {}
    else:
        review = read('review')
        require(hold['review']==review and prior['rounds']==['new-0']
                and draft['status']=='HOLD' and draft['blockers'],'Unexpected length HOLD')
    report = dict(source_run=run,body_sha256=hashlib.sha256(body.encode()).hexdigest(),
                  citations_sha256=fingerprint(log),evidence_sha256=fingerprint(evidence),
                  words=words,evidence=count,prior=prior,last_stage=last['stage'])
    budget82.atomic(Path('output/source-integrity.json'),report)
    print('::notice::'+json.dumps(report))
    return draft,review


def verify_progress(folder,progress):
    snapshots = list(folder.glob('[0-9]*-*.json'))
    require(snapshots and progress==json.loads(max(snapshots,key=lambda p:int(p.stem.rsplit('-',1)[1])).read_text()),
            'Recovery pointer mismatch')
    if progress['stage'] in ('final-review','photos'):
        require('mapping' in progress,'Missing mapping')
