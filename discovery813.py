"""One bounded public search per AUTO run for a depleted curated question."""
import json
import time
from pathlib import Path
import budget82
import research
from source_first import institution

ROOT=Path('checkpoint/discovery813')


def replenish(item,counts,session):
    from feasibility85 import screen
    from targeted884 import potential
    if not item.get('curated'):
        return counts
    q=item['question']
    path=ROOT/(budget82.identity(q)+'.json')
    live=item['live85']
    old=json.loads(path.read_text()) if path.exists() else {}
    if old and old.get('question')!=q:
        return counts
    log=[]
    if 0<=time.time()-old.get('at',0)<86400:
        urls=old['urls']
    elif (session.get('searched') or counts['possible'] or counts.get('pending')
          or counts.get('slots',0)<2 or not counts['verified']):
        return counts
    else:
        session['searched']=True
        # Only public catalogue questions reach web discovery, never briefs or drafts.
        found=research.diverse(research.web_discover(q,log))
        existing=set(item.get('urls',[])) | set(live)
        known=set(counts.get('verified_by_org',{}))
        fresh=[u for u in found if u not in existing and research.allowed(u)]
        urls=sorted(fresh,key=lambda u:institution(u) in known)[:4]
        budget82.atomic(path,dict(question=q,at=time.time(),urls=urls))
    pages={}
    for u in urls[:4]:
        if u not in live and research.allowed(u):
            if u not in session:
                session[u]=research.fetch(u,log)
            pages[u]=session[u]
    if not pages:
        return counts
    screened,_=screen(item,{**live,**pages})
    # Never drop the original pages from which cached evidence was restored.
    added={u:p for u,p in screened.items() if u not in live}
    if not added:
        return counts
    expanded={**live,**added}
    updated=potential(q,expanded)
    item['live85']=expanded
    return dict(updated,additional_pages=len(added))
