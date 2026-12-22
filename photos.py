"""Bounded photo discovery; Commons is the authoritative license source."""
import re, os, io, json, hashlib, base64, requests
from collections import Counter
from budget82 import QuotaStop
from resilience import ServicePaused
from urllib.parse import urlsplit, unquote
from bs4 import BeautifulSoup
from PIL import Image, ImageOps
UA='BetterLifeJournal/6.7 (https://betterlifejournaldaily.blogspot.com; wpffl95456@gmail.com)'
API='https://commons.wikimedia.org/w/api.php'
def get(url, **kw):
    r=requests.get(url,headers={'User-Agent':UA},timeout=18,**kw); r.raise_for_status(); return r

def commons(params):
    return get(API,params={'action':'query','format':'json','formatversion':2,'prop':'imageinfo','iiprop':'url|extmetadata|mime|size','iiurlwidth':1200,**params}).json().get('query',{}).get('pages',[])
staged=[]
prechecked={}
offline_providers=set()


def limited(provider,error):
    if getattr(getattr(error,'response',None),'status_code',None) in (401,429):
        offline_providers.add(provider)



def candidates(query, diagnostics=None):
    yield from (page for phrase,page in staged if phrase==query)

    diagnostics = diagnostics if diagnostics is not None else []
    if 'openverse' not in offline_providers:
        yield from openverse(query,diagnostics)
    if 'commons' not in offline_providers:
        yield from commons_candidates(query,diagnostics)


def openverse(query,diagnostics):
    try:
        r=get('https://api.openverse.org/v1/images/',params={'q':query,'license':'by,cc0','source':'wikimedia','category':'photograph','page_size':40})
        rows=r.json().get('results',[])
        titles=[]
        for row in rows:
            u=urlsplit(row.get('foreign_landing_url') or '')
            if u.hostname=='commons.wikimedia.org' and unquote(u.path).startswith('/wiki/File:'): titles.append(unquote(u.path)[6:])
            elif u.hostname=='commons.wikimedia.org' and unquote(u.path).startswith('/wiki/Special:FilePath/'): titles.append('File:'+unquote(u.path).split('/wiki/Special:FilePath/',1)[1])
        diagnostics.append({'provider':'openverse','query':query,'http_status':r.status_code,'results':len(rows),'commons_titles':len(titles)})
        if titles: yield from commons({'titles':'|'.join(dict.fromkeys(titles))})
    except (requests.RequestException,ValueError,TypeError) as e:
        limited('openverse',e)
        diagnostics.append({'provider':'openverse','query':query,'error':type(e).__name__,'http_status':getattr(getattr(e,'response',None),'status_code',None)})
def commons_candidates(query,diagnostics):
    for strategy,params in [('licensed',{'generator':'search','gsrsearch':query+' filetype:bitmap haslicense:cc-by|cc-zero','gsrnamespace':6,'gsrlimit':40}),('search',{'generator':'search','gsrsearch':query+' filetype:bitmap','gsrnamespace':6,'gsrlimit':30}),('category',{'generator':'categorymembers','gcmtitle':'Category:'+query[0].upper()+query[1:],'gcmtype':'file','gcmlimit':30})]:
        try:
            pages=commons(params)
            diagnostics.append({'provider':'commons','strategy':strategy,'query':query,'http_status':200,'results':len(pages)})
            yield from pages
        except (requests.RequestException,ValueError,TypeError) as e:
            limited('commons',e)
            if 'commons' in offline_providers:
                return
            diagnostics.append({'provider':'commons','strategy':strategy,'query':query,'error':type(e).__name__,'http_status':getattr(getattr(e,'response',None),'status_code',None)})
def canonical_license(raw):
    """Allow only explicit CC BY / CC0 licenses, including localized deed URLs."""
    try:
        u=urlsplit(raw.strip())
        if u.scheme not in ('http','https') or u.netloc.lower() not in ('creativecommons.org','www.creativecommons.org'):
            return None
        match=re.fullmatch(r'/(licenses/by/(?:1\.0|2\.0|2\.5|3\.0|4\.0)|publicdomain/zero/1\.0)(?:/(?:deed(?:\.[a-zA-Z0-9_-]+)?|legalcode(?:\.[a-zA-Z0-9_-]+)?))?/?',u.path)
        return 'https://creativecommons.org/'+match.group(1)+'/' if match else None
    except (ValueError,AttributeError):
        return None

def trusted_https(raw,host):
    try:
        u=urlsplit(raw)
        if u.scheme in ('http','https') and u.netloc.lower()==host and u.path.startswith('/'):
            return u._replace(scheme='https').geturl()
    except (ValueError,TypeError):
        pass
    return None

def inspect_metadata(page):
    info=(page.get('imageinfo') or [{}])[0]; m=info.get('extmetadata',{})
    def val(k): return str(m.get(k,{}).get('value',''))
    license=canonical_license(val('LicenseUrl'))
    if not license: return None, 'license_not_allowed_or_missing'
    if val('Restrictions').strip() or val('NonFree').lower()=='true': return None, 'rights_restriction'
    label=val('LicenseShortName').upper().strip()
    if label and (('publicdomain' in license and not label.startswith('CC0')) or
                  ('/by/' in license and not re.fullmatch(r'CC BY(?: [0-9]\.[0-9])?', label))):
        return None, 'conflicting_license'
    if label.startswith('CC BY ') and not license.endswith('/'+label.split()[-1]+'/'):
        return None, 'conflicting_version'
    author=BeautifulSoup(val('Artist'),'html.parser').get_text(' ',strip=True)
    source=trusted_https(info.get('descriptionurl',''),'commons.wikimedia.org')
    url=trusted_https(info.get('thumburl',''),'upload.wikimedia.org') or trusted_https(info.get('url',''),'upload.wikimedia.org')
    if not author: return None, 'missing_author'
    if not source: return None, 'invalid_source_host'
    if not url: return None, 'invalid_image_host'
    if info.get('mime') not in ('image/jpeg','image/png','image/webp'): return None, 'unsupported_mime'
    if info.get('width',0)<700: return None, 'width_below_700'
    return dict(title=page.get('title','').removeprefix('File:'),author=author,license=license,source=source,url=url,description=BeautifulSoup(val('ImageDescription'),'html.parser').get_text(' ',strip=True)[:500], attribution=BeautifulSoup(val('Attribution'),'html.parser').get_text(' ',strip=True), credit=BeautifulSoup(val('Credit'),'html.parser').get_text(' ',strip=True)), None
def metadata(page):
    return inspect_metadata(page)[0]
def relevant(query,m):
    words=lambda s:set(re.findall(r'[a-z]{4,}',s.lower()))-{'with','from','that','this','your','photo','image','file','about','into','using','small','make','start','routine','guide','beginner'}
    q=words(query); found=words(m['title']+' '+m['description']); return bool(q) and len(q & found)>=min(2,len(q))
def download(m):
    if m['url'] in prechecked:
        return prechecked[m['url']]
    with get(m['url'],stream=True,allow_redirects=False) as r:
        if r.status_code!=200: raise ValueError('unexpected redirect')
        buf=bytearray()
        for chunk in r.iter_content(65536):
            buf.extend(chunk)
            if len(buf)>12_000_000: raise ValueError('image too large')
    with Image.open(io.BytesIO(buf)) as im:
        if im.width*im.height>40_000_000: raise ValueError('pixel limit')
        im=ImageOps.exif_transpose(im).convert('RGB'); im.thumbnail((1200,1200)); out=io.BytesIO(); im.save(out,'WEBP',quality=83); return out.getvalue()
def store(data,mode):
    name=hashlib.sha256(data).hexdigest()[:24]+'.webp'; os.makedirs('output',exist_ok=True); open('output/'+name,'wb').write(data)
    if mode=='preview': return name
    repo=os.getenv('IMAGE_REPO','future-in-60/better-life-images'); path='articles/'+name
    headers={'Authorization':'Bearer '+os.environ['IMAGE_REPO_TOKEN'],'Accept':'application/vnd.github+json'}
    api=f'https://api.github.com/repos/{repo}/contents/{path}'; r=requests.get(api,headers=headers,timeout=30)
    if r.status_code==404: r=requests.put(api,headers=headers,json={'message':'Add licensed editorial photo','content':base64.b64encode(data).decode()},timeout=30)
    r.raise_for_status(); return f'https://raw.githubusercontent.com/{repo}/HEAD/{path}'
def search_queries(title, heading=''):
    stop={'how','can','a','the','to','and','of','for','in','your','with','what','is','are','best','ways','old','at','home','organize','preserve','organizing','preserving','safe','safely','choose','using','use','keep','store','protect','handling','handle'}
    def compact(text):
        return ' '.join(w for w in re.findall(r'[a-zA-Z]+',text.lower()) if w not in stop)[:100]
    topic=compact(title)
    section=compact(heading)
    options=[topic, ' '.join(topic.split()[-3:]), section if 2<=len(section.split())<=5 else '']
    if re.search(r'emergency|disaster',title,re.I) and re.search(r'kit|suppl',title,re.I): options=['emergency preparedness kit','disaster supplies','first aid kit','emergency food storage','emergency backpack']+options
    if re.search(r'photograph|photo album',title,re.I): options=['family photographs','photograph album','archival photograph storage']+options 
    return list(dict.fromkeys(q for q in options if q and 2<=len(q.split())<=7))[:6]

def priority_phrases(plans,title):
    """Prefer article-specific scenes over single-word catalogue searches."""
    def terms(s):
        return {w.rstrip('s') for w in re.findall('[a-z]{4,}',s.lower())} - {
            'when','where','about','should','from','with','your','what','their','without'}
    context=terms(title)
    def rank(pair):
        words=terms(pair[0])
        return (len(words & context),len(words)>=2)
    return sorted(plans,key=rank,reverse=True)


def add_photos(body,title,mode,planner=None,verifier=None,retained=(),excluded=(),extra=(),on_approved=None):
    soup=BeautifulSoup(body,'html.parser'); targets=[None]+soup.find_all('h2')[:5]
    used=set(); seen=set(); records=[]; errors=[]; searches=[]; rejected=[]; queried=set()
    plans=[]
    from ready815 import RESERVED,UNREVIEWED,DENIED,final_batch
    early=RESERVED+UNREVIEWED if RESERVED and staged and not retained and mode=='preview' and verifier else []
    if planner and not early:
        try:
            proposed=planner(title,[t.get_text(' ',strip=True) for t in targets[1:]])
            for item in proposed[:12]:
                q=item.get('query',''); section=item.get('section',0)
                if isinstance(q,str) and re.fullmatch(r'[A-Za-z][A-Za-z -]{2,50}',q) and 1<=len(q.split())<=3 and type(section) is int and 0<=section<len(targets): plans.append((q.lower(),section))
        except (QuotaStop,ServicePaused):
            raise
        except Exception as e: errors.append({'stage':'query_plan','error':type(e).__name__})
    specific=list(plans)
    # Broad Commons collection terms complement specific model phrases.
    subjects = []
    if re.search(r'\b(seedlings?|seeds?|sowing|germination)\b',title,re.I):
        subjects = ['seedlings','tomato seedlings','seedling','germination','seed trays','sprouting','seedling tray','seed starting']
    elif re.search(r'\b(garden|gardening|vegetables?)\b',title,re.I):
        subjects = ['vegetable garden','raised beds','vegetable gardening','vegetable patch','kitchen garden','garden beds']
        if 'container' in title.lower():
            subjects = ['container garden','potted tomatoes','balcony garden','tomato plant','flower pots'] + subjects
    elif re.search(r'compost',title,re.I):
        subjects = ['compost','compost bin','compost pile','composting','compost heap']
    for pattern, terms in [
        (r'hurricane|storm surge', ['hurricane shutters','storm surge','hurricane evacuation','hurricane damage','hurricane preparedness','hurricane shelter','evacuation route','tropical storm','storm clouds']),
        (r'water use|water saving|leaks|water waste', ['dripping faucet','kitchen tap','water meter','shower head','faucet aerator','kitchen sink','water tap','leaking tap','bathroom sink']),
        (r'lightning|thunderstorm', ['lightning','thunderstorm','lightning bolt','storm clouds','thundercloud','lightning strike']),
        (r'loneliness|social support|social isolation|social connections', [
            'friends talking','support group','friends walking','people talking','friends together',
            'conversation','friends laughing','people chatting','group discussion','talking together',
            'friendship','counseling','friends coffee','community meeting','listening','talking']),
        (r'friend|conversation|relationship|boundaries|disagreement', ['friends talking','conversation','people talking','friends laughing','couple talking','friends walking','friends together','couple sitting','people chatting','friends coffee','talking','friendship','couple walking','discussion','conversation park']),
        (r'goal|habit|focused work|workday|priority|prioritiz', ['weekly planner','notebook','writing','journal writing','calendar','desk','handwriting','office desk','open notebook','writing notes','time management']),
        (r'flood', ['flooded road','flood warning','road closed flood','floodwaters','sandbags','flooded street','flash flood','river flooding','flood damage','flood barrier']),
        (r'walking|walking habit', ['walking path','walking group','walking trail','walking shoes','park walking','pedestrians','walking outdoors','walking exercise']),
        (r'stress|coping|mental health|friendship|support.*friend', ['friends talking','conversation','friends walking','counseling','people talking','listening','support group','talking together']),
        (r'snow|winter storm', ['snowplow','snow covered road','snow removal','winter driving','snow shovel','snowstorm','snow tires']),

        (r"calendar|weekly schedule|time management|student", ["weekly planner","calendar","notebook","student writing","planner","student desk","study desk","university library"]),
        (r'wildlife|backyard habitat', ['bird bath','birdhouse','nest box','garden pond','butterfly flower','backyard birds','wildflower meadow']),
        (r'refrigerat|power outage|freezer', ['refrigerator','freezer','fridge','frozen food','ice cubes','ice chest','food storage']),
        (r'extreme heat|keep cool|heat wave', ['air conditioner','electric fan','drinking water','window blinds','sunshade','cooling center']),

        (r'pollinator|butterfl|\bbees?\b', ['bumblebee','butterfly flower','pollinator garden','honey bee','monarch butterfly','wildflowers','bee flower']),
        (r'backyard bird|bird feed|attract.*bird', ['bird feeder','bird feeding','bird bath','bird seed','backyard birds','birdfeeders']),
        (r'stud(y|ying)|exam\b', ['studying','students studying','library','notebook','flashcards','textbooks','student writing']),
        (r'child|toddler|parent', ['mother reading','father reading','reading together','mother playing','father playing','family playing','mother child','father child','parent child','mother daughter','father daughter','reading children','family reading','parents children','father son','mother son']),
        (r'emergency|disaster', ['first aid kit','bottled water','water bottles','flashlight','emergency kit','emergency supplies','water container','emergency radio','water storage','portable radio'] if 'kit' in title.lower() or 'water' in title.lower() else ['family meeting','mobile phone','text messaging','family talking','emergency phone','smartphone','cell phone','evacuation sign','meeting point','evacuation route','family phone','emergency planning','phone call']),
        (r'smoke alarm|fire safety', ['smoke detector','smoke alarm','cooking','kitchen stove','stovetop']),
    ]:
        if re.search(pattern,title,re.I):
            subjects=terms
            break
    from ready815 import family_dialogue
    if family_dialogue(title):
        subjects=['parent teenager','mother daughter talking','father son talking','family conversation']
    plans = [(q, i%len(targets)) for i,q in enumerate(subjects)] + plans
    plans += [(q,0) for q in search_queries(title)]
    if re.search(r'sleep|bedtime',title,re.I): plans = [(q,0) for q in ['alarm clock','bedroom','bedside lamp','bedroom curtains','sleeping']]+plans
    for i,t in enumerate(targets[1:],1):
        plans += [(q,i) for q in search_queries(title,t.get_text(' ',strip=True))]
    plans = [(q,i) for q,i in plans if 1<=len(q.split())<=3 and not re.search(r"\b(lives|overhauling|optimizing|aligning|habits)\b",q)]
    plans += [(q.split()[-1],i) for q,i in plans if len(q.split())>1]
    plans=[(q,i%len(targets)) for i,q in enumerate(list(extra)+[q for q,_ in staged])]+plans
    if early:
        from continuity821 import alternatives
        phrases=alternatives(title,[dict(excerpt=p.get_text(' ',strip=True)) for p in soup.select('p,h2')],set(),[])
        specific.extend((q,i%len(targets)) for i,q in enumerate(phrases))
    if staged and not retained:
        # Ensure concrete subjects identified from the body reach the search
        # even when high-traffic title keywords fill the first result pages.
        plans=specific[:6]+priority_phrases(plans,title)+specific[6:]
    occupied=set()
    visual_checks=0
    batch=getattr(verifier,'batch',None)
    pending=[]
    from continuity821 import sketch,near
    samples=[]
    fingerprints=set()
    service_failed=False

    def flush(restoring=False):
        nonlocal visual_checks, service_failed
        if not pending:
            return
        visual_checks+=len(pending) if verifier and not restoring else 0
        inputs=[(data,query) for data,query,*_ in pending]
        try:
            if restoring:
                approved=set(range(len(pending)))
            elif batch:
                approved=batch(inputs,title)
            else:
                approved={i for i,(data,q) in enumerate(inputs) if not verifier or verifier(data,title,q) is True}
        except (QuotaStop,ServicePaused):
            raise
        except Exception as e:
            service_failed=getattr(e,'code',None) in (401,403,429,500,502,503,504)
            errors.append({'stage':'visual_review','error':type(e).__name__,'code':getattr(e,'code',None)})
            approved=set()
        for i,(data,query,section,m,digest,key) in enumerate(pending):
            if len(records)>=3:
                break
            if i not in approved:
                rejected.append(dict(query=query,title=m['title'],reason='visual_review_rejected'))
                continue
            try:
                src=store(data,mode)
            except (requests.RequestException,ValueError,OSError,KeyError) as e:
                errors.append(dict(stage='store',error=type(e).__name__))
                continue
            used.update((m['source'],digest,key)); m['src']=src; m['query']=query; m['sha256']=digest; m['visual_approved']=bool(verifier)
            slot=section if section not in occupied else next((i for i in range(len(targets)) if i not in occupied),0)
            occupied.add(slot); target=targets[slot]; m['section']=target.get_text(' ',strip=True) if target else 'intro'; records.append(m)
            fig=soup.new_tag('figure'); img=soup.new_tag('img',src=src,alt=m['title'].rsplit('.',1)[0],style='max-width:100%;height:auto',decoding='async'); img['loading']='lazy' if target else 'eager'; fig.append(img)
            cap=soup.new_tag('figcaption'); a=soup.new_tag('a',href=m['source']); a.string=m['title']; cap.append(a); cap.append(' — '+(m['attribution'] or m['author'])+' · '); a=soup.new_tag('a',href=m['license']); a.string='License'; cap.append(a); cap.append(' · Resized and converted to WebP.'); fig.append(cap)
            if target: target.insert_after(fig)
            else: soup.insert(0,fig)
        if on_approved and records and not restoring:
            on_approved(records)
        pending.clear()

    if early:
        fingerprints.update(DENIED)
        batch=final_batch
        for query,page,expected in early[:6]:
            m=metadata(page)
            if not m or not relevant(query,m):
                continue
            data=download(m)
            if hashlib.sha256(data).hexdigest()!=expected or expected in fingerprints or m['source'] in fingerprints:
                continue
            sample=sketch(data)
            if near(sample,samples):
                rejected.append(dict(query=query,title=m['title'],reason='similar_image'))
                continue
            samples.append(sample)
            fingerprints.update((expected,m['source']))
            pending.append((data,query,len(pending)%len(targets),m,expected,page.get('pageid') or m['source']))
        flush()
    if retained:
        if mode!='preview' or len(retained)>3 or not verifier:
            raise ValueError('Invalid photo restore')
        for data,m in retained:
            digest=hashlib.sha256(data).hexdigest()
            if m.get('visual_approved') is not True or m['sha256']!=digest or digest in fingerprints or m['source'] in fingerprints:
                raise ValueError('Invalid retained file')
            fingerprints.update((digest,m['source']))
            slot=next((i for i,h in enumerate(targets) if h and h.get_text(' ',strip=True)==m['section']),0)
            pending.append((data,m['query'],slot,dict(m),digest,m['source']))
        flush(True)
    excluded=set(excluded)
    for query,section in plans:
        if service_failed or len(records)>=3 or len(queried)>=20 or visual_checks>=(42 if retained else (36 if records else 24)):
            break
        if query in queried:
            continue
        queried.add(query)
        before=len(pending)
        try:
            for page in candidates(query,searches):
                name=page.get('title','')
                key=page.get('pageid') or name.casefold()
                if name in excluded or name.removeprefix('File:') in excluded or (key,query) in seen or key in used:
                    continue
                seen.add((key,query))
                m,reason=inspect_metadata(page)
                if not reason and not relevant(query,m):
                    reason='keyword_relevance'
                if reason:
                    rejected.append(dict(query=query,title=name,reason=reason))
                    continue
                try:
                    data=download(m)
                except (requests.RequestException,ValueError,OSError,KeyError) as e:
                    errors.append(dict(query=query,stage='download',error=type(e).__name__))
                    continue
                digest=hashlib.sha256(data).hexdigest()
                if digest in fingerprints or m['source'] in fingerprints:
                    rejected.append(dict(query=query,title=name,reason='duplicate_content'))
                    continue
                sample=sketch(data) if batch else None
                if sample and near(sample,samples):
                    rejected.append(dict(query=query,title=name,reason='similar_image'))
                    continue
                if sample:
                    samples.append(sample)
                fingerprints.update((digest,m['source']))
                check=getattr(verifier,'cached_rejection',None)
                if check and check(data,query,title) is True:
                    rejected.append(dict(query=query,title=name,reason='cached_visual_rejection'))
                    continue
                pending.append((data,query,section,m,digest,key))
                if not batch or len(pending)>=6:
                    flush()
                    break
                if len(pending)-before>=(3 if any(phrase==query for phrase,_ in staged) else 2):
                    break
        except (requests.RequestException,ValueError,OSError,KeyError,TypeError) as e:
            errors.append(dict(query=query,stage='search',error=type(e).__name__))
    flush()
    os.makedirs('output',exist_ok=True)
    with open('output/photo-diagnostics.json','w') as f: json.dump({'photos':records,'errors':errors,'searches':searches,'rejected':rejected,'rejection_counts':dict(Counter(x['reason'] for x in rejected)),'visual_calls':getattr(batch,'calls',visual_checks),'visual_checks':visual_checks,'visual_review_enabled':bool(verifier),'unique_candidates':len({key for key,query in seen}),'unique_queries':len(queried),'manual_rights_review_required':True},f,indent=2,ensure_ascii=False)
    return str(soup),len(records)
