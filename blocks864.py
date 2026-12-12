"""Structural edits on a single parsed document. Never transfer claims by position alone."""
import re
from difflib import SequenceMatcher
from bs4 import BeautifulSoup
from editorial83 import blocks, plain
from resilience import ServicePaused


def require(ok, reason):
    if not ok:
        raise ServicePaused(reason)


def parse(body):
    return BeautifulSoup(body, 'html.parser')


def inventory(draft, evidence):
    rows = []
    for i, node in enumerate(blocks(parse(draft['body']))):
        links = [a['href'] for a in node.select('a[href]')]
        local = {k: e['excerpt'] for k, e in enumerate(evidence) if e['url'] in links}
        claims = [c for c in draft['evidence_log'] if c.get('block') == i
                  and any(c['url'] == evidence[k]['url'] and c['excerpt'] == quote
                          for k, quote in local.items())]
        rows.append(dict(index=i, tag=node.name, text=node.get_text(' ', strip=True),
                         links=links, candidates=local, claims=claims))
    # Entries without a reliable index stay in the source snapshot for fresh auditing.
    return rows


def commit(draft, evidence, soup, index, additions, *, delete=False):
    before = blocks(parse(draft['body']))
    after = blocks(parse(str(soup)))
    size = len(before)
    append = index == size
    require(0 <= index <= size and not (delete and append), 'Invalid edit index')
    require(len(after) == size + int(append) - int(delete), 'Unexpected block count')
    remap = {}
    for i, node in enumerate(before):
        if i == index:
            continue
        j = i - int(delete and i > index)
        require(str(node) == str(after[j]), f'Non-target block changed at {i}')
        remap[i] = j
    if not delete:
        target = after[index]
        if not append:
            require(target.name == before[index].name, 'Target tag changed')
            require(plain(target) != plain(before[index]), f'Unchanged replacement at {index}')
        for j, other in enumerate(after):
            if j != index and SequenceMatcher(None, plain(target), plain(other)).ratio() >= .88:
                raise ServicePaused(f'Repetitive replacement at {index} matches {j}')
    log = [dict(c, block=remap[row['index']]) for row in inventory(draft, evidence)
           if row['index'] in remap for c in row['claims']]
    log.extend(dict(c, block=index) for c in additions)
    result = dict(draft, body=str(soup), evidence_log=log)
    require(sum(len(r['claims']) for r in inventory(result, evidence)) == len(log),
            'Claim detached after structural edit')
    return result


def remove_duplicate(draft, evidence, index, keep):
    soup = parse(draft['body'])
    nodes = blocks(soup)
    rows = inventory(draft, evidence)
    require(0 <= index < len(nodes) and 0 <= keep < len(nodes) and index != keep,
            'Invalid duplicate indices')
    require(nodes[index].name == nodes[keep].name == 'p' and
            str(nodes[index]) == str(nodes[keep]), 'Not an exact duplicate')
    def facts(i):
        return {(c['url'], c['excerpt'], c['claim']) for c in rows[i]['claims']}
    require(facts(index) and facts(index) <= facts(keep), 'Duplicate has unique evidence')
    nodes[index].decompose()
    return commit(draft, evidence, soup, index, [], delete=True)


def qualifiers(text):
    # Preserve full conditional clauses, not just the presence of "if".
    lower = ' '.join(text.lower().split())
    return re.findall(r'\b(?:unless|except|only if|if|until|provided that|when|without|before|after|only)\b[^,.;!?]*'
                      r'|\b(?:avoid|never|not|must|may|should|cannot|always|do not)\b', lower)


def merge_pending(draft, evidence, pending):
    """Only delete an exact repeated paragraph if a surviving copy covers every claim."""
    nodes = blocks(parse(draft['body']))
    index = pending[0]
    require(all(type(i) is int and 0 <= i < len(nodes) for i in pending)
            and len(set(pending)) == len(pending), 'Invalid pending indices')
    if index == 0 or nodes[index].name != 'p':
        return None
    for j in range(index):
        if j not in pending and str(nodes[j]) == str(nodes[index]):
            rows = inventory(draft, evidence)
            def claims(i):
                return {(c['url'], c['excerpt'], c['claim']) for c in rows[i]['claims']}
            if claims(index) and claims(index) <= claims(j):
                updated = remove_duplicate(draft, evidence, index, j)
                return updated, [i - int(i > index) for i in pending[1:]]
    return None
