"""One explicitly requested draft after inspection. Never upload public assets."""
import base64
import json
import os
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from audit88 import receipt


def payload(root,category):
    meta=json.loads((root/'delivery.json').read_text())
    article=BeautifulSoup((root/'article.html').read_text(),'html.parser').article
    if article.h1.get_text()!=meta['title'] or meta['category']!=category:
        raise ValueError('Draft metadata mismatch')
    article.h1.decompose()
    images=article.find_all('img')
    if len(images)!=3:
        raise ValueError('Incomplete images')
    for image in images:
        if not re.fullmatch('[a-f0-9]{24}[.]webp',image['src']):
            raise ValueError('Invalid local image')
        image['src']='data:image/webp;base64,'+base64.b64encode((root/image['src']).read_bytes()).decode()
    return dict(title=meta['title'],labels=[category],content=article.decode_contents())


def save(root,approval):
    verified=receipt(root,approval)
    category=os.environ['NEW_CATEGORY']
    if verified['kind']!='new' or verified['category']!=category or os.getenv('GITHUB_RUN_ATTEMPT')!='1':
        raise ValueError('Expected first attempt, new approved category')
    from main import BASE,google_token
    post=payload(root,category)
    headers={'Authorization':'Bearer '+google_token()}
    def call(method,path='',**kw):
        response=requests.request(method,BASE+'/posts'+path,headers=headers,timeout=45,
                                  allow_redirects=False,**kw)
        if response.status_code not in (200,201):
            raise ValueError('Blogger HTTP '+str(response.status_code))
        return response.json()
    created=call('POST',params={'isDraft':'true'},json=post)
    if not str(created.get('id','')).isdigit():
        raise ValueError('No draft receipt')
    stored=call('GET','/'+str(created['id']),params={'view':'ADMIN'})
    if stored.get('status')!='DRAFT' or stored.get('title')!=post['title'] or stored.get('content')!=post['content']:
        raise ValueError('Draft not verified; check manually before any repeat')
    print('::notice::{"blogger_draft_verified":true}')


if __name__=='__main__':
    try:
        save(Path('exported'),Path('verdict/approval.json'))
    except Exception as exc:
        reason=str(exc) if type(exc) is ValueError and str(exc).startswith('Blogger HTTP ') else type(exc).__name__
        raise SystemExit('Private draft unconfirmed: '+reason) from None
