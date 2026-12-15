"""Local vetoes only. Full claim mapping and independent editing remain mandatory."""
import re
from blocks864 import require

SPLIT=re.compile(r'(?<=[.!?])\s+')
NUMBERS='zero one two three four five six seven eight nine ten eleven twelve'.split()
NUMBER=r'(?:'+'|'.join(NUMBERS)+r'|\d+(?:\.\d+)?)'
MEASURE=re.compile(r'(?<![\w.])(?:('+NUMBER+r')\s*(?:to|through|[-–])\s*)?('+NUMBER+
                   r')[ -]*(?:slow |deep |full |gentle )*(breaths?|seconds?|minutes?|hours?|'
                   r'days?|weeks?|months?|years?|times?|percent|%)(?!\w)')
CUE=re.compile(r'\b(if|unless|except|only|before|after|while|when|during|until|at least|up to|at most)\b')
PERSON=re.compile(r'\b(child(?:ren)?|adults?|teens?|infants?|patients?)\b')
STRONG=re.compile(r'\b(must|always|never|everyone|all people|guarantees?|will|should|need to)\b')
WEAK=re.compile(r'\b(may|might|could|can|sometimes|some people|not everyone)\b')

def measures(sentence):
    def normalize(n):
        return str(NUMBERS.index(n)) if n in NUMBERS else n
    for low,high,unit in MEASURE.findall(sentence):
        yield normalize(low),normalize(high),unit.rstrip('s').replace('%','percent')

def compatible(source,claim):
    if WEAK.search(source) and STRONG.search(claim) and not STRONG.search(source):
        return False
    if re.search(r'\b(?:not|never|avoid)\b',source) and not re.search(r'\b(?:not|never|avoid)\b',claim):
        return False
    if 'some people' in source and 'some people' not in claim and not WEAK.search(claim):
        return False
    for person in PERSON.findall(source):
        if ('child' if person.startswith('child') else person.rstrip('s')) not in claim:
            return False
    for match in CUE.finditer(source):
        cue=match.group()
        if cue not in CUE.findall(claim):
            return False
        # Prevent moving the same count between different steps of an exercise.
        if cue in ('before','after','during','while','when','if','unless','except','until'):
            clause=re.split('[,;.]',source[match.end():])[0]
            anchors=set(re.findall(r'\b[a-z]{4,}\b',clause))-{'your','with','that','then','take','deep','slow','breaths'}
            if anchors and not anchors.intersection(claim.split()):
                return False
    return True

def conflict(text,excerpt):
    sources=SPLIT.split(excerpt.casefold())
    for sentence in SPLIT.split(text.casefold()):
        claim=re.sub(r'[,;.!?](?!\d)',' ',sentence)
        for pair in measures(sentence):
            if not any(pair in measures(s) and compatible(s,claim) for s in sources):
                return True
        if re.search(r'\b(mindfulness|meditation|breathing|relaxation)\b',claim):
            if re.search(r'\b(cures?|guarantees?|replaces? treatment)\b',claim):
                return True
            if re.search(r'\b(?:avoid|unsafe|unsuitable|inappropriate|not suitable|not for)\b',claim):
                if not any(compatible(s,claim) and re.search(
                        r'\b(?:avoid|unsafe|unsuitable|inappropriate|not suitable|not for)\b',s)
                        for s in sources):
                    return True
            if STRONG.search(claim) and WEAK.search(excerpt.casefold()) and not STRONG.search(excerpt.casefold()):
                return True
            if re.search(r'\b(everyone|anyone|always|never|no one|all people)\b',claim) and (
                    CUE.search(excerpt.casefold()) or WEAK.search(excerpt.casefold()) or PERSON.search(excerpt.casefold())):
                return True
    return False

def sentences(text):
    for sentence in SPLIT.split(text.casefold()):
        tokens=re.findall(r"[\w']+",sentence)
        if len(tokens)>=8 and len(set(tokens))>=5:
            yield tuple(tokens)

def distinct(text,seen):
    for key in sentences(text):
        require(key not in seen,'Repeated explanatory sentence')
        seen.add(key)

def changes(before,after):
    from scope813 import conflict as unsupported
    def key(c):
        return tuple(c.get(k) for k in ('block','url','excerpt','claim'))
    old={key(c) for c in before['evidence_log']}
    seen=set()
    # Unchanged paragraphs are context, never repair targets.
    for c in after['evidence_log']:
        if key(c) in old:
            seen.update(sentences(c['claim']))
    for c in after['evidence_log']:
        if key(c) not in old:
            require(c.get('excerpt') and not unsupported(c['claim'],c['excerpt']),
                    'Changed claim outside evidence scope')
            distinct(c['claim'],seen)
