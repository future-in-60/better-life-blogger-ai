"""Bounded photo discovery; Commons is the authoritative license source."""
import re, os, io, json, hashlib, base64, requests
from urllib.parse import urlsplit, unquote
from bs4 import BeautifulSoup
from PIL import Image, ImageOps
UA='BetterLifeJournal/5.5 (https://betterlifejournaldaily.blogspot.com; wpffl95456@gmail.com)'
API='https://commons.wikimedia.org/w/api.php'
def get(url, **kw):
    r=requests.get(url,headers={'User-Agent':UA},timeout=18,**kw); r.raise_for_status(); return r

def commons(params):
    return get(API,params={'action':'query','format':'json','formatversion':2,'prop':'imageinfo','iiprop':'url|extmetadata|mime|size','iiurlwidth':1200,**params}).json().get('query',{}).get('pages',[])
def candidates(query):
    try:
        rows=get('https://api.openverse.org/v1/images/',params={'q':query,'source':'wikimedia','license':'by,cc0','category':'photograph','page_size':8,'mature':'false'}).json().get('results',[])
        titles=[]
        for row in rows:
            u=urlsplit(row.get('foreign_landing_url') or '')
            if u.hostname=='commons.wikimedia.org' and u.path.startswith('/wiki/File:'): titles.append(unquote(u.path[6:]))
        if titles: yield from commons({'titles':'|'.join(titles)})
    except (requests.RequestException,ValueError,TypeError): pass
    yield from commons({'generator':'search','gsrsearch':query+' filetype:bitmap','gsrnamespace':6,'gsrlimit':10})
def metadata(page):
    info=(page.get('imageinfo') or [{}])[0]; m=info.get('extmetadata',{})
    def val(k): return str(m.get(k,{}).get('value',''))
    license=val('LicenseUrl').replace('http://','https://').rstrip('/')+'/'
    if not re.fullmatch(r'https://creativecommons\.org/(?:licenses/by/(?:2\.0|2\.5|3\.0|4\.0)|publicdomain/zero/1\.0)/',license): return None
    if val('Restrictions').strip() or val('NonFree').lower()=='true': return None
    author=BeautifulSoup(val('Artist'),'html.parser').get_text(' ',strip=True)
    source=info.get('descriptionurl',''); url=info.get('thumburl') or info.get('url','')
    if not author or urlsplit(source).hostname!='commons.wikimedia.org' or urlsplit(url).hostname!='upload.wikimedia.org' or not url.startswith('https://'): return None
    if info.get('mime')!='image/jpeg' or info.get('width',0)<700: return None
    return dict(title=page.get('title','').removeprefix('File:'),author=author,license=license,source=source,url=url,description=BeautifulSoup(val('ImageDescription'),'html.parser').get_text(' ',strip=True)[:500])
def relevant(query,m):
    words=lambda s:set(re.findall(r'[a-z]{4,}',s.lower()))-{'with','from','that','this','your','photo','image','file','about','into','using','small','make','start','routine','guide','beginner'}
    q=words(query); return bool(q & words(m['title']+' '+m['description']))
def download(m):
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
def add_photos(body,title,mode):
    soup=BeautifulSoup(body,'html.parser'); headings=soup.find_all('h2'); targets=[None]+headings[:4]; used=set(); records=[]; errors=[]
    for target in targets:
        if len(records)>=3: break
        query=(target.get_text(' ',strip=True) if target else title)[:160]
        try:
            for page in candidates(query):
                m=metadata(page)
                if not m or m['source'] in used or not relevant(query,m): continue
                try: data=download(m); digest=hashlib.sha256(data).hexdigest()
                except (requests.RequestException,ValueError,OSError): continue
                if digest in used: continue
                src=store(data,mode); used.update((m['source'],digest)); m['src']=src; m['query']=query; records.append(m)
                fig=soup.new_tag('figure'); img=soup.new_tag('img',src=src,alt=m['title'].rsplit('.',1)[0],style='max-width:100%;height:auto',decoding='async'); img['loading']='lazy' if target else 'eager'; fig.append(img)
                cap=soup.new_tag('figcaption'); a=soup.new_tag('a',href=m['source']); a.string=m['title']; cap.append(a); cap.append(' — '+m['author']+' · '); a=soup.new_tag('a',href=m['license']); a.string='License'; cap.append(a); cap.append(' · Resized and converted to WebP.'); fig.append(cap)
                if target: target.insert_after(fig)
                else: soup.insert(0,fig)
                break
        except (requests.RequestException,ValueError,OSError,KeyError) as e: errors.append({'query':query,'error':type(e).__name__})
    os.makedirs('output',exist_ok=True)
    with open('output/photo-diagnostics.json','w') as f: json.dump({'photos':records,'errors':errors,'manual_rights_review_required':True},f,indent=2,ensure_ascii=False)
    return str(soup),len(records)
