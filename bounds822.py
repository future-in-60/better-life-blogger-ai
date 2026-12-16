"""Local scope vetoes only. Never grant semantic approval."""
import re
from editorial83 import quantities
from scope817 import SPLIT

LIMIT=re.compile(r'\b(?i:in|within|across|throughout) (?:the )?(?:[A-Z][a-z]+(?: [A-Z][a-z]+)*|[A-Z]{2,})\b|'
                 r'\b(?i:early|late|mid)[- ]season\b|\b(?i:cool|warm|dry|wet|cold|hot|tropical|temperate) (?:regions?|areas?|climates?)\b|'
                 r'\b(?:[A-Za-z-]+ )?(?:varieties|cultivars)\b')
WEAK=re.compile(r'\b(?:may|might|could|can|sometimes|possibly|optional|consider|recommended|should)\b',re.I)
CERTAIN=re.compile(r'\b(?:always|must|will|guarantees?|required|mandatory|certainly|need to)\b',re.I)
CALENDAR=re.compile(r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\b')
UNIT=re.compile(r'(?<![\w.])(-?\d+(?:\.\d+)?)\s*(°\s*[CF]|inches|inch|cm|mm|centimetres?|millimetres?|degrees?)\b',re.I)


def units(s):
    return {(n,re.sub(r'\s','',u.lower()).replace('inches','inch')) for n,u in UNIT.findall(s)}


def limits(s):
    return [m.group().lower() for m in LIMIT.finditer(s)]


def issues(text,excerpt):
    sources=SPLIT.split(excerpt)
    for sentence in SPLIT.split(text):
        numbers=quantities(sentence)
        measures=units(sentence)
        dates=set(CALENDAR.findall(sentence))
        candidates=[s for s in sources if numbers<=quantities(s) and measures<=units(s)
                    and dates<=set(CALENDAR.findall(s))]
        if not candidates:
            yield sentence,'unbound_measure_or_calendar'
            continue
        if CERTAIN.search(sentence) and all(WEAK.search(s) and not CERTAIN.search(s) for s in candidates):
            yield sentence,'stronger_claim'
        if numbers or measures or dates or CERTAIN.search(sentence) or re.search(
                r'\b(?:all varieties|everywhere|worldwide|all climates|all cultivars)\b',sentence,re.I):
            if all(any(x not in sentence.lower() for x in limits(s)) for s in candidates):
                yield sentence,'missing_local_or_variety_limit'


def diagnostic(slot,row,text):
    from scope813 import conflict
    excerpt=row['excerpt']
    findings=list(issues(text,excerpt))
    if not findings:
        findings=[(s,'quantity_or_scope') for s in SPLIT.split(text) if conflict(s,excerpt)]
    return dict(slot=slot,source_id=row.get('source_id'),excerpt=excerpt,
                scope=row.get('scope'),limits=limits(excerpt),generated=text,
                quantities=sorted(quantities(text)),original=sorted(quantities(excerpt)),
                findings=findings)
