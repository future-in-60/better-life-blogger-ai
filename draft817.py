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
    selected=json.loads((root/'selection.json').read_text())
    if selected.get('automatic') is not True or selected.get('category')!=category:
        raise ValueError('AUTO selection mismatch')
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
    from queue87 import CATEGORIES
    requested=os.environ['NEW_CATEGORY']
    category=verified.get('category')
    if category not in CATEGORIES or requested not in ('Default',category):
        raise ValueError('Invalid or mismatched category')
    if verified['kind']!='new' or os.getenv('GITHUB_RUN_ATTEMPT')!='1':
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
    from budget82 import atomic
    digest=verified.get('verified_digest')
    journal=Path('checkpoint/delivery821')/(digest+'.json') if digest else None
    def mark(status, **fields):
        if journal:
            atomic(journal,dict(status=status,**fields))
            print('::notice::'+json.dumps(dict(draft_state=status)))
    if journal and journal.exists():
        saved=json.loads(journal.read_text())
        post_id=saved.get('post_id')
        if not isinstance(post_id,str) or not post_id.isdecimal():
            raise ValueError('Ambiguous prior POST, reconcile manually')
    else:
        mark('POST_UNCONFIRMED')
        created=call('POST',params={'isDraft':'true'},json=post)
        post_id=str(created.get('id',''))
        if not post_id.isdecimal():
            raise ValueError('No draft receipt')
    mark('VERIFY_DRAFT',post_id=post_id)
    try:
        stored=call('GET','/'+post_id,params={'view':'ADMIN'})
    except (requests.Timeout,requests.ConnectionError):
        # One read-only retry. Never repeat the insert after an ambiguous response.
        stored=call('GET','/'+post_id,params={'view':'ADMIN'})
    if stored.get('status')!='DRAFT' or stored.get('title')!=post['title'] or stored.get('content')!=post['content']:
        raise ValueError('Draft not verified; check manually before any repeat')
    mark('DRAFT_VERIFIED',post_id=post_id)
    print('::notice::{"blogger_draft_verified":true}')


if __name__=='__main__':
    try:
        save(Path('exported'),Path('verdict/approval.json'))
    except Exception as exc:
        reason=str(exc) if type(exc) is ValueError and str(exc).startswith('Blogger HTTP ') else type(exc).__name__
        raise SystemExit('Private draft unconfirmed: '+reason) from None
