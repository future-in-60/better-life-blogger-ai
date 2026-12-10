import os, datetime, requests
from urllib.parse import quote

def collect(headers):
    out={}; end=datetime.date.today()-datetime.timedelta(days=3); start=end-datetime.timedelta(days=27)
    site=os.getenv('SEARCH_CONSOLE_SITE'); prop=os.getenv('GA4_PROPERTY_ID')
    if site:
        try:
            r=requests.post('https://www.googleapis.com/webmasters/v3/sites/'+quote(site,safe='')+'/searchAnalytics/query',headers=headers,json={'startDate':str(start),'endDate':str(end),'dimensions':['query'],'rowLimit':15},timeout=20); r.raise_for_status(); out['queries']=r.json().get('rows',[])
        except requests.RequestException as e: out['search_console_status']=str(e.response.status_code) if e.response is not None else 'unavailable'
    if prop and prop.isdigit():
        try:
            r=requests.post(f'https://analyticsdata.googleapis.com/v1beta/properties/{prop}:runReport',headers=headers,json={'dateRanges':[{'startDate':'28daysAgo','endDate':'yesterday'}],'dimensions':[{'name':'pagePath'}],'metrics':[{'name':'screenPageViews'}],'limit':15},timeout=20); r.raise_for_status(); out['analytics']=r.json().get('rows',[])
        except requests.RequestException as e: out['analytics_status']=str(e.response.status_code) if e.response is not None else 'unavailable'
    return out

def references(category):
    candidates={'Relationships':[('Greater Good Science Center','https://greatergood.berkeley.edu/')],'Personal Growth':[('American Psychological Association','https://www.apa.org/topics')],'Hobbies':[('Smithsonian Learning Lab','https://learninglab.si.edu/')],'Lifestyle':[('MyPlate','https://www.myplate.gov/')]}
    found=[]
    for label,url in candidates.get(category,[]):
        try:
            r=requests.get(url,timeout=12,stream=True); ok=r.ok; r.close()
            if ok: found.append((label,url))
        except requests.RequestException: pass
    return found
