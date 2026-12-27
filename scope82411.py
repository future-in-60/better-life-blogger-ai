"""Local scope vetoes and source-bound cues. Never grant semantic approval."""
import re

from bounds822 import CERTAIN, WEAK, limits, CALENDAR, units
from scope813 import MARKERS, MEASURE
from scope817 import SPLIT, CUE, compatible, measures

GUIDE = {
    'unsupported_effect': 'Remove the unsupported outcome or causal link.',
    'stronger_claim': 'Keep optional advice optional and preserve uncertainty.',
    'audience_mismatch': 'Restore the specific audience. Do not generalize.',
    'condition_mismatch': 'Keep the prerequisite, timing and negation with the action.',
    'comparison_mismatch': 'Keep the exact comparator and frequency or omit the optional quantity.',
    'quantity_context_mismatch': 'Keep the measure attached to the original action and object.',
    'missing_exception': 'Keep the exception with the rule or omit that rule.',
    'geographic_scope_mismatch': 'Keep the original jurisdiction with the guidance.',
}
INSTRUCTION = (
    'For each slot use only its excerpt. Check quoted_roles and limits82411 against it. '
    'Bind each action to its actor, object, conditions, exceptions and location. '
    'Preserve exact units, comparators, negation and certainty. Leave out unsupported '
    'claims instead of replacing them or filling space. Cues are not additional evidence. '
)
EXCEPTION = re.compile(r'\b(?:unless|except|excluding)\b')
STUDENTS = re.compile(r'\bstudents?\b')
REGION = re.compile(r'^(?:in|across|within|throughout) ')


def regions(source):
    months = {month.lower() for month in CALENDAR.findall(source)}
    return [limit for limit in limits(source) if REGION.match(limit)
            and limit.split()[-1] not in months]


def cues(row):
    source = row['excerpt']
    result = {'region': regions(source), 'units': sorted(units(source)),
              'comparisons': re.findall(r'\b(?:at least|at most|up to|more than|less than|no more than)\b', source, re.I)}
    if not row.get('scope'):
        for name, pattern in MARKERS.items():
            result[name] = re.findall(r'\b(?:'+pattern+r')\b', source, re.I)
        result['measures'] = [m.group() for m in MEASURE.finditer(source)]
    return result


def classify(text, excerpt, legacy, effect, compare):
    # Keep precise format and numeric failures. Refine generic vetoes only
    # against a single source sentence or an unambiguous matching measure.
    if legacy not in (None, 'scope_mismatch', 'unsupported_population'):
        return legacy
    sources = SPLIT.split(excerpt.strip())
    claim = text.casefold()
    for sentence in SPLIT.split(claim):
        counts = set(measures(sentence))
        bound = [s for s in sources if counts <= set(measures(s.lower()))]
        if len(bound) != 1:
            continue
        source = bound[0].casefold()
        # For prose without measures, qualifiers may span adjacent sentences.
        context = sentence if counts else claim
        if CERTAIN.search(sentence) and WEAK.search(source) and not CERTAIN.search(source):
            return 'stronger_claim'
        if any(region.split(' ',1)[1].removeprefix('the ') not in context
               for region in regions(bound[0])):
            return 'geographic_scope_mismatch'
        if (re.match(r'^(?:only |for )?students?\b',source)
                or re.search(r'\bstudents? (?:can|may|must|should|are)\b',source)
                ) and not STUDENTS.search(context):
            return 'audience_mismatch'
        if EXCEPTION.search(source) and not EXCEPTION.search(context):
            return 'missing_exception'
        if counts and set(compare.findall(source)) != set(compare.findall(sentence)):
            return 'comparison_mismatch'
        if (re.match(r'^(?:if|when|before|after|during|while|until)\b[^,]+,',source)
                or (legacy and CUE.search(source))) and not compatible(source,context):
            return 'condition_mismatch'
    if legacy == 'unsupported_population':
        return 'audience_mismatch'
    if legacy:
        if any(not re.search(r'\b'+re.escape(m.group())+r'\b',excerpt.casefold()) for m in effect.finditer(claim)):
            return 'unsupported_effect'
        if any(measures(claim)) or MEASURE.search(text):
            return 'quantity_context_mismatch'
    return legacy
