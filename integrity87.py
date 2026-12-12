"""Reject regressive proposals before replacing either the draft or its active pointer."""
from blocks864 import inventory, require
from quality import audit
from research import dedupe


def metrics(draft,evidence):
    rows=inventory(draft,evidence)
    linked=[c for row in rows for c in row['claims']]
    return (audit(draft['body'],[])['words'],len(dedupe(draft['evidence_log'])),len(dedupe(linked)))


def protect(before,after,evidence):
    old=metrics(before,evidence)
    new=metrics(after,evidence)
    reasons=[]
    if new[0]<min(old[0],800) or new[0]>1200:
        reasons.append('word target regression')
    if new[1]<old[1] or new[2]<old[2]:
        reasons.append('lost evidence or local citations')
    if reasons:
        require(False,f"{', '.join(reasons)} (words, evidence, linked): {old} -> {new}")
    return after
