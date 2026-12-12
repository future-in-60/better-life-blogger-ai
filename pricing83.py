"""Public pricing evidence only. Never call a model just to test its price."""
import re
import requests
from bs4 import BeautifulSoup

for slug in ['pricing','rate-limits','models/gemini-3.1-flash-lite']:
    try:
        response=requests.get('https://ai.google.dev/gemini-api/docs/'+slug+'?hl=en',timeout=20)
        soup=BeautifulSoup(response.content,'html.parser')
        text=' '.join(soup.get_text(' ',strip=True).split())
        hits=[m.start() for m in re.finditer(r'3\.1.{0,10}flash.{0,4}lite',text,re.I)]
        print('::notice::'+slug+' '+str(response.status_code)+' '+text[:100])
        for n in hits[:3]:
            print('::notice::'+text[n-12:n+500])
    except requests.RequestException as exc:
        print('::notice::'+type(exc).__name__)
