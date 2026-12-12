"""Recover immutable editorial artifacts without restoring an obsolete API ledger."""
from pathlib import Path
import json, html, hashlib, re
import budget82, resume82
from quality import history,remember
from photo_test import visual_verify
from photos import add_photos,canonical_license,trusted_https
from verify_preview import verify

RUNS={'flood':'48989777550','lightning':'48990696959'}
EXTRA={
'flood':['flooded street','flooded highway','street flooding','flooded cars','flooded house','river flood','flooding','flood sign','flood evacuation','flood road','flooded bridge','flood water','flood rescue','flash flooding','sandbag wall'],
'lightning':['lightning storm','cloud lightning','lightning sky','lightning night','thunderstorms','lightning strikes','lightning discharge','thunderclouds','lightning bolts','lightning clouds','cloud ground lightning','storm lightning','thunderhead','cumulonimbus clouds','night thunderstorm']}


def retained(root,photos):
    for m in photos:
        name=m['src']
        if not (re.fullmatch('[a-f0-9]{24}\\.webp',name) and m.get('visual_approved') is True
                and m['author'] and canonical_license(m['license'])==m['license']
                and trusted_https(m['source'],'commons.wikimedia.org')):
            raise ValueError('Invalid original rights record')
        data=(root/name).read_bytes()
        digest=hashlib.sha256(data).hexdigest()
        if digest!=m['sha256'] or name!=digest[:24]+'.webp':
            raise ValueError('Original image changed')
        yield data,m


def restore(topic):
    root=Path('previous')
    out=Path('output')
    def read(key):
        return json.loads((root/(key+'.json')).read_text())
    def write(key,value):
        budget82.atomic(out/(key+'.json'),value)
    article=read('write')
    selection=read('selection')
    question=selection['question']
    rows=history()
    if str(read('run-info')['run_id'])!=RUNS[topic] or selection['guide']!=topic or any(p.get('question')==question for p in rows):
        raise ValueError('Unexpected or completed recovery')
    files=[resume82.FILE,*Path('checkpoint/held').glob('*/pending-auto.json')]
    matches=[(p,json.loads(p.read_text())) for p in files if p.exists()]
    path,state=next((p,s) for p,s in matches if s['question']==question and s['stage']=='photos')
    if (state['draft']['body']!=article['body'] or state['draft']['evidence_log']!=article['evidence_log']
            or state['review']!=read('review') or state['review']['status']!='READY FOR REVIEW'
            or state['review'].get('rejected') or state['review']['blockers']
            or state['sources']!=resume82.signature(read('evidence-checked'))):
        raise ValueError('Original checkpoint mismatch')
    diag=read('photo-diagnostics')
    originals=list(retained(root,diag['photos']))
    if len(originals)!=2:
        raise ValueError('Expected two previous approvals')
    for key in ['selection','evidence-checked','quality','review','research-diagnostics','write']:
        write(key,read(key))
    write('start',dict(pending=question,stage='photos',history=[p['question'] for p in rows if 'question' in p]))
    write('resumed',dict(stage='photos',run=RUNS[topic],preserved=[m['sha256'] for _,m in originals]))
    print('::notice::Matched original checkpoint '+RUNS[topic]+' with two verified files')
    excluded=[r['title'] for r in diag['rejected'] if r.get('reason')=='visual_review_rejected']
    title=article['title']
    body,count=add_photos(article['body'],title,'preview',verifier=visual_verify,retained=originals,excluded=excluded,extra=EXTRA[topic])
    write('photo-status',dict(photos=count,retained=2))
    if count!=3:
        write('delivery',dict(status='HOLD',photos=count,blogger_write_attempted=False))
        return
    (out/'article.html').write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+html.escape(title)+'</title><meta name="description" content="'+html.escape(article['description'])+'"></head><body><article><h1>'+html.escape(title)+'</h1>'+body+'</article></body></html>')
    write('delivery',dict(status='PREVIEW READY',category=selection['category'],title=title,description=article['description'],photos=3,blogger_write_attempted=False,html='article.html',local_images=True))
    verify(out)
    remember(question,selection['category'],title)
    if path==resume82.FILE:
        path.rename(path.with_name('completed-'+topic+'.json'))
