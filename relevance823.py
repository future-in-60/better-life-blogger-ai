"""Document-level leads only. Never grant evidence status from these checks."""
import re
from inventory820 import classify

# Context-sensitive vocabulary. Neither the URL nor a shared setting is proof.
FACETS = {
    'yogastart': (r'yoga|asana\w*|vinyasa|hatha|iyengar',
                  r'class\w*|instructor\w*|teacher\w*|posture\w*|pose\w*|modif\w*|adapt\w*|prop[s]?|style\w*|studio\w*|session\w*'),
    'dancing': (r'danc\w*|ballet|ballroom|tango|waltz|swing dancing|hip.hop',
                r'class\w*|lesson\w*|style\w*|shoe\w*|footwear|clothes|clothing|attire|wear|partner\w*|solo|social|outfit\w*'),
    'cycling': (r'bik\w*|bicycl\w*|cycling|cyclist\w*|pedalling|pedaling',
                r'helmet\w*|brake\w*|tyres?|tires?|signal\w*|lane\w*|traffic|route\w*|road\w*|lights?|visibility|reflect\w*|pedals?'),
    'stars': (r'stargaz\w*|skywatch\w*|night sky|astronom\w*|constellation\w*|stars|planets?|milky way|celestial',
              r'dark\w*|vision|eyes?|light\w*|sky map\w*|observe|locate|telescope\w*|binoculars|horizon|moon\w*|view\w*|weather|cloud\w*')
}
VERB = re.compile(r'\b(wear|pick|adjust|inspect|signal|fit|adapt|modify|locate|observe|protect|bring|join|test|switch|tell|talk|watch|ride|practice|practise|prefer|match|look|attend|seek|verify)\b',re.I)


def facets(item):
    pair=FACETS.get(item.get('guide'))
    if pair:
        return tuple(re.compile(r'\b(?:'+pattern+r')\b',re.I) for pattern in pair)


def direct(item,lines):
    """Require local subject + task + guidance. Preserve original text for audits."""
    pair=facets(item)
    if not pair:
        return None
    subject,task=pair
    result=[]
    for line in lines:
        previous=""
        for sentence in re.split(r'(?<=[.!?])\s+',line):
            # Resolve explicit references inside a paragraph, never across pages
            # or a heading followed by an unrelated set of instructions.
            linked=subject.search(sentence) or (
                subject.search(previous) and task.search(previous)
                and re.match(r"(?:this|these|that|those|such|it|they)\b",sentence,re.I))
            if (linked and task.search(sentence)
                    and (classify(sentence) or VERB.search(sentence))):
                result.append(line)
                break
            previous=sentence
    return result


# For unprofiled questions, retrieval terms may support a subject but cannot
# establish it. In particular "keep", "open" and "young" are not subjects.
GENERIC=set("""keep open fresh young people seems seem should their they them with that which
from using make during before after through when while about without where what
choose start class beginner beginners adults individuals help plan better daily
healthy safely first tips best regular time different ways practical needs""".split())
TEEN=re.compile(r'\b(?:teen(?:s|ager[s]?|age)?|adolescen\w*)\b',re.I)
EXCHANGE=re.compile(r'\b(?:talk\w*|speak\w*|listen\w*|convers\w*|communicat\w*|discuss\w*|respond\w*|interrupt\w*|open.ended questions?|dialogue|ask\w*)\b',re.I)


def concepts(text):
    return {w[:5] for w in re.findall('[a-z]{4,}',text.lower()) if w not in GENERIC}


def linked_guidance(item,lines):
    """Find local task evidence, not a union of matches across the document."""
    from precision822 import intent, NAV, DO
    q=item.get('question','')
    focus=concepts(q)
    if not focus:
        return []
    support=concepts(' '.join(item.get('terms85',[]))+' '+item.get('intent',''))
    dialogue=intent(q)[1]
    teen=TEEN.search(q)
    result=[]
    for line in lines:
        if NAV.search(line):
            continue
        if contextual(item,line):
            result.append(line)
            continue
        for s in re.split(r'(?<=[.!?])\s+',line):
            if not (classify(s) or DO.search(s) or VERB.search(s)):
                continue
            local=concepts(s)
            if teen and not TEEN.search(s):
                continue
            if dialogue and not EXCHANGE.search(s):
                continue
            if ((teen and dialogue) or
                (local & focus and len(local & (focus|support))>=2)):
                result.append(line)
                break
    return result


def contextual(item,text):
    """A local observable distinction or safety instruction, never page-wide inference."""
    from precision822 import NAV
    if NAV.search(text) or facets(item):
        return None
    q=item.get('question','')
    def has(pattern,s):
        return re.search(r'\b(?:'+pattern+r')\b',s,re.I)
    if has('identify|recogni[sz]e|distinguish',q) and has('birds?|birdwatching',q):
        subject='birds?|sparrows?|finches|finch|raptors?|waterfowl|warblers?|plumage'
        action='compare|note|look for|listen for|distinguish|identified by|notice|check'
        criterion='silhouettes?|outlines?|colou?rs?|bill|beak|wing[s]?|calls?|song|markings?|patterns?|flight|tails?|plumage'
    elif has('food|meat|poultry',q) and has(r'grill\w*|barbecue|cook\w*|safe\w*',q):
        subject='meat|poultry|chicken|burgers?|steaks?|food'
        action='avoid|never|do not|separate|use|keep|wash|discard|check|measure'
        criterion='raw|uncooked|cooked|cross.contamination|thermometer|internal temperature|clean utensils'
    else:
        # An explicit reference can carry the task into the following
        # sentence inside the same original paragraph. Never join pages.
        focus=concepts(q)-{'your','with','their','these','that','this'}
        previous=''
        for line in re.split(r'(?<=[.!?])\s+',text):
            target=concepts(previous)&focus
            cue=has('compare|check|measure|avoid|inspect|adjust|choose|never|use|look for',line)
            if (len(target)>=2 and cue and has('its|them|their|these|those',line)
                    and has('before|unless|instead|against|after|when|if|for example',line)
                    and not TEEN.search(q)):
                return dict(target=sorted(target),action=cue.group().lower(),kind=['reference'],conditional=True)
            previous=line
        return None
    previous=''
    for sentence in re.split(r'(?<=[.!?])\s+',text):
        match=has(action,sentence)
        target=has(subject,sentence)
        if not target and has('it|its|them|their|these|those',sentence):
            target=has(subject,previous)
        if target and match and has(criterion,sentence):
            return dict(target=[target.group().lower()],action=match.group().lower(),
                        kind=['contextual'],conditional=bool(has('if|when|unless|never|before',text)))
        previous=sentence
    return None
