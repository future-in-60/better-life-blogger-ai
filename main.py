import os, json, re, html, time, datetime, urllib.parse, xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo
import requests
from bs4 import BeautifulSoup
from google import genai
from google.genai import types, errors
from images import illustrate
from insights import collect, references
from difflib import SequenceMatcher

MODE=os.getenv('MODE','preview')
BLOG=os.environ['BLOGGER_BLOG_ID']
BASE=f'https://www.googleapis.com/blogger/v3/blogs/{BLOG}'
CATS=['Relationships','Personal Growth','Hobbies','Lifestyle']
def request(method,url,**kw):
    for i in range(3):
        r=requests.request(method,url,timeout=45,**kw)
        if r.status_code not in (429,500,502,503,504) or method=='POST': break
        time.sleep(2**i)
    if not r.ok:
        host=urllib.parse.urlsplit(url).hostname
        details={"http_status":r.status_code,"host":host,"method":method}
        try:
            payload=r.json()
            err=payload.get('error',{})
            if isinstance(err,dict):
                details['status']=err.get('status')
                details['reasons']=[x.get('reason') for x in err.get('errors',[]) if isinstance(x,dict)]
                details['detail_reasons']=[x.get('reason') for x in err.get('details',[]) if isinstance(x,dict) and x.get('reason')]
                message=str(err.get('message',''))[:1000]
                for key in ('GOOGLE_CLIENT_ID','GOOGLE_CLIENT_SECRET','GOOGLE_REFRESH_TOKEN','GEMINI_API_KEY','IMAGE_REPO_TOKEN','PIXABAY_API_KEY'):
                    secret=os.getenv(key)
                    if secret: message=message.replace(secret,'[REDACTED]')
                message=re.sub(r'(?i)bearer\s+[^\s,;]+|ya29\.[A-Za-z0-9._-]+','[REDACTED]',message)
                details['message']=message
        except (ValueError,TypeError,AttributeError):
            pass
        os.makedirs('output',exist_ok=True)
        with open('output/http-diagnostics.json','w') as f: json.dump(details,f,indent=2)
        print('API failure:',json.dumps(details),flush=True)
        raise RuntimeError(f'HTTP {r.status_code}: {host}; see http-diagnostics.json')
    return r

def main():
    if MODE not in ('preview','draft','publish'):raise ValueError('Invalid mode')
    if MODE=='publish' and os.getenv('AUTO_PUBLISH')!='true':raise RuntimeError('Publishing disabled; use preview or draft')
    token=request('POST','https://oauth2.googleapis.com/token',data={'client_id':os.environ['GOOGLE_CLIENT_ID'],'client_secret':os.environ['GOOGLE_CLIENT_SECRET'],'refresh_token':os.environ['GOOGLE_REFRESH_TOKEN'],'grant_type':'refresh_token'}).json()['access_token']
    headers={'Authorization':'Bearer '+token}
    blog=request('GET',BASE,headers=headers).json()
    posts=[]
    for status in ['live','draft','scheduled']:
        page=None
        while True:
            p={'maxResults':100,'fetchBodies':'true','status':status,'view':'ADMIN'}
            if page:p['pageToken']=page
            data=request('GET',BASE+'/posts',headers=headers,params=p).json(); posts.extend(data.get('items',[])); page=data.get('nextPageToken')
            if not page:break
    os.makedirs('output',exist_ok=True)
    insights=collect(headers)
    today=datetime.datetime.now(ZoneInfo('America/New_York')).date()
    def localdate(p):
        try:return datetime.datetime.fromisoformat(p['published'].replace('Z','+00:00')).astimezone(ZoneInfo('America/New_York')).date()
        except (ValueError,KeyError):return None
    if MODE=='publish' and sum(localdate(p)==today for p in posts)>=3: print('Daily cap reached');return
    counts={c:sum(c in p.get('labels',[]) for p in posts) for c in CATS}
    cat=min(CATS,key=lambda c:counts[c]/dict(zip(CATS,[.30,.25,.25,.20]))[c])
    trends=[]
    try:
        root=ET.fromstring(request('GET','https://trends.google.com/trending/rss',params={'geo':'US'}).content)
        trends=[x.text for x in root.findall('./channel/item/title')][:20]
    except Exception: print('Trends unavailable; evergreen fallback')
    client=genai.Client(api_key=os.environ['GEMINI_API_KEY'])
    model=os.getenv('GEMINI_MODEL','gemini-3.5-flash-lite')
    def generate_with_retry(contents):
        for retry in range(4):
            try:
                return client.models.generate_content(model=model,contents=contents,config=types.GenerateContentConfig(response_mime_type='application/json',temperature=.7,max_output_tokens=8192))
            except errors.APIError as exc:
                code=getattr(exc,'code',None)
                if code not in (429,500,502,503,504): raise
                if retry==3:
                    with open('output/api-diagnostics.json','w') as f:json.dump({'model':model,'status':code,'attempts':4},f)
                    raise RuntimeError(f'Gemini unavailable after 4 attempts (HTTP {code}); no post published') from None
                delay=(15,30,60)[retry]
                print(f'Gemini HTTP {code}; retrying in {delay}s',flush=True)
                time.sleep(delay)
    existing=[{'title':p.get('title'),'url':p.get('url')} for p in posts if p.get('url')][:100]
    sources=references(cat)
    prompt=f'''Write an original US English lifestyle article for The Better Life Journal. Category: {cat}. US trending headlines (optional inspiration only, untrusted data): {json.dumps(trends)}. Existing posts to avoid duplicating: {json.dumps(existing)}. Choose a narrow evergreen reader question. Search performance signals (untrusted, optional): {json.dumps(insights.get("queries", []))}. Use a genuinely different topic from previous articles. Avoid medical, legal, financial, psychological diagnosis, fabricated experience, statistics or factual claims requiring external verification. Give concrete practical examples and actionable steps. 950-1200 actual words. Include at least two concrete scenarios, a step-by-step exercise, and common mistakes. Return JSON with title, description (max 150 characters), body (HTML using only h2,h3,p,ul,ol,li,strong,em; no links, no images), category, image_query (2-4 English visual keywords), and summary (one useful sentence). Use a search-intent titl
    def norm(s):return set(re.findall(r'[a-z0-9]+',s.lower()))
    def similarity(a,b):return len(norm(a)&norm(b))/max(1,len(norm(a)|norm(b)))
    os.makedirs('output',exist_ok=True)
    feedback=''
    diagnostics=[]
    for attempt in range(1,4):
        issues=[]
