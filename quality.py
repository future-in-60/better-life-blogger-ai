import re,json
from pathlib import Path
from difflib import SequenceMatcher
from bs4 import BeautifulSoup

def similar(a,b):
    def tokens(s):
        return {w.rstrip('s') for w in re.findall(r'[a-z]{4,}',str(s).lower()) if w not in {'what','when','where','with','from','your','family','guide','beginner','beginners'}}
    x,y=tokens(a),tokens(b)
    return SequenceMatcher(None,str(a).lower(),str(b).lower()).ratio()>.72 or bool(x and y and len(x&y)/len(x|y)>=.55)

def history():
    p=Path('checkpoint/topics.json')
    return json.loads(p.read_text()) if p.exists() else []

def remember(question,category,title=None):
    rows=history(); rows.append({'title':title or question,'question':question,'category':category}); p=Path('checkpoint/topics.json'); p.parent.mkdir(exist_ok=True); p.write_text(json.dumps(rows[-500:],indent=2))

def audit(body,evidence_log):
    soup=BeautifulSoup(body,'html.parser'); words=len(re.findall(r"\b[\w'-]+\b",soup.get_text(' ',strip=True)))
    issues=[]
    if words>1200: issues.append('Article above 1200 words')
    if words<800: issues.append('Article below 800 words; expand only with supported useful material')
    if len(soup.find_all('h2'))<3: issues.append('At least three useful sections required')
    from urllib.parse import urlsplit
    if len({'.'.join((urlsplit(e['url']).hostname or '').split('.')[-2:]) for e in evidence_log})<3: issues.append('At least three distinct cited institutions required')
    return {'words':words,'target':[800,1200],'blockers':issues}
