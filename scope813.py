"""Source-bound drafting aids. Only claim audit and review can clear meaning."""
import re
import json
from checkpoint885 import fingerprint
from editorial83 import unsupported_count

RULES = """
The only allowed claim is what the complete paired excerpt entails. Scope markers
are navigation hints, never evidence. Identify who does what, to which object,
under which conditions and exceptions. Preserve negation, optionality, purpose
and limits. Omit nonessential numbers. Never turn a practice interval into a
recommended answer length, a drafting exercise into a final resume rule, a
possibility into a guarantee, or an observation into advice. Do not infer
effects or add actions. Use plain international English. Preserve regional limits on
laws, programmes and growing seasons. Prefer supported soil or climate conditions
over local calendar dates. Never invent conversions. Keep everyday habit tips
distinct from treatment. If a clause cannot be supported, leave it out.
"""
AUDIT = """
Independently reconstruct the scope from each original excerpt. Reject a changed
actor, action, object, audience, strength, range, timing, exception or outcome
even when every number, unit and link matches. Reject added instructions or
conditions. Name the block and describe the precise scope difference.
"""
DIMENSIONS=('natural_english','direct_answer','practicality','flow','repetition',
            'source_meaning','source_reliability','distinctiveness','search_intent')
READER = """
Separately provide reader_notes, a short concrete observation per dimension.
Assess English phrasing, direct answer, practical usefulness, transitions,
repetition, source fidelity and reliability, differentiation against supplied
prior articles only and search intent. State unknown when evidence is missing.
In source_meaning explicitly report international applicability. Reject local laws,
climate-specific dates, seasons or standards presented as universal, unsupported
unit conversions, and habit guidance presented as medical treatment. In
source_reliability note any dependence on a single institution and distinguish
a single source from independent consensus. Use concise notes.
These notes cannot excuse any blocker or establish originality or ranking.
"""
MARKERS={
    'audience':r'children|adults?|students?|applicants?|candidates?|employers?|parents?|patients?|beginners?|people|workers?|employees?|interviewers?',
    'conditions':r'if|when|before|after|only|during|until|provided|depending|while|under',
    'exceptions':r'unless|except|excluding|otherwise|but|however|not|never',
    'strength':r'may|might|could|can|should|must|avoid|consider|recommend\w*|optional|required|do not|never',
}
NUM=r'(?:\d+(?:[.,]\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)'
MEASURE=re.compile(r'\b('+NUM+r')(?:\s*(?:to|or|through|[-–])\s*('+NUM+r'))?\s*'
                   r'(minutes?|seconds?|hours?|days?|weeks?|years?|sentences?|paragraphs?|pages?|words?|times?|servings?|mg|kg|miles?|km|percent|%)(?!\w)',re.I)


PLAN = """
For each retained point_N use five short exact quotes copied from excerpt N
in this order, separated by vertical bars:
core action or claim | audience | condition | exception | recommendation strength.
Leave absent fields empty. Never complete an unstated field from background knowledge.
Include the action's object. Keep the exclusion format for omitted sources.
"""
ROLES=('core','audience','condition','exception','strength')


def anchored(point,text):
    """A model may locate a span but cannot supply new wording as evidence."""
    if not isinstance(point,str):
        return {}
    parts=[s.strip() for s in point.split('|')]
    if len(parts)!=len(ROLES):
        return {}
    return {role:value for role,value in zip(ROLES,parts) if value and re.search(r"(?<!\w)"+re.escape(value)+r"(?!\w)",text)}


def scope(i,text):
    # Indices refer to exact spans, so no shortened paraphrase can drop a qualifier.
    features={k:[list(m.span()) for m in re.finditer(r'\b(?:'+p+r')\b',text,re.I)]
              for k,p in MARKERS.items()}
    measures=[dict(value=m[1],end=m[2],unit=m[3],span=list(m.span())) for m in MEASURE.finditer(text)]
    return dict(id=i,allowed_claim=text,quantities=measures,markers=features,
                forbidden=['new action or outcome','changed audience or object','stronger advice','lost exception'])


def attach(root,fields,indexed,restored):
    from budget82 import atomic
    from blocks864 import require
    path=root/'scope813.json'
    if not path.exists() and (restored or (root/"outline.json").exists()):
        outline=root/'outline.json'
        if outline.exists():
            saved=json.loads(outline.read_text())['slots']
            require(not any(isinstance(v,dict) and 'scope' in v for v in saved.values()),
                    'Missing evidence scope')
        return  # Legacy section prompt digests stay intact.
    rows=[scope(i,e['excerpt']) for i,e in enumerate(indexed)]
    for name,slot in fields.items():
        if name=='example':
            continue
        i=slot['source_id']
        require(type(i) is int and 0<=i<len(rows) and rows[i]['allowed_claim']==slot['excerpt'],
                'Scope binding mismatch')
        roles=slot.get('scope',{}).get('quoted_roles')
        if roles is None:
            roles=anchored(slot.pop('planned_detail',None),slot['excerpt'])
        require(isinstance(roles,dict) and all(k in ROLES and isinstance(v,str) and v in slot['excerpt']
                                             for k,v in roles.items()),'Unanchored evidence role')
        rows[i]['quoted_roles']=roles
        # A fragment never licenses a claim independent of the full excerpt.
        slot['planned_detail']=roles.get('core') or 'Use the complete excerpt'
    record=dict(sources=fingerprint(indexed),rows=rows)
    if path.exists():
        require(json.loads(path.read_text())==record,'Changed evidence scope')
    else:
        atomic(path,record)
    for key,row in fields.items():
        if key=='example':
            continue
        i=row['source_id']
        row['scope']=dict(id=i,quoted_roles=rows[i]['quoted_roles'],quantities=rows[i]['quantities'],
                          markers={k:[row['excerpt'][a:b] for a,b in spans]
                                   for k,spans in rows[i]['markers'].items() if spans})


def conflict(text,excerpt):
    from scope817 import conflict as outside
    from bounds822 import issues
    if unsupported_count(text,excerpt) or outside(text,excerpt) or any(issues(text,excerpt)):
        return True
    # Narrow contradiction guards only. Semantic clearance still requires both audits.
    if MEASURE.search(text):
        if re.search(r'\b(?:children|kids)\b',text,re.I) and re.search(r'\badults? only\b',excerpt,re.I):
            return True
        if re.search(r'\b(?:answer|response)s? (?:should |must )?(?:last|take|be)\b',text,re.I) and re.search(r'\b(?:practice|rehearse) for\b',excerpt,re.I) and not re.search(r'\b(?:answer|response)s? (?:should |must )?(?:last|take|be)\b',excerpt,re.I):
            return True
        if re.search(r'\b(?:final|submitted) r[eé]sum[eé]\b',text,re.I) and re.search(r'\b(?:drafting exercise|practice draft)\b',excerpt,re.I) and not re.search(r'\b(?:final|submitted) r[eé]sum[eé]\b',excerpt,re.I):
            return True
    return False
