"""Diagnostic checkpoint inventory only. Never supplies or authorizes evidence."""
import hashlib
import json
import os
from pathlib import Path
import re

from budget82 import atomic, identity


def notice(stage, **facts):
    row = dict(ready82412=stage, **facts)
    if os.getenv('GITHUB_ACTIONS') == 'true':
        print('::notice::' + json.dumps(row, separators=(',', ':')))
        path = Path('output/ready82412.jsonl')
        path.parent.mkdir(exist_ok=True)
        with path.open('a') as stream:
            print(json.dumps(row), file=stream)


def decision(question, reason, **facts):
    if os.getenv('READY_ONLY') == 'true':
        notice('selection', key=identity(question), reason=reason, **facts)


def snapshot(phase):
    from evidence818 import ROOT, digest
    index = ROOT/'inventory82412.json'
    previous = {}
    if phase == 'start' and index.exists():
        try:
            previous = json.loads(index.read_text())
            if not isinstance(previous, dict):
                raise ValueError
        except (OSError, ValueError):
            notice('invalid_index')
            previous = {}
    rows = {}
    for file in sorted((ROOT/'ready').glob('*.json')):
        key = file.stem
        if not re.fullmatch('[a-f0-9]{64}', key):
            notice('invalid_filename')
            continue
        try:
            raw = file.read_bytes()
            record = json.loads(raw)
            payload = record['payload']
            task = payload['task']
            guide = task.get('guide')
            status = 'stored'
            if identity(task['question']) != key:
                status = 'identity_mismatch'
            elif digest(payload) != record['sha256']:
                status = 'digest_mismatch'
            elif (ROOT/'claimed'/file.name).exists():
                status = 'claimed'
            elif (ROOT/'hold'/file.name).exists():
                status = 'hold'
            row = dict(guide=guide if re.fullmatch(r'[\w-]{1,48}',str(guide)) else None,
                       sha256=hashlib.sha256(raw).hexdigest(), count=len(payload['verified']),
                       status=status)
        except (OSError, ValueError, KeyError, AttributeError, TypeError):
            row = dict(status='unreadable')
        rows[key] = row
        comparison = ('saved' if phase == 'end' else 'unindexed' if key not in previous
                      else 'match' if previous[key] == row else 'changed')
        if comparison != 'match' or row['status'] != 'claimed':
            notice(phase, key=key, comparison=comparison, **row)
    for key in previous.keys() - rows.keys():
        if re.fullmatch('[a-f0-9]{64}', key):
            notice(phase, key=key, comparison='missing_file')
    if phase == 'end':
        atomic(index, rows)
    notice('inventory', phase=phase, files=len(rows), indexed=len(previous) if phase=='start' else len(rows))


def restoration(item, memo, rows, old, cached):
    """Reuse the research audit without letting diagnostics change selection."""
    import integrity8243
    q = item['question']
    token = integrity8243.audit.set({})
    try:
        integrity8243.inspect(dict(item), item['live85'], memo, rows, old, cached)
        result = integrity8243.audit.get()[q]
        decision(q, 'restored', verified=len(rows), hosts=result['verified_orgs'],
                 stored=result['stored'], losses=result['causes'])
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        decision(q, 'restore_diagnostics_unavailable', verified=len(rows))
    finally:
        integrity8243.audit.reset(token)
