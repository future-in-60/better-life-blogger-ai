"""Collect reachable documents before choosing a publication question."""
import os
import datetime,json,time,re
from pathlib import Path
from urllib.parse import urlsplit,urljoin
import requests
from bs4 import BeautifulSoup
import research as r
from quality import similar

STATE=Path('checkpoint/source-first-v80.json')
def institution(url):
    host=urlsplit(url).hostname or ''
    # MedlinePlus belongs to the National Library of Medicine at NIH.
    for owner,aliases in {'nih.gov':('medlineplus.gov','cancer.gov','nia.nih.gov'),
                          'usda.gov':('myplate.gov','nutrition.gov','fsis.usda.gov'),
                          'epa.gov':('energystar.gov',),'cornell.edu':('allaboutbirds.org',)}.items():
        if any(host==alias or host.endswith('.'+alias) for alias in aliases):
            return owner
    if host=='weather.gov' or host.endswith('.weather.gov'): return 'noaa.gov'

    return '.'.join(host.split('.')[-3 if host.endswith(('.org.uk','.gov.au')) else -2:])
def state():
    try: return json.loads(STATE.read_text())
    except (OSError,ValueError): return {}
def persist(data):
    STATE.parent.mkdir(exist_ok=True); tmp=STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(data)); tmp.replace(STATE)
def feed_links(url, terms, log):
    if not r.allowed(url): return []
    try:
        with requests.get(url,timeout=10,stream=True,allow_redirects=False) as resp:
            if resp.status_code!=200: return []
            data=bytearray()
            for chunk in resp.iter_content(16384):
                data.extend(chunk)
                if len(data)>2000000: return []
        soup=BeautifulSoup(bytes(data),'html.parser'); out=[]
        for tag in soup.find_all(['loc','link','a']):
            u=urljoin(url,tag.get('href') or tag.get_text(strip=True)); path=urlsplit(u).path.lower()
            if r.allowed(u) and institution(u)==institution(url) and any(t in path for t in terms) and not path.endswith('.xml'): out.append(u)
        return list(dict.fromkeys(out))[:8]
    except (requests.RequestException,ValueError) as e: log.append({'feed':url,'reason':type(e).__name__}); return []
def collect(item, old, log):
    from concurrent.futures import ThreadPoolExecutor
    memo = item.get('_pages', {})
    terms=item.get('terms',[]); urls=list(item['urls'])+old.get('urls',[])
    for feed in item.get('feeds',[]): urls.extend(feed_links(feed,terms,log))
    pages={}
    def get(u):
        local=[]; page=r.fetch(u,local); return u,page,local
    candidates = r.diverse(urls)[:16]
    retained=[]
    if item.get('guide','').startswith('auto') or (('_refill821' in item or os.getenv('RESEARCH_STOCK')=='true') and item.get('question')):
        from supply819 import providers
        # A second diversity sort could discard the very pages retained by
        # resumable(). Include past providers first, still fetch and re-audit.
        retained=providers(item['question'])
        pool=list(dict.fromkeys(retained+candidates))
        candidates=pool[:16]
        if len(retained)>16:
            memo.setdefault('_provider_limit',{})[item['question']]=set(retained[16:])
    missing = [u for u in candidates if u not in memo]
    traces={}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for u,page,local in pool.map(get,missing):
            traces[u]=local
            log.extend(local)
            memo[u] = page
            if '_downloaded' in item and (page or any(x.get('downloaded') for x in local)):
                item['_downloaded'].add(u)
    for u in candidates:
        if len(r.units(memo[u]))>=3 or (
                u in retained and memo[u] and ('_refill821' in item or os.getenv('RESEARCH_STOCK')=='true')):
            pages[u]=memo[u]
    if os.getenv('RESEARCH_STOCK')=='true':
        from pipeline8244 import documents
        documents(item,candidates,memo,traces,pages)
    if '_counts' in item:
        item['_counts'].update(requested=len(candidates),
            downloaded=sum(u in item['_downloaded'] for u in candidates),
            extracted=sum(bool(memo[u].strip()) for u in candidates))
    return pages

def extract(question,pages,generate,log):
    # Reuse exact excerpt selection, with fetched pages supplied explicitly.
    from evidence_gate import extract as semantic_extract
    return semantic_extract(question,pages,generate,log)

def choose(generate,existing,signals,brief='',supplied=None,record_cooldown=True):
    attempts=[]; data=state(); now=time.time()
    items=r.catalog(); recent=next((p.get('category') for p in reversed(existing) if p.get('category')),None)
    offset=datetime.date.today().toordinal()%len(items); items=items[offset:]+items[:offset]; items.sort(key=lambda x:x.get('category')==recent)
    if brief:
        items=[x for x in items if similar(brief,x['question'])] or [{'question':brief,'urls':[],'category':'Lifestyle'}]
    for item in items[:20]:
        seed=item['question']; log=[]; old=data.get(seed,{})
        if not brief and (any(similar(seed,p.get('title','')) for p in existing) or old.get('retry_after',0)>now):
            attempts.append({'question':seed,'reason':'duplicate or cooldown'}); continue
        pages=collect(item,old,log)
        if len({institution(u) for u in pages})<4:
            for u in r.diverse(r.discover(brief or seed,log))[:8]:
                if u not in pages:
                    page=r.fetch(u,log)
                    if len(r.units(page))>=3: pages[u]=page
        data[seed]={'urls':list(pages),'retry_after':0}
        if len({institution(u) for u in pages})>=3:
            question=brief or seed
            if not brief:
                try:
                    proposal=generate('Choose one narrow practical English reader question supported by these already fetched documents. Stay on the seed topic. Return JSON {"queries":["question"]}. Seed: '+seed+'\n'+json.dumps({u:r.units(p)[:18] for u,p in pages.items()}),'queries')['queries']
                    if proposal and similar(seed,proposal[0]): question=proposal[0]
                except r.InvalidResponse: pass
            if not any(similar(question,p.get('title','')) for p in existing):
                evidence=r.dedupe(extract(question,pages,generate,log))
                if not r.sufficient(evidence):
                    extra={}
                    for u in r.diverse(r.discover(question,log))[:8]:
                        if u not in pages:
                            page=r.fetch(u,log)
                            if len(r.units(page))>=3: extra[u]=page
                    if extra:
                        evidence=r.dedupe(evidence+extract(question,extra,generate,log))
                        data[seed]['urls']=list(pages)+list(extra)
                if r.sufficient(evidence):
                    attempts.append({'question':question,'category':item.get('category'),'sources':len({institution(e['url']) for e in evidence}),'unique_excerpts':len(evidence),'sufficient':True,'details':log}); persist(data); return question,evidence,attempts
        data[seed]['retry_after']=now+86400 if record_cooldown else 0
        attempts.append({'question':seed,'reachable_institutions':len({institution(u) for u in pages}),'sufficient':False,'details':log})
        persist(data)
    return '',[],attempts
