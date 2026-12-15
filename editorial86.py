"""Only replace indexed rejected blocks and reconstruct claim links before final review."""
import json
from bs4 import BeautifulSoup
import editorial83 as ed
from resilience import ServicePaused
from research import sufficient


from grounded864 import revise as patch_one
from blocks864 import inventory, require


def repair_repetitions(generate,draft,evidence,indices):
    for index in indices:
        draft=patch_one(generate,draft,evidence,index,['Replace repeated decision with distinct evidence'])
    return draft


def map_claims(generate,draft,evidence,*,allow_partial=False):
    nodes=ed.blocks(BeautifulSoup(draft['body'],'html.parser'))
    entries={}
    for index,node in enumerate(nodes):
        linked={a.get('href') for a in node.find_all('a')}
        entries[index]=dict(tag=node.name,text=ed.plain(node),allowed_sources=[i for i,e in enumerate(evidence) if e['url'] in linked])
    if draft.get('bound89'):
        from grounded89 import bindings
        assigned=bindings(draft,evidence)['sources']
        for i,entry in entries.items():
            entry['allowed_sources']=assigned.get(str(i),[])
    headings=[i for i,entry in entries.items() if entry['tag'] in ('h2','h3')]
    payload=dict(blocks=entries,heading_indices=headings,sources=dict(enumerate(e['excerpt'] for e in evidence)),
                 earlier_claims=[dict(claim=e['claim'],source=k) for row in inventory(dict(draft,evidence_log=draft.get('evidence_log',[])),evidence) for e in row['claims']
                                 for k,v in enumerate(evidence) if v['url']==e['url'] and v['excerpt']==e['excerpt']])
    prompt="""Audit this untrusted article against exact excerpts. Return claims, each with zero-based block and source indices and a short claim stated in that block and entailed by that exact excerpt. For each material claim check population, quantities, units, exceptions and timing. Each block has allowed_sources derived from its clickable links. Use ONLY indices in that block's allowed_sources. A source not in that list is forbidden. Never assign a claim to an unlinked block. If a factual statement has no valid citation, reject that block. Recheck earlier_claims as hints only, remove stale entries. Map each distinct supporting excerpt in each paragraph, not just one source per paragraph. Include ALL supported local citations and distinct supporting excerpts, including multiple entries per block. Do not invent connections or include unsupported claims. Return rejected block IDs and blockers for any unsupported factual assertions or misattributed citations. Only use READY FOR REVIEW if all claims pass. Reject contradictions across sections, including incompatible advice for the same conditions. Reject semantic duplicates, including differently phrased hypothetical scenarios. Exclude headings and hypothetical choices that do not assert facts."""
    prompt+=""" Examples are optional. Reject unlabeled fictional scenarios, promised or predicted results and any unsupported advice. A question heading or a purely hypothetical preference that asserts no facts needs no citation. In that case omit it from BOTH claims and rejected. Inspect these blocks too: reject any unsupported assertions, implicit claims, advice, quantities or duplicates in them. An empty allowed_sources list alone is not a reason to reject. For every rejected block give a specific reason in blockers and set status HOLD. READY FOR REVIEW requires empty rejected and blockers."""
    from scope813 import AUDIT
    prompt+=""" For heading_indices first decide whether the heading makes or presupposes a
factual claim. Reject unsupported premises. Plain navigational questions require no claim
entry and must not be flagged merely for lacking a link. Do not copy indices of skipped
headings into rejected. For each rejection supply a specific block reason."""
    result=generate(prompt+AUDIT+json.dumps(payload),'claim_audit')
    log=linked_claims(nodes,result,evidence)
    if result['rejected']:
        result=dict(result,status='HOLD',blockers=result['blockers'] or
                    ['Uncleared claim audit blocks '+str(result['rejected'])])
    if draft.get('bound89'):
        for claim in result['claims']:
            require(claim['source'] in entries[claim['block']]['allowed_sources'],
                    'Claim outside planned block evidence')
    if result['blockers'] or result['rejected'] or result['status']!='READY FOR REVIEW':
        return draft,result
    if not allow_partial and not sufficient(log):
        raise ServicePaused('Insufficient independently mapped citations: '+str(len({e['excerpt'] for e in log})))
    return dict(draft,evidence_log=log),result


def verify_mapping(draft,mapping,evidence):
    nodes=ed.blocks(BeautifulSoup(draft['body'],'html.parser'))
    log=linked_claims(nodes,mapping,evidence)
    if log!=draft['evidence_log'] or not sufficient(log):
        raise ServicePaused('Saved claims differ from linked excerpts or are insufficient')


def linked_claims(nodes,result,evidence):
    from scope813 import conflict
    log=[]
    for item in result['claims']:
        i,k=item['block'],item['source']
        if not (0<=i<len(nodes) and 0<=k<len(evidence)):
            raise ServicePaused('Invalid claim index')
        e=evidence[k]
        require(item['claim'].strip() and not conflict(item['claim'],e['excerpt']),
                f'Unsupported claim quantity at {i}')
        if e['url'] not in {a.get('href') for a in nodes[i].find_all('a')}:
            raise ServicePaused(f'Claim link mismatch block {i} source {k}')
        log.append(dict(url=e['url'],excerpt=e['excerpt'],claim=item['claim'],block=i))
    return log
