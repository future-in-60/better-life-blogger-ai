import concurrent.futures
import json
import requests
from bs4 import BeautifulSoup
import research

def fetch(u):
    p=research._fetch(u)
    return (len(research.units(p)), p[:65])

with concurrent.futures.ThreadPoolExecutor(5) as pool:
    for k,urls in json.load(open('candidates83.json')).items():
        print('::notice::'+k+json.dumps({i:v for i,v in enumerate(pool.map(fetch,urls)) if v[0]>=3}))
for page in ['pricing','rate-limits','models/gemini-3.1-flash-lite']:
    try:
        r=requests.get('https://ai.google.dev/gemini-api/docs/'+page,timeout=18)
        soup=BeautifulSoup(r.content,'html.parser')
        print('::notice::'+page+' '+str(r.status_code))
        for h in soup.select('h2,h3,tr'):
            if '3.1 flash-lite' in h.get_text(' ',strip=True).lower().replace('flash lite','flash-lite'):
                table=h.find_next('table') if h.name!='tr' else h
                if table: print('::notice::'+json.dumps(table.get_text(' ',strip=True)[:600]))
    except requests.RequestException:
        print('::notice::unavailable')
