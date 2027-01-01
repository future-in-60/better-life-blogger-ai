"""Offline examination of isolated checkpoint copies. Never imports the production entry point."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
from contextlib import chdir

import audit895
import budget82
import daily8123
import evidence818 as leases
import quality
import queue87
import ready815
import research
import sources81
import topic814

TTL = 7 * 86400
KEY = re.compile(r'blogger-auto-v84-\d+-[1-9]\d*(?:-approved)?')
HASH = re.compile('[a-f0-9]{64}')
ID = re.compile('[a-zA-Z0-9_-]{1,64}')
ROOT = leases.ROOT
BAD = (ValueError, TypeError, AttributeError, KeyError, OSError, IndexError)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tree(root):
    files = {}
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise ValueError('unsafe_link')
        files[str(path.relative_to(root))] = sha(path.read_bytes()) if path.is_file() else None
    return leases.digest(files)


def load(path, default=None):
    return json.loads(path.read_bytes()) if path.is_file() else default


def evidence(payload, registry, now):
    rows, valid = [], []
    for entry in payload['verified']:
        url, text = entry['url'], entry['excerpt']
        key = payload['keys'].get(url)
        rec = registry.get(key, {})
        linked = rec.get('question') == payload['task']['question'] and rec.get('url') == url
        created = rec.get('time') if linked else None
        status = 'registry_missing'
        if linked:
            binding = rec.get('binding')
            if text not in rec.get('excerpts', []):
                status = 'excerpt_missing'
            elif ('seal' in rec or 'binding' in rec) and (
                    not isinstance(binding, dict) or rec.get('seal') != audit895.digest(
                        [rec['question'], url, binding])):
                status = 'seal_mismatch'
            elif created is None:
                status = 'missing_time'
            elif now < created:
                status = 'future'
            elif now >= created + TTL:
                status = 'expired'
            else:
                valid.append(entry)
                status = 'local_match'
        rows.append(dict(excerpt_sha256=sha(text.encode()), url_sha256=sha(url.encode()),
                         registry_created=created, expires=created+TTL if created is not None else None,
                         status=status))
    return rows, research.dedupe(valid)


# Queue writers may persist arbitrary failure messages. Only expose fixed policy
# vocabulary; unknown values can be correlated by a short digest, never echoed.
REASONS = ('insufficient evidence', 'in progress', 'archived', 'overlap',
           'prewriting photo or budget HOLD', 'HOLD')
STAGES = ('research', 'writing', 'review', 'photos', 'overlap', 'selection',
          'editing', 'approval', 'metadata', 'outline', 'visual', 'prose89')
STATES = ('HOLD', 'APPROVED', 'RESEARCHING', 'RESEARCH_READY', 'EXHAUSTED')


def label(value, allowed):
    if value is None:
        return None
    return value if value in allowed else 'other_'+sha(str(value).encode())[:12]


def source_record(q, path, offset, data, verdict):
    """One actual queue87 decision. File names are pseudonymized unless canonical."""
    key = budget82.identity(q)
    parts = path.parts
    source = {'approved87.json':'approval', 'tasks82.json':'legacy',
              'topics.json':'topics', 'pending-auto.json':'pending'}.get(
                  path.name if len(parts)<=2 else '', parts[1] if len(parts)>1 else 'legacy')
    locator = str(path)
    if len(parts)>2:
        slot = parts[2] if source!='queue87' else path.stem
        if not re.fullmatch(r'[0-9]{1,20}(-[0-9]{1,5})?',slot):
            slot = 'ref_'+sha(slot.encode())[:12]
        if source=='queue87':
            folder = parts[2] if HASH.fullmatch(parts[2]) else 'invalid'
            locator = f'checkpoint/queue87/{folder}/{slot}.json'
        else:
            locator = f'checkpoint/{source}/{slot}/{path.name}'
    stage, reason = data.get('stage'), data.get('reason')
    condition = verdict
    if verdict=='protected':
        if source!='queue87':
            condition=source+'_protection'
        elif stage!='research':
            condition='not_research'
        elif data.get('draft'):
            condition='draft_present'
        elif reason!='insufficient evidence':
            condition='reason_not_exempt'
        else:
            condition='path_mismatch'
    created = data.get('created',data.get('created_at'))
    run = str(data.get('run',''))
    event = ('pre_draft_miss' if verdict=='research_miss' else
             'retained_research' if stage=='research' else verdict)
    # queue87.enqueue does not persist draft presence or creation time.
    return dict(source=source, file=locator, offset=offset, event=event,
                run=run if re.fullmatch(r'[0-9]{1,20}(-[0-9]{1,5})?',run) else None,
                ref=sha(f'{path}#{offset}'.encode())[:16], question_hash=key,
                stage=label(stage,STAGES), status=label(data.get('status',data.get('state')),STATES),
                reason=label(reason,REASONS), created=created if type(created) in (int,float) else None,
                draft=bool(data['draft']) if 'draft' in data else None,
                nested_question=not bool(data.get('question')),
                condition=condition, contributes=verdict not in ('research_miss','topic'),
                legacy_exact=verdict!='topic')


def attach_history(row, records):
    contributors=sum(r['contributes'] for r in records)
    if bool(contributors)!=row['protected'] or any(r['legacy_exact'] for r in records)!=row['legacy_exact']:
        raise ValueError('inconsistent protection trace')
    result=('other_protection' if contributors else
            'exact_miss_removed' if row['self_history_removed'] else 'no_matching_miss')
    for record in records:
        record['target_guide'] = row['guide']
        # topics.json enters prior independently of the protected set.
        record['blocks_exact'] = record['contributes'] or record['condition']=='topic'
    if any(r['blocks_exact'] for r in records) != row['history_block']:
        raise ValueError('inconsistent exact history trace')
    row.update(contributors=contributors, records=records, exception_result=result)


def inspect_file(path, index, state, registry, now, history):
    key = path.stem
    raw = path.read_bytes()
    previous = index.get(key)
    row = dict(key=key, size=len(raw), sha256=sha(raw), exists=True, parsed=False,
               claimed=(ROOT/'claimed'/path.name).is_file(), photo_hold=(ROOT/'hold'/path.name).is_file(),
               index_guide=(previous or {}).get('guide'), decision='UNRESOLVED')
    row['index_check'] = ('index_absent' if not (ROOT/'inventory82412.json').exists() else
                          'unindexed' if previous is None else 'match'
                          if previous.get('sha256') == row['sha256'] else 'hash_changed')
    try:
        saved = json.loads(raw)
        row['parsed'] = True
        data = saved['payload']
        task = data['task']
        q = task['question']
        guide = task.get('guide')
        qid = budget82.identity(q)
        created = data['created']
        digest = leases.digest(data)
        row.update(guide=guide if isinstance(guide,str) and ID.fullmatch(guide) else None,
                   question_hash=qid, identity_valid=qid == key, payload_sha256=digest,
                   digest_valid=digest == saved['sha256'], created=created, expires=created+TTL,
                   saved_evidence=len(data['verified']))
        blocked, misses, approved, prior, sources = history
        records = sources.get(q, [])
        filtered = leases.ready_prior(q, prior)
        exact = any(r.get('question') == q for r in filtered)
        related = topic814.related(q, [r for r in filtered if r.get('question') != q])
        budget = None if state is None else state.get('manuscripts',{}).get(qid,{}).get('total',0)
        events = [r for r in records if r['source']=='queue87']
        hold = row['photo_hold'] or any(
            r['status']=='HOLD' or r['source'] in ('held','recovery86') or
            (r['source'] in ('queue87','pending') and
             (r['stage']!='research' or r['draft'] or r['reason'] in ('HOLD','prewriting photo or budget HOLD')))
            for r in records)
        checks, valid = evidence(data, registry, now)
        orgs = len({leases.institution(x['url']) for x in valid})
        files = len(set(data['files'].values()))
        matches = [r for r in filtered if r.get('question') != q and topic814.related(q,[r])]
        row.update(related_hashes=[budget82.identity(r.get('question') or r.get('title')) for r in matches[:3]],
                   exact_topic=any(r['condition']=='topic' for r in records),
                   protected=q in blocked, legacy_exact=q in blocked or q in misses,
                   approved=q in approved, hold=hold, research_events=sum(e.get('stage')=='research' for e in events),
                   research_miss=q in misses, self_history_removed=len(filtered)<len(prior),
                   history_block=exact, related_intent=related, used=budget,
                   remaining_budget=None if budget is None else 32-budget,
                   evidence=checks, locally_valid_evidence=len(valid),
                   expired_evidence=sum(c['status']=='expired' for c in checks),
                   institutions=orgs, words=sum(len(x['excerpt'].split()) for x in valid),
                   saved_photo_sources=files, ready_time_valid=0<=now-created<TTL)
        attach_history(row, records)
        # Mirror evidence818.queue ordering. Later checks describe stored material only.
        failures = [reason for reason, failed in (
            ('digest_mismatch',not row['digest_valid']), ('identity_mismatch',key!=qid),
            ('writing_budget',state is not None and budget82.stock_slots(state,q)<0),
            ('photo_hold',row['photo_hold']), ('expired_or_future',not row['ready_time_valid']),
            ('category',task['category'] not in queue87.CATEGORIES), ('claimed',row['claimed']),
            ('approved_question',q in approved), ('blocked_question',exact),
            ('related_intent',related), ('visual_history',ready815.exhausted(q,recovered=True)),
            ('institution_gap',orgs<3), ('evidence_count',len(valid)<15),
            ('evidence_words',row['words']<180), ('source_domains',not research.sufficient(valid)),
            ('photo_snapshot',files<3)) if failed]
        row.update(saved_evidence_criteria=research.sufficient(data['verified']),
                   saved_institutions=len({leases.institution(x['url']) for x in data['verified']}),
                   photo_snapshot_pass=files>=3, registry_ttl_seconds=TTL)
        row.update(first_rejection=next(iter(failures),None), additional=failures[1:],
                   decision='LOCAL_BLOCK' if failures else 'UNKNOWN_LEDGER' if state is None
                   else 'LOCAL_PASS')
    except BAD:
        row.update(first_rejection='invalid_record' if row['parsed'] else 'invalid_json')
    return row


def scan(now):
    idx = ROOT/'inventory82412.json'
    index = load(idx,{})
    if not isinstance(index,dict) or not all(isinstance(v,dict) for v in index.values()):
        raise ValueError('invalid_index')
    state = load(budget82.LEDGER)
    ledger_check = 'NOT_CHECKED'
    if state is not None and 'days' in state:
        try:
            daily8123.validate(state)
            ledger_check = 'valid'
        except (budget82.QuotaStop,*BAD):
            ledger_check = 'invalid'
            state = None
    registry = load(sources81.REGISTRY,{})
    misses = set()
    sources = {}

    def trace(q, path, offset, data, verdict):
        sources.setdefault(q, []).append(source_record(q, path, offset, data, verdict))

    blocked = queue87.blocked(research_history=misses, trace=trace)
    topics = quality.history()
    for i, row in enumerate(topics):
        if row.get('question'):
            trace(row['question'], Path('checkpoint/topics.json'), i, row, 'topic')
    approved = {r['question'] for r in queue87.approvals()}
    prior = topics+[dict(question=q) for q in blocked]
    prior.extend(leases.ResearchMiss(question=q) for q in misses-blocked)
    folder = ROOT/'ready'
    paths = sorted(folder.glob('*.json'))
    rows = [inspect_file(p,index,state,registry,now,(blocked,misses,approved,prior,sources)) for p in paths]
    missing = []
    for k in sorted(index.keys()-{p.stem for p in paths}):
        missing.append(dict(key=k,index_guide=index[k].get('guide'),exists=False,index_check='missing_file'))
    for row in rows+missing:
        if not isinstance(row.get('index_guide'),str) or not ID.fullmatch(row['index_guide']):
            row['index_guide']=None
    return dict(checkpoint_files=sum(p.is_file() for p in Path('checkpoint').rglob('*')),
                tracked_calls=sum(x['total'] for x in state.get('manuscripts',{}).values()) if state else None,
                ledger_sha=sha(budget82.LEDGER.read_bytes()) if state else None,
                ready_directory=folder.is_dir(), ready_files=len(paths), index_exists=idx.exists(),
                inventory=rows+missing, approvals=len(queue87.approvals()), ledger_present=budget82.LEDGER.exists(),
                ledger_check=ledger_check)


def examine(directory, requested, actual, hit, target, now=None):
    if not ID.fullmatch(target) or not KEY.fullmatch(requested):
        raise ValueError('invalid diagnostic input')
    report = dict(target=target, requested_checkpoint=requested,
                  actual_restored_checkpoint=actual if KEY.fullmatch(actual) else None,
                  cache_hit=hit, checked_at=time.time() if now is None else now,
                  external_sources='NOT_CHECKED', live_photos='NOT_CHECKED', blogger='NOT_CHECKED',
                  production_eligibility='NOT_CHECKED', final_decision='F')
    root = directory/'checkpoint'
    if actual!=requested or hit!='true' or not root.is_dir() or root.is_symlink():
        return dict(report,first_rejection='restore_unconfirmed')
    if not any(root.iterdir()):
        return dict(report,first_rejection='empty_checkpoint')
    before = tree(root)
    try:
        with chdir(directory):
            report.update(scan(report['checked_at']))
    except BAD:
        report.update(first_rejection='checkpoint_unreadable')
    finally:
        report.update(before=before,after=tree(root),tree_sha=before)
        report['unchanged']=report['after']==before
        if report['after']!=before:
            raise RuntimeError('checkpoint changed')
    if 'inventory' not in report:
        return report
    known = {budget82.identity(t['question']) for t in load(Path(__file__).with_name('tasks82.json'))
             if t.get('guide')==target}
    matches = [r for r in report['inventory'] if target in
               (r['key'],r.get('question_hash'),r.get('guide'),r.get('index_guide')) or r['key'] in known]
    report['matches'] = len(matches)
    report['target_rows'] = [r['key'] for r in matches]
    if len(matches)>1:
        return dict(report,first_rejection='ambiguous_target')
    row = matches[0] if matches else {}
    report['target_exists'] = row.get('exists',False)
    if not report['target_exists']:
        unknown = not known and not HASH.fullmatch(target) and any(
            not r.get('guide') and r['exists'] for r in report['inventory'])
        return dict(report,target_exists=None if unknown else False,
                    first_rejection='identity_unknown' if unknown else row.get('index_check','target_absent'),
                    final_decision='F' if unknown else 'ABSENT')
    report['target_key']=row['key']
    report['target_digest_valid']=row.get('digest_valid')
    for name in ('saved_evidence','locally_valid_evidence','expired_evidence','history_block',
                 'claimed','hold','remaining_budget','first_rejection','self_history_removed','index_check'):
        report[name]=row.get(name)
    report['target_sha256']=row['sha256']
    report['records']=sorted(row.get('records',[]),key=lambda r:(not r['contributes'],not r['blocks_exact'],r['ref']))
    report['contributors']=row.get('contributors')
    report['exception_result']=row.get('exception_result')
    for name in ('guide','question_hash','size','payload_sha256','created','expires','used',
                 'research_events','research_miss','approved','related_intent','related_hashes',
                 'exact_topic','protected','legacy_exact','additional','institutions','words',
                 'saved_institutions','saved_photo_sources','photo_hold'):
        report[name]=row.get(name)
    # Group identical registry timestamps so the full TTL history fits in a notice.
    report['registry']=[(stamp,status,n) for (stamp,status),n in Counter(
        (e['registry_created'],e['status']) for e in row.get('evidence',[])).items()]
    report['final_decision']=row['decision']
    if not HASH.fullmatch(target) and row.get('guide')!=target and row.get('guide') is not None:
        report.update(first_rejection='guide_mismatch',final_decision='UNRESOLVED')
    return report


def notice_coverage(report, events, visible):
    """Optional same-run evidence: original JSONL and complete exported notices.
    Never infer suppression from an absent annotation without a positive event.
    """
    key = report.get('target_key')
    if not key or report.get('final_decision') != 'LOCAL_PASS':
        return 'NOT_CHECKED'
    saved = any(e.get('ready82412')=='start' and e.get('key')==key
                and e.get('sha256')==report['target_sha256'] for e in events)
    queued = any(e.get('ready82412')=='selection' and e.get('key')==key
                 and e.get('reason')=='queued' for e in events)
    if not (saved and queued and any(e.get('ready82412')=='selection' for e in visible)):
        return 'NOT_CHECKED'
    if any(e.get('key')==key and e.get('ready82412')=='selection' for e in visible):
        return 'VISIBLE'
    return 'E_QUEUED_NOTICE_ABSENT'


def compare(reports):
    if any(r['final_decision']=='F' for r in reports):
        return 'F_ACCESS_OR_IDENTITY_UNKNOWN'
    if not reports[0]['target_exists']:
        return 'A_ABSENT_AT_FIRST'
    if any(not r['target_exists'] for r in reports[1:]):
        return 'B_MISSING_LATER'
    if (len({r['target_sha256'] for r in reports})>1 or any(
            not r['target_digest_valid'] or r['index_check']=='hash_changed'
            or r['first_rejection'] in ('identity_mismatch','guide_mismatch') for r in reports)):
        return 'D_CHANGED_OR_INVALID'
    if any(r['final_decision']=='LOCAL_BLOCK' for r in reports):
        return 'C_LOCAL_EXCLUSION'
    if any(r.get('coverage')=='E_QUEUED_NOTICE_ABSENT' for r in reports):
        return 'E_QUEUED_NOTICE_ABSENT'
    # Local success does not prove historical notice truncation.
    return 'UNRESOLVED'


def transitions(reports):
    result = []
    for old,new in zip(reports,reports[1:]):
        if 'inventory' not in old or 'inventory' not in new:
            result.append(None)
            continue
        current = {r['key']:r for r in new['inventory'] if r['exists']}
        changes = {}
        for row in old['inventory']:
            if not row['exists']:
                continue
            key = row['key']
            nxt = current.get(key)
            if nxt is None:
                changes[key]=['missing_unexplained']
                continue
            flags = [k for k in ('claimed','approved','hold') if nxt.get(k) and not row.get(k)]
            if nxt.get('ready_time_valid') is False and nxt.get('expires',0)<=new['checked_at']:
                flags.append('expired')
            if row['sha256']!=nxt['sha256']:
                flags.append('file_changed')
            if flags:
                changes[key]=flags
        result.append(changes)
    return result


def summary(report):
    names = ('target requested_checkpoint actual_restored_checkpoint cache_hit ready_files '
             'target_exists target_digest_valid saved_evidence locally_valid_evidence expired_evidence '
             'history_block self_history_removed claimed hold remaining_budget index_check '
             'first_rejection final_decision unchanged tree_sha checkpoint_files ready_directory '
             'approvals tracked_calls ledger_check ledger_sha index_exists matches guide question_hash '
             'target_sha256 size payload_sha256 created expires used research_events research_miss '
             'approved related_intent related_hashes exact_topic protected legacy_exact additional '
             'institutions words saved_institutions saved_photo_sources photo_hold registry checked_at').split()
    records = report.get('records', [])
    fields = ('ref','source','run','stage','reason','status','draft','created','condition','contributes','blocks_exact','legacy_exact')
    compact = [{k:r[k] for k in fields} for r in records[:6]]
    info = dict(target=report['target'], contributors=report.get('contributors'),
                exception_result=report.get('exception_result'), sources=compact,
                omitted_records=len(records)-len(compact))
    info.update({k:report.get(k) for k in names})
    return 'READY_FORENSICS '+json.dumps(info,separators=(',',':'))


def main():
    def offline(event,args):
        if event in ('socket.connect','socket.getaddrinfo'):
            raise RuntimeError('offline diagnostic')
    sys.addaudithook(offline)
    base = Path(os.environ['RUNNER_TEMP'])
    out = base/'ready-report'
    out.mkdir(exist_ok=False)
    reports=[]
    target=os.environ['TARGET']
    now=time.time()
    for i in range(3):
        key=os.environ[f'KEY{i}']
        if not key:
            continue
        try:
            report=examine(base/f'generation{i}',key,os.getenv(f'MATCH{i}',''),
                           os.getenv(f'HIT{i}',''),target,now)
        except (RuntimeError,*BAD):
            print('::error::READY_FORENSICS diagnostic or integrity error')
            raise SystemExit(1)
        # Optional offline export, outside the cache and grouped by exact run key.
        trace = base/'exports'/key
        if (trace/'ready82412.jsonl').is_file() and (trace/'notices.json').is_file():
            events = [json.loads(line) for line in (trace/'ready82412.jsonl').read_text().splitlines()]
            report['coverage']=notice_coverage(report,events,load(trace/'notices.json'))
        reports.append(report)
        print('::notice::'+summary(report))
    result=dict(comparison=compare(reports),transitions=transitions(reports),generations=reports)
    print('::notice::READY_FORENSICS '+result['comparison'])
    (out/'forensics.json').write_text(json.dumps(result,indent=2))
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as stream:
        print('### READY_FORENSICS',result['comparison'],file=stream)
        for report in reports:
            print('~~~json',summary(report).split(' ',1)[1],'~~~',sep='\n',file=stream)
            for row in report.get('inventory',[]):
                if row['key'] in report.get('target_rows',[]):
                    print('~~~json',json.dumps({k:v for k,v in row.items() if k!='index_guide'}),
                          '~~~',sep='\n',file=stream)


if __name__=='__main__':
    main()
