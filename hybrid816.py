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


def supply_keys(text):
    from intelligence8242 import key
    return fingerprint(text),'claim:'+key(text)


def spent_text(text,spent):
    return any(h in spent for h in supply_keys(text))


def fresh_supply(q, useful, verified, pending, interrupted):
    """An unmodified page or mirrored text cannot unlock a spent search."""
    path = ROOT / budget82.identity(q) / 'spent.json'
    if not path.exists() or pending or interrupted:
        return True
    spent = set(json.loads(path.read_text()))
    fresh={supply_keys(r['excerpt'])[1] for r in useful if not spent_text(r['excerpt'],spent)}
    minimum=max(2,15-verified)
    from integrity8243 import note
    note(q,'fresh_supply',unspent=len(fresh),required_fresh=minimum)
    return len(fresh) >= minimum


def park(q, forecast):
    path = ROOT / budget82.identity(q) / 'spent.json'
    old = set(json.loads(path.read_text())) if path.exists() else set()
    # Legacy callers supply only the historical hash list. An explicit
    # empty screen (e.g. audit-only) must never fall back to a forecast.
    screened=forecast.get('submitted_hashes',forecast.get('supply_hashes',[]))
    budget82.atomic(path, sorted(old | set(screened)))
    record(q,'EXHAUSTED')


def closing_trial(c):
    """Reserve only an admissible, affordable trial with fresh independent supply."""
    missing = 3 - c.get('institutions', 0)
    return (0 < missing <= c.get('conversion_leads', 0)
            and c.get('verified', 0) >= 15 and c.get('verified_words', 0) >= 180
            and c.get('fresh_orgs', 0) >= missing and c.get('fresh_direct', 0) >= missing
            and c.get('estimated_requests', 2) <= c.get('slots', 0)
            and admission(c) == 'trial')


def priority(c):
    """Give a completed pool precedence over retrieval depth and photo count."""
    ready = c.get('sufficient',False)
    cost = c.get('estimated_requests',2)
    missing=max(0,3-c['institutions'])
    new_orgs=sum(n>=2 for org,n in c.get('signal_by_org',{}).items()
                 if org not in c.get('verified_by_org',{}))
    bridge=(c['verified']>=15 and missing and new_orgs>=missing
            and c.get('possible') and admission(c)=='research')
    if os.getenv('RESEARCH_STOCK')=='true' and c.get('conversion_leads'):
        bridge=bool(missing and c.get('possible') and admission(c)=='research'
                    and c['conversion_leads']>=missing)
    near = bool(c['verified']>=13 and not missing or bridge)
    prior = c.get('prior') or {}
    weak = prior.get('audited',0)>=12 and (prior.get('conversion') or 0)<.25
    return (ready, c.get('one_audit_possible',False),
            cost<=c.get('slots',12), near,
            not (weak or c.get('stalled') or c.get('low_yield')),
            bool(bridge and c.get('conversion_leads')), -cost if c.get('conversion_leads') else 0,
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


def independent_pairs(pairs, old, rows):
    """Only previously unseen providers with distinct, unscreened text."""
    from precision822 import novel
    # keys binds fetched pages, not submitted passages. A fetched-only
    # provider can still supply the first independent trial.
    known = {institution(u) for u,_ in old.get('seen', [])}
    known.update(institution(r['url']) for r in old.get('verified', []))
    known.update(institution(row['url']) for row in rows)
    seen = [{'excerpt': text} for _, text in old.get('seen', [])]
    previous = list(rows) + seen + list(old.get('verified', []))
    return novel(((u, t) for u, t in pairs if institution(u) not in known), previous)


def new_supply(pairs, old, rows):
    leads = list(independent_pairs(pairs, old, rows))
    return len(leads), len({institution(u) for u, _ in leads})


def admission(c, remaining=None):
    """Research scheduling only. Never promote an unverified candidate."""
    if c.get('sufficient'):
        return 'ready'
    slots = c.get('slots', 0) if remaining is None else remaining
    if slots < (1 if c.get('pending') else 2):
        return 'budget'
    if not c.get('possible'):
        return 'insufficient_supply'
    if c.get('pending'):
        return 'audit'
    if c.get('interrupted'):
        return 'resume'
    prior = c.get('prior') or {}
    # A completed, barren research cycle has no usable rate estimate.
    barren = prior.get('completed', 0) >= 2 and prior.get('per_response') == 0
    spent = barren or c.get('stalled') or c.get('low_yield') or c.get('empty_batch')
    if spent or c.get('estimated_requests', 2) > slots:
        if (c.get('fresh_direct', 0) >= max(1, 15-c['verified'])
                and c.get('fresh_orgs', 0) >= max(1, 3-c['institutions'])):
            return 'trial' if c.get('trial_complete',True) else 'trial_window_insufficient'
        return 'spent' if spent else 'over_budget'
    return 'research'


ADMITTED = {'ready', 'research', 'audit', 'trial', 'resume'}
