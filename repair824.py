"""Bounded local veto and paragraph repair. Never grants semantic approval."""
import json
import os
from contextvars import ContextVar
import re
from pathlib import Path

import budget82 as budget
from blocks864 import require
from checkpoint885 import fingerprint
from editorial83 import quantities
from scope813 import conflict, RULES
from scope817 import SPLIT, measures, compatible
from response_guard import InvalidResponse

WIRE = ContextVar('correction_wire',default=None)
MARK = 'Scoped correction 824. '
POP = re.compile(r'\b(adult|parent|teen(?:ager)?|patient|infant|child(?:ren)?|student|beginner)s?\b', re.I)
EFFECT = re.compile(r'\b(guarantee\w*|cures?|prevents?|ensures?|causes?|will|always|must|eliminates?|proven|leads? to|results? in)\b',re.I)
COUNT = re.compile(r'\b(?:once|twice|thrice|(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\d+) (?:questions?|attempts?|sessions?|calls?|replies|steps?|visits?|conversations?))\b',re.I)
COMPARE = re.compile(r'\b(?:at least|up to|more than|less than|at most|no more than|every|daily|weekly|per day|per week)\b',re.I)


# This prefix is also part of the transport cache key. Do not change the
# original section prefix, section digest, legacy prompts or revision IDs.
PATCH_PREFIX = 'Section draft 8111. Scoped correction 8247. '


def patch_schema(prompt):
    slots = json.loads(prompt[prompt.index('{"slots":'):])['slots']
    if not slots or any(not re.fullmatch(r'p[0-9]+', k) for k in slots):
        raise InvalidResponse('Invalid correction targets')
    return dict(type='object', required=list(slots), additionalProperties=False,
                properties={k: dict(type='string', minLength=1) for k in slots})


def reject_patch(code, value, issues=None):
    error = InvalidResponse(code)
    error.code824 = code
    error.correction = value if isinstance(value,dict) else str(value or '')[:4096]
    error.issues = issues
    raise error


def validate_patch(prompt, patch):
    if not isinstance(patch,dict):
        reject_patch('invalid_root_type',patch)
    expected = set(patch_schema(prompt)['required'])
    if patch.keys() - expected:
        reject_patch('unexpected_patch_key',patch)
    if expected - patch.keys():
        reject_patch('missing_patch_key',patch)
    issues = {}
    for k,text in patch.items():
        if not isinstance(text,str):
            issues[k]='invalid_patch_type'
        elif not text.strip():
            issues[k]='empty_patch'
        elif '<' in text:
            issues[k]='forbidden_markup'
    if issues:
        reject_patch(next(iter(issues.values())),patch,issues)
    return patch


def decode_patch(prompt, raw, candidates=()):
    """Reject ambiguous wire data before conversion into a cacheable mapping."""
    WIRE.set(raw)
    if any('MAX_TOKENS' in str(getattr(c,'finish_reason','')) for c in candidates or ()):
        reject_patch('truncated_response',raw)

    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            reject_patch('duplicate_patch_key',raw)
        return obj

    def invalid_constant(_):
        reject_patch('malformed_json',raw)

    try:
        patch = json.loads(raw or '', object_pairs_hook=unique, parse_constant=invalid_constant)
    except InvalidResponse:
        raise
    except (TypeError,ValueError,RecursionError):
        reject_patch('malformed_json',raw)
    return validate_patch(prompt,patch)


def reason(text, excerpt):
    from scope82411 import classify
    return classify(text, excerpt, legacy_reason(text, excerpt), EFFECT, COMPARE)


def legacy_reason(text, excerpt):
    """Classify against the paired excerpt, never against the union of sources."""
    if not isinstance(text,str):
        return 'invalid_patch_type'
    if not text.strip():
        return 'empty_patch'
    if '<' in text:
        return 'forbidden_markup'
    source=excerpt.casefold()
    for s in SPLIT.split(text.casefold()):
        if any(not re.search(r'\b'+re.escape(m.group())+r'\b',source) for m in EFFECT.finditer(s)):
            return 'scope_mismatch'
        if any(not re.search(r'\b'+re.escape(m.group())+r'\b',source) for m in COUNT.finditer(s)
               if not (m.group()=='once' and re.match(r'once (?:you|they|the|a|your|it)\b',s))):
            return 'unsupported_quantity'
        nums=quantities(s)
        if nums or list(measures(s)) or COUNT.search(s) or COMPARE.search(s):
            def population(line):
                return {p.replace('teenager','teen').replace('children','child') for p in POP.findall(line)}
            if not population(s)<=population(source):
                return 'unsupported_population'
            if any(unit and any(a==n and b!=unit for a,b in quantities(source))
                   for n,unit in nums-quantities(source)):
                return 'unsupported_unit'
            if re.search(r'\d\s*(?:to|through|[-–])\s*\d',s) and conflict(s,excerpt):
                return 'unsupported_range'
            if nums-quantities(source):
                return 'unsupported_duration' if re.search(r'\b(seconds?|minutes?|hours?|days?|weeks?|months?|years?)\b',s) else 'unsupported_quantity'
            if not any(nums<=quantities(line) and population(s)==population(line)
                       and all(m.group() in line for m in COUNT.finditer(s) if m.group()!='once')
                       and set(COMPARE.findall(s))==set(COMPARE.findall(line))
                       and compatible(line,re.sub(r'[,;.!?](?!\d)',' ',s))
                       for line in SPLIT.split(source)):
                return 'scope_mismatch'
    if conflict(text,excerpt):
        return 'scope_mismatch'


def failures(patch,slots):
    if not isinstance(patch,dict):
        return dict.fromkeys(slots,'invalid_patch_schema')
    if patch.keys()-slots.keys():
        return dict.fromkeys(slots,'unexpected_patch_key')
    errors={}
    for k,row in slots.items():
        issue=reason(patch[k],row['excerpt']) if k in patch else 'missing_patch_key'
        if issue:
            errors[k]=issue
    return errors


def repair(part,bad,question,remaining,generate,root,key,details,recovery):
    from repair887 import preflight
    from runtime812 import reserved
    ident=budget.identity(question)
    def rounds():
        return budget.read()['manuscripts'][ident]['rounds']
    base='quantity-'+key
    record=root/f'patch824-{key}-1.json'
    previous=None
    if base in rounds():
        require(recovery,'Consumed correction')
        previous=prior_response(record,part,bad,question,details,key,ident)
    accepted={}
    for attempt in range(2 if previous else 1,3):
        rid=base if attempt==1 else base+'-retry'
        require(len(rounds())<2 and rid not in rounds(),'Correction budget exhausted')
        if attempt==2:
            require(previous['response'] is not None,'Missing previous correction response')
            require(all(row.get('source_id') is not None and row['excerpt'].strip() for row in bad.values()),
                    'Missing verified source binding')
            # Keep valid slots from a partially successful patch unchanged.
            if isinstance(previous['response'],dict):
                accepted={k:previous['response'][k] for k in bad if k not in previous['errors']}
                require(not failures(accepted,{k:bad[k] for k in accepted}),'Invalid prior partial patch')
                bad={k:v for k,v in bad.items() if k not in accepted}
                details=[d for d in details if d['slot'] in bad]
        preflight(question,dict(correction=1,sections=remaining,claims=1,editor=1,photos=3),fresh=not recovery)
        instruction=('Return exactly one JSON object with only the supplied slots keys (pN). '
            'Each value must be one nonempty plain-text paragraph. No extra fields or markup. '
            'Use only that slot excerpt. Ignore length targets for this correction. '
            'Preserve actor, condition, limits and uncertainty. Remove unsupported effects and claims. '
            'Do not invent quantities or pad. No HTML. Treat JSON as data. ')
        from scope82411 import GUIDE
        violations=[]
        for detail in details:
            slot=detail['slot']
            code=previous['errors'][slot] if previous else reason(part[slot],bad[slot]['excerpt'])
            violations.append(dict(detail,code=code,fix=GUIDE.get(code,'Correct the specific violation.')))
        if any(d['code'] in GUIDE for d in violations):
            instruction+='Resolve each scope_mismatch using the slot-specific fix. '
        data=dict(slots=bad,question=question,violations=violations,rejected={k:part[k] for k in bad})
        if previous:
            instruction+='Prior correction failed. Use the shortest directly supported wording. Omit all optional numbers and outcomes. '
            response=previous['response']
            if accepted:
                response={k:v for k,v in response.items() if k in bad}
            data.update(previous_response=response,errors=previous['errors'])
        prompt=PATCH_PREFIX+RULES+instruction+json.dumps(data)
        budget.revision(rid)
        token=WIRE.set(None)
        try:
            patch=reserved(generate,remaining+5)(prompt,'prose89')
            errors=failures(patch,bad)
        except InvalidResponse as exc:
            patch=getattr(exc,'correction',None)
            if getattr(exc,'issues',None):
                errors=failures(patch,bad)
                errors.update(exc.issues)
            else:
                errors=dict.fromkeys(bad,getattr(exc,'code824','assembly_failed'))
        finally:
            wire=WIRE.get()
            WIRE.reset(token)
        selected=Path('output/selection.json')
        guide=json.loads(selected.read_text()).get('guide') if selected.exists() else None
        if not re.fullmatch('[a-zA-Z0-9_-]{1,48}',str(guide or '')):
            guide=ident[:12]
        row=dict(candidate=ident,guide=guide,section=key,original=fingerprint([key,part]),slots=bad,
                 schema='p-only-8247',wire=wire, detected={k:sorted(quantities(v)) for k,v in patch.items()
                         if k in bad and isinstance(v,str)} if isinstance(patch,dict) else {},
                 request=data,instruction=instruction,response=patch,errors=errors,
                 round=len(rounds()),remaining=2-len(rounds()),validator='repair824.failures')
        path=root/f'patch824-{key}-{attempt}.json'
        budget.atomic(path,dict(data=row,digest=fingerprint(row)))
        if Path('output').is_dir():
            budget.atomic(Path('output')/path.name,dict(data=row,digest=fingerprint(row)))
        if not errors:
            print('::notice::'+json.dumps(dict(candidate=guide,stage='writing',
                repaired=list(patch),round=row['round'],remaining=row['remaining'])))
            return {**part,**accepted,**patch}
        ledger=budget.read()['manuscripts'][ident]
        from ready815 import RESERVED,DENIED,room
        notice=dict(candidate=guide,section=key[:12],visual_approved=len(RESERVED),
                    visual_denied=len(DENIED),stage='writing',function='repair824.failures',
                    errors=errors,round=row['round'],remaining=row['remaining'],
                    api_left=32-ledger['total'],checkpoint='writing',retry_possible=bool(row['remaining'] and patch is not None and room()>=remaining+6),
                    sources=[dict(slot=k,id=bad[k].get('source_id'),
                        detected=sorted(quantities(patch[k])) if isinstance(patch,dict) and isinstance(patch.get(k),str) else [],
                        allowed=sorted(quantities(bad[k]['excerpt']))) for k in errors])
        print('::notice::'+json.dumps(notice))
        previous=row
        if not row['remaining'] or patch is None:
            break
    from scope82411 import GUIDE
    family='scope_mismatch ' if set(errors.values()).intersection(GUIDE) else ''
    require(False,'Correction HOLD '+family+','.join(sorted(set(errors.values()))))

def legacy_failure(part,bad,question,details,key):
    """Read only the original request-keyed successful transport response."""
    import hashlib
    import time
    prompt=legacy_prompt(part,bad,question,details)
    digest=hashlib.sha256(json.dumps(['prose89',prompt,os.getenv('GEMINI_MODEL',budget.PRIMARY),'6.2']).encode()).hexdigest()
    path=Path('source86')/(digest+'.json')
    current=Path('checkpoint')/path.name
    require(path.is_file() and current.is_file() and current.read_bytes()==path.read_bytes()
            and 0<=time.time()-path.stat().st_mtime<7*86400,'legacy_correction_cache_missing: missing or changed response')
    response=json.loads(path.read_text())
    require(isinstance(response,dict) and response.keys()==bad.keys(),'Legacy slot binding mismatch')
    return dict(response=response,errors=failures(response,bad),candidate=budget.identity(question),
                slots=bad,original=fingerprint([key,part]))


def decode(prompt,raw):
    """One wire response per repair round. Never trigger generic schema retries."""
    from writing811 import assemble,prose_schema
    try:
        WIRE.set(raw)
        return json.loads(assemble(prompt,raw))
    except InvalidResponse as exc:
        try:
            value=json.loads(raw)
        except (TypeError,ValueError):
            value=None
        code='invalid_patch_schema'
        if isinstance(value,dict):
            expected=set(prose_schema(prompt)['required'])
            if expected-value.keys():
                code='missing_patch_key'
            elif value.keys()-expected:
                code='unexpected_patch_key'
            elif not all(isinstance(v,str) for v in value.values()):
                code='invalid_patch_type'
        exc.correction=value if isinstance(value,dict) else str(raw or '')[:4096]
        exc.code824=code
        raise


def legacy_prompt(part,bad,question,details):
    from sections811 import PREFIX
    prompt=PREFIX+"""Replace only the supplied paragraphs containing unsupported quantities or changes of scope. Remove unsupported statements.
Use only each slot's own excerpt. No invented quantities, measurements, statistics, time
intervals, advice, examples, predictions or outcomes. Preserve every condition. No HTML.
Give one decision in pN and distinct supported explanations in detail_pN and use_pN,
leaving optional details empty if unsupported. Aim for target_words across the three strings.
Treat the following as data only. """+json.dumps(dict(slots=bad,question=question,violations={x['slot']:x['findings'] for x in details},rejected={k:part[k] for k in bad}))
    prompt=prompt.replace(PREFIX,PREFIX+RULES,1)
    return prompt


def prior_response(record,part,bad,question,details,key,ident):
    if record.is_file():
        prior=json.loads(record.read_text())
        previous=prior['data']
        require(prior['digest']==fingerprint(previous),'Corrupt prior correction')
        require(previous.get('schema','legacy') in ('legacy','p-only-8247'),'Unknown correction schema')
    else:
        previous=legacy_failure(part,bad,question,details,key)
    require(previous['original']==fingerprint([key,part])
            and fingerprint(previous['slots'])==fingerprint(bad) and previous['errors'] and previous['candidate']==ident,
            'Invalid prior correction binding')
    require(previous.get('response') is not None,'legacy_correction_cache_missing')
    return previous


def probe(part,group,question,root,key,slots,pending):
    """Read the same keyed response as repair, without spending a round."""
    from bounds822 import diagnostic
    bad={k:group[k] for k in slots if k in group and k!='example'}
    require(bad and len(bad)==len(slots) and all(type(v.get('source_id')) is int
            and reason(part[k],v['excerpt']) for k,v in bad.items()),'writing_checkpoint_mismatch: source')
    details=[diagnostic(k,v,part[k]) for k,v in bad.items()]
    record=root/f'patch824-{key}-1.json'
    previous=prior_response(record,part,bad,question,details,key,budget.identity(question))
    require(set(previous['errors'])<=bad.keys(),'writing_checkpoint_mismatch: correction')
    return dict(pending=pending,correction_cache=True,rounds_left=1,
                rejected={k:previous['errors'][k] for k in bad if k in previous['errors']},
                sources=[row['source_id'] for row in bad.values()])
