"""Supply forecasts are scheduling inputs only. No approval decisions here."""
from pathlib import Path
import hashlib
import json
import os

import budget82
from source_first import institution

ROOT = Path('checkpoint/hybrid816')


def record(question, state, **details):
    if os.getenv('GITHUB_ACTIONS') != 'true':
        return
    path = ROOT / budget82.identity(question) / 'history.json'
    history = json.loads(path.read_text()) if path.exists() else []
    event = dict(run=os.getenv('GITHUB_RUN_ID'), state=state, **details)
    if not history or history[-1] != event:
        budget82.atomic(path, history + [event])


def fingerprint(text):
    return hashlib.sha256(' '.join(text.casefold().split()).encode()).hexdigest()


def fresh_supply(q, useful, verified, pending, interrupted):
    """An unmodified page or mirrored text cannot unlock a spent search."""
    path = ROOT / budget82.identity(q) / 'spent.json'
    current = {fingerprint(row['excerpt']) for row in useful}
    if not path.exists() or pending or interrupted:
        return True
    spent = set(json.loads(path.read_text()))
    return len(current-spent) >= max(2,15-verified)


def park(q, forecast):
    path = ROOT / budget82.identity(q) / 'spent.json'
    old = set(json.loads(path.read_text())) if path.exists() else set()
    budget82.atomic(path, sorted(old | set(forecast.get('supply_hashes',[]))))
    record(q,'EXHAUSTED')


def priority(c):
    """Give a completed pool precedence over retrieval depth and photo count."""
    ready = c.get('sufficient',False)
    cost = c.get('estimated_requests',2)
    near = c['verified']>=13 and c['institutions']>=3
    prior = c.get('prior') or {}
    weak = prior.get('audited',0)>=12 and (prior.get('conversion') or 0)<.25
    return (ready, c.get('one_audit_possible',False),
            cost<=c.get('slots',12), near,
            not (weak or c.get('stalled') or c.get('low_yield')),
            min(3,c.get('direct_orgs',0)),min(3,c.get('practical_orgs',0)),
            min(15,c['verified'])+2*min(3,c['institutions']), -cost)


def inventory(item, c):
    q=item['question']
    state='AUDIT_PENDING' if c.get('pending') else 'RESEARCHABLE'
    if c.get('interrupted'):
        state='TEMPORARY'
    if c.get('sufficient'):
        state='EVIDENCE_READY'
    elif not c['possible'] and not c.get('pending') and not c.get('interrupted'):
        state='WAITING' if c.get('slots',0)<2 else 'EXHAUSTED'
    # The crawler may follow a provider link carrying a query string. Only
    # persist the institution and path in this extra scheduling record.
    from urllib.parse import urlsplit
    urls=sorted({(urlsplit(u).hostname or '')+urlsplit(u).path for u in item['live85']})
    record(q,state,urls=urls,accessible_orgs=len({institution(u) for u in item['live85']}),
           estimate=c.get('estimated_requests'),estimate_basis=c.get('estimate_basis'),
           expected_per_response=(c.get('prior') or {}).get('per_response'),
           prior=c.get('prior'),verified=c['verified'],
           verified_orgs=c['institutions'],direct_candidates=c.get('direct_candidates'),
           pending=c['pending'],files=item.get('usable',0),duplicate=False)
