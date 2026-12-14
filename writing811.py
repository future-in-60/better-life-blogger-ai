"""Allocate space, never infer support from a writing budget."""
import re
from urllib.parse import urlsplit
from blocks864 import require

def words(text):
    return len(re.findall(r"\b[\w'-]+\b",text))

def cues(text):
    return re.findall(r'\b(?:unless|except|only|before|after|when|if|avoid|instead|may|should|can)\b',text.lower())

def weight(row):
    text=row['excerpt']
    return 30+min(30,words(text))+min(8,4*len(set(cues(text))))

def slots(plan,indexed,*,include_example=True):
    order=[(s['heading'],k) for s in plan for k in s['sources']]
    weights=[weight(indexed[k]) for _,k in order]
    overhead=sum(words(s['heading']) for s in plan)+(57 if include_example else 0)
    overhead+=sum(1+words(urlsplit(indexed[k]['url']).hostname.removeprefix('www.')) for _,k in order)
    require(overhead<300,'Excessive outline overhead')
    available=1000-overhead
    fields={}
    total=sum(weights)
    cumulative=last=0
    for i,((heading,k),w) in enumerate(zip(order,weights)):
        cumulative+=w
        end=round(available*cumulative/total)
        row=indexed[k]
        fields[f'p{i}']=dict(row,source_id=k,target_words=end-last,
            focus=heading if i else 'Direct answer',qualifiers=sorted(set(cues(row['excerpt']))))
        last=end
    if include_example:
        fields['example']='Imagined choice only, 55 words'
    return fields

def needs_depth(rows):
    # Only a scheduling hint. Never count pending excerpts as support.
    return len(rows)<18


def profile(draft,evidence):
    """Count actual block lengths and local assignments without emitting manuscript text."""
    from bs4 import BeautifulSoup
    from editorial83 import blocks
    index={(e['url'],e['excerpt']):i for i,e in enumerate(evidence)}
    log=draft.get('evidence_log',[])
    section=0
    rows=[]
    for i,node in enumerate(blocks(BeautifulSoup(draft['body'],'html.parser'))):
        if node.name=='h2':
            section+=1
        if node.name!='p':
            continue
        links=[a.get('href') for a in node.find_all('a')]
        ids={index.get((c['url'],c['excerpt']),-1) for c in log
             if c.get('block')==i and c['url'] in links}
        for a in node.find_all('a'):
            a.decompose()
        rows.append([i,section,words(node.get_text(' ',strip=True)),len(links),sorted(ids)])
    return rows


def first_pass(draft, fields, verified_count):
    """Measure generated text before any length repair or independent audit."""
    from quality import audit
    pairs=[[fields['p'+str(i)]['target_words'],words(c['claim'])]
           for i,c in enumerate(draft['evidence_log'])]
    count=audit(draft['body'],[])['words']
    return dict(words=count,in_range=800<=count<=1200,target_actual=pairs,
                met=sum(actual>=target for target,actual in pairs),
                assigned=len({c['source_id'] for c in draft['evidence_log']}),
                verified_pool=verified_count)


def prose_schema(prompt):
    """Ask for one sourced point and an optional application in the same call."""
    from repair886 import prose_schema as plain
    schema=plain(prompt)
    fields={}
    for key in schema['required']:
        fields[key]=dict(type='string')
        if key!='example':
            for prefix in ('detail_','use_'):
                fields[prefix+key]=dict(type='string')
    return dict(type='object',properties=fields,required=list(fields),additionalProperties=False)


def assemble(prompt,raw):
    import json
    from response_guard import InvalidResponse
    def unique(rows):
        if len(dict(rows))!=len(rows):
            raise InvalidResponse('Duplicate prose slot')
        return dict(rows)
    try:
        parts=json.loads(raw or '',object_pairs_hook=unique)
    except (ValueError,TypeError):
        raise InvalidResponse('Malformed prose') from None
    if (not isinstance(parts,dict) or set(parts)!=set(prose_schema(prompt)['required'])
            or not all(isinstance(text,str) for text in parts.values())):
        raise InvalidResponse('Prose slot mismatch')
    out={}
    for key,text in parts.items():
        if key.startswith(('detail_','use_')):
            continue
        sentences=[text.strip()]
        for prefix in ('detail_','use_'):
            detail=parts.get(prefix+key,'').strip()
            if detail:
                if not text.strip() or detail.casefold() in ' '.join(sentences).casefold():
                    raise InvalidResponse('Missing or repeated factual point')
                sentences.append(detail)
        out[key]=' '.join(sentences)
    return json.dumps(out)
