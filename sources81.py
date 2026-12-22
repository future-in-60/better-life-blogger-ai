"""Candidate official guides. Only live, independently audited passages enter the registry."""
import json
from pathlib import Path
from urllib.parse import urlsplit
from collections import Counter, defaultdict
from itertools import zip_longest
from hashlib import sha256
import time

INVENTORY = json.loads(Path(__file__).with_name('official_sources.json').read_text())
REACHABLE = {url for probe in INVENTORY['probes'] for url in probe['reachable']}
EXTRA = {
    'first vegetable garden': [
        'https://extension.uga.edu/publications/detail.html?number=C963',
        'https://extension.uga.edu/publications/detail.html?number=C943',
        'https://extension.missouri.edu/publications/g6201',
        'https://extension.missouri.edu/publications/g6202',
        'https://content.ces.ncsu.edu/vegetable-gardening-a-beginners-guide',
        'https://content.ces.ncsu.edu/extension-gardener-handbook/16-vegetable-gardening',
        'https://extension.umn.edu/planting-and-growing-guides/planting-vegetable-garden',
        'https://extension.umd.edu/resource/how-start-vegetable-garden',
        'https://extension.oregonstate.edu/catalog/pub/em-9027-growing-your-own',
        'https://extension.psu.edu/vegetable-gardening-a-beginners-guide',
        'https://extension.okstate.edu/fact-sheets/oklahoma-garden-planning-guide.html',
        'https://extension.uga.edu/publications/detail.html?number=C787',
    ],
    'start seeds indoors': [
        'https://extension.missouri.edu/publications/g6570',
        'https://extension.umn.edu/planting-and-growing-guides/starting-seeds-indoors',
        'https://extension.umd.edu/resource/starting-seeds-indoors',
        'https://extension.uga.edu/publications/detail.html?number=B1432',
        'https://content.ces.ncsu.edu/extension-gardener-handbook/13-propagation',
        'https://extension.psu.edu/seed-starting-indoors',
        'https://extension.unh.edu/resource/starting-plants-seed-fact-sheet',
        'https://extension.colostate.edu/topic-areas/yard-garden/growing-plants-from-seed-7-409/',
    ],
    'home compost pile': [
        'https://extension.oregonstate.edu/gardening/soil-compost/composting-home',
        'https://extension.illinois.edu/composting/compost-materials',
        'https://content.ces.ncsu.edu/backyard-composting-of-yard-garden-and-food-discards',
        'https://extension.missouri.edu/publications/g6956',
        'https://extension.colostate.edu/topic-areas/yard-garden/composting-yard-waste-7-212/',
    ],
    'container vegetable garden': [
        'https://extension.wisc.edu/articles/container-gardening/',
        'https://content.ces.ncsu.edu/extension-gardener-handbook/18-plants-grown-in-containers',
        'https://extension.missouri.edu/publications/g6985',
        'https://extension.okstate.edu/fact-sheets/container-gardening.html',
        'https://extension.uga.edu/publications/detail.html?number=C787',
        'https://extension.arizona.edu/sites/extension.arizona.edu/files/pubs/az1436.pdf',
    ],
    'wasted food through': [
        'https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/leftovers-and-food-safety',
        'https://www.fda.gov/food/consumers/tips-reduce-food-waste',
        'https://www.myplate.gov/eat-healthy/healthy-eating-budget/make-plan',
        'https://extension.umn.edu/preserve-your-own-food/food-storage',
    ],
    'preserve old photographs': [
        'https://www.archives.gov/preservation/family-archives/storing',
        'https://www.archives.gov/preservation/family-archives/handling',
        'https://www.loc.gov/preservation/care/photolea.html',
        'https://www.nps.gov/museum/publications/conserveogram/14-01.pdf',
    ],
    'regular walking habit': [
        'https://www.nhlbi.nih.gov/health/heart/physical-activity/getting-started',
        'https://www.cdc.gov/physical-activity/php/about/walking.html',
        'https://medlineplus.gov/walking.html',
        'https://www.health.harvard.edu/exercise-and-fitness/walking-your-steps-to-health',
    ],
    'active listening with children': [
        'https://www.cdc.gov/parenting-toddlers/communication/active-listening.html',
        'https://extension.umn.edu/communication-and-screen-time/positive-communication-young-children',
        'https://www.canr.msu.edu/news/active_listening_is_a_key_to_effective_communication',
    ],
}

def enrich(item):
    extra = next((v for k,v in EXTRA.items() if k in item['question'].lower()), [])
    return dict(item, urls=sorted(dict.fromkeys(item['urls'] + extra), key=lambda u: u not in REACHABLE), curated=bool(extra))

def balanced(items, existing, state):
    groups = defaultdict(list)
    history = [p['category'] for p in existing if p.get('category')][-20:]
    counts = Counter(history)
    for item in items:
        groups[item.get('category')].append(enrich(item))
    order = sorted(groups, key=lambda k: (bool(history and k == history[-1]), counts[k]))
    for group in groups.values():
        def priority(item):
            known = set(state.get(item['question'], {}).get('urls', []))
            live = known | (set(item['urls']) & REACHABLE)
            institutions = {'.'.join(urlsplit(u).hostname.split('.')[-2:]) for u in live}
            return (len(institutions)<3, not item['curated'], -len(known))
        group.sort(key=priority)
    return [x for row in zip_longest(*(groups[k] for k in order)) for x in row if x]

REGISTRY = Path('checkpoint/approved-v81.json')

def lookup(question, url, page, model):
    key = sha256(json.dumps([question, url, page, model, 'audit81']).encode()).hexdigest()
    try:
        record = json.loads(REGISTRY.read_text()).get(key, {})
    except (OSError, ValueError):
        record = {}
    if (record.get('question')==question and record.get('url')==url
            and 0 <= time.time() - record.get('time', 0) < 7*86400):
        if 'binding' in record or 'seal' in record:
            import audit895,inventory820
            binding=record.get('binding')
            if (not isinstance(binding,dict) or
                    record.get('seal')!=audit895.digest([question,url,binding]) or
                    binding!=inventory820.bind(page,record['excerpts'],model)):
                return key,[]
        return key, record['excerpts']
    return key, []

def store(key, question, url, excerpts, *, page=None,model=None):
    try:
        db = json.loads(REGISTRY.read_text())
    except (OSError, ValueError):
        db = {}
    db[key] = dict(time=time.time(), question=question, url=url, excerpts=excerpts)
    if page is not None:
        import inventory820,audit895
        binding=inventory820.bind(page,excerpts,model)
        db[key].update(binding=binding,seal=audit895.digest([question,url,binding]))
    REGISTRY.parent.mkdir(exist_ok=True)
    tmp = REGISTRY.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(sorted(db.items(), key=lambda kv: kv[1]['time'])[-300:])))
    tmp.replace(REGISTRY)
