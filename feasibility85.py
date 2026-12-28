"""Use live content and Commons licensing signals before spending model calls."""
import os
import re
import hashlib
import json
from pathlib import Path
from collections import Counter
from evidence_gate import eligible
from source_first import institution,collect
from research import units, allowed
from budget82 import atomic
import photos

def substantial(lines):
    return len(lines)>=4 and sum(len(x.split()) for x in lines)>=90


def screen(item,pages):
    stems=item.get('terms85') or [w for w in re.findall('[a-z]{5,}',item['question'].lower()) if w not in ('should','their','beginners','adults','households','during','before','after','without','about')]
    if str(item.get('guide','')).startswith('auto'):
        from engine8 import tokens
        stems=list(stems)+[w for w in tokens(item['question']) if len(w)>=5 and w not in
                           ('using','first','their','daily','steps','while','without','start','choose')]
    from precision822 import intent,score as passage_score
    dialogue=str(item.get('guide','')).startswith('auto') and intent(item['question'])[1]
    accepted={}
    seen=set()
    strength=Counter()
    for url,page in pages.items():
        if not allowed(url):
            continue
        lines=list(dict.fromkeys(x for x in units(page) if eligible(x)))
        retained=[]
        lease='_refill821' in item
        if (lease or os.getenv('RESEARCH_STOCK')=='true') and item.get('question'):
            from integrity8243 import retained_lines
            retained=retained_lines(item['question'],url,page)
        if not substantial(lines) and not retained:
            continue
        matches=[x for x in lines if any(re.search(r'\b'+re.escape(term),x.lower()) for term in stems)]
        if dialogue and len(matches)<2:
            from evidence818 import passages
            matches.extend(t for t in passages(page) if passage_score(item['question'],t)>=2)
        from relevance823 import direct, linked_guidance
        specific=direct(item,lines)
        if specific is None and os.getenv('RESEARCH_STOCK')=='true' and item.get('question'):
            specific=linked_guidance(item,lines)
        if specific is not None:
            # A newly stricter lead filter must not drop already audited pages.
            # Exact question, live page, model and expiry. restore() remains final.
            from sources81 import lookup
            _,texts=lookup(item['question'],url,page,os.getenv('GEMINI_MODEL','default'))
            retained=retained or [line for line in lines if line in texts]
            matches=specific+retained
        if lease and retained and specific is None:
            matches.extend(retained)
        fresh={re.sub(r'\W+',' ',x.lower()) for x in matches}-seen
        # One passage may close a verified institution gap. Do not give
        # the same preflight credit to a new topic or an unverified lead.
        closing=item.get('_closing_orgs')
        supplement=closing and institution(url) not in closing and specific
        if not fresh or (len(fresh)<2 and not retained and not supplement):
            continue
        seen.update(fresh)
        accepted[url]=page
        strength[institution(url)]+=len(fresh)
    score=sum(min(14,n) for n in strength.values())
    return accepted,dict(hosts=len(strength),potential=score,coverage=dict(strength))


def pictures(queries, *, actions=(), group=None):
    found={}
    alternatives=[w for q in queries for w in q.split() if len(w)>=5 and w.lower() not in
                  ('people','person','family','small','young','hands','using','activity','practice','equipment')]
    base=list(dict.fromkeys(list(queries)+alternatives))
    for q in list(dict.fromkeys(base+list(actions)))[:10]:
        fallback=q not in base
        if fallback and len(found)>=3:
            break
        before=len(found)
        excluded=Counter()
        results=0
        try:
            for p in photos.candidates(q):
                results+=1
                if group:
                    m,reason=photos.inspect_metadata(p)
                else:
                    m,reason=photos.metadata(p),None
                if not m:
                    excluded[reason or 'metadata']+=1
                elif not m['title'] or not photos.relevant(q,m):
                    excluded['relevance']+=1
                elif fallback and not photos.relevant(queries[0],m):
                    excluded['subject']+=1
                elif m['source'] in found:
                    excluded['duplicate']+=1
                else:
                    found[m['source']]=(q,p)
                if len(found)-before>=5:
                    break
        except (ValueError,TypeError,KeyError):
            excluded['invalid_result']+=1
        if group:
            from supply823 import trail
            from budget82 import identity
            trail('photo_probe',group=group,query_id=identity(q)[:16],
                  reason='action' if fallback else 'subject',results=results,
                  accepted=len(found)-before,excluded=dict(excluded))
        if len(found)>=15:
            break
    # Interleave subjects so one broad query cannot occupy all verified slots.
    grouped={}
    for q,p in found.values():
        grouped.setdefault(q,[]).append((q,p))
    return [group[i] for i in range(5) for group in grouped.values() if i<len(group)]


def refresh_shortfall(item,candidates):
    """Use only current Commons metadata. A saved URL is a search hint."""
    from urllib.parse import urlsplit,unquote
    if len(candidates)>=6 or not item.get('photo_sources') or 'commons' in photos.offline_providers:
        return candidates
    found={photos.metadata(p)['source']:(q,p) for q,p in candidates}
    titles=[]
    for source in item['photo_sources']:
        if source in found or not photos.trusted_https(source,'commons.wikimedia.org'):
            continue
        path=unquote(urlsplit(source).path)
        if path.startswith('/wiki/File:') and '|' not in path:
            titles.append(path[6:])
    if titles:
        try:
            for page in photos.commons({'titles':'|'.join(titles[:25])}):
                meta=photos.metadata(page)
                if not meta or not meta['title']:
                    if os.getenv('RESEARCH_STOCK')=='true':
                        from supply823 import trail
                        trail('photo_refresh',guide=item.get('guide'),reason=photos.inspect_metadata(page)[1] or 'missing_title')
                    continue
                for q in item['photos85']:
                    if photos.relevant(q,meta):
                        found.setdefault(meta['source'],(q,page))
                        break
        except (photos.requests.RequestException,ValueError,TypeError) as exc:
            photos.limited('commons',exc)
    if len(found)<6:
        terms=[w for q in item['photos85'] for w in q.split() if len(w)>=4 and w not in item['photos85']]
        if terms:
            for q,p in pictures(list(dict.fromkeys(terms))[:4]):
                found.setdefault(photos.metadata(p)['source'],(q,p))
    return list(found.values())


def usable(candidates,limit=3,*,denied=()):
    import requests
    verified={}
    for query,page in candidates:
        m=photos.metadata(page)
        if not m or not photos.relevant(query,m):
            continue
        try:
            data=photos.download(m)
            with photos.Image.open(photos.io.BytesIO(data)) as image:
                if image.format!='WEBP' or image.width<700:
                    continue
                image.load()
        except (requests.RequestException,OSError,ValueError,photos.Image.DecompressionBombError):
            continue
        digest=hashlib.sha256(data).hexdigest()
        if digest in denied:
            continue
        if digest not in verified:
            verified[digest]=(query,page)
            photos.prechecked[m['url']]=data
        if len(verified)==limit:
            break
    return list(verified.values())


def bridge(item,pages,memo,log):
    """Try at most six catalogue leads per trial before the three-host gate."""
    from topic814 import words,load,INDEX
    from research import fetch
    from urllib.parse import urlsplit
    known={institution(u) for u in pages}
    terms={w[:5] for w in words(item['question']) if len(w)>=5}
    terms.update(t[:5] for t in item.get('terms85',[]) if len(t)>=5)
    leads=[]
    for url,label in load(INDEX).items():
        if not allowed(url) or institution(url) in known or url in item.get('urls',[]):
            continue
        tokens=words(label+' '+urlsplit(url).path.replace('-',' '))
        matches=terms.intersection(w[:5] for w in tokens)
        if len(matches)>=2:
            leads.append((len(matches),url))
    extra={}
    used=memo.setdefault('_bridge817',set())
    for _,url in sorted(leads,reverse=True):
        if len(extra)>=3:
            break
        if url not in memo:
            if len(used)>=6:
                continue
            used.add(url)
            memo[url]=fetch(url,log)
        if memo[url]:
            extra[url]=memo[url]
    return screen(item,{**pages,**extra})


def shortlist(items,memo,category):
    reports=[] if not Path("output/preflight.json").exists() else json.loads(Path("output/preflight.json").read_text())
    qualified=[]
    from lifecycle82412 import decision
    for item in items:
        if category and item.get('category')!=category:
            continue
        import integrity8243 as audit
        audit.discover(item)
        if not item.get('photos85'):
            decision(item['question'],'no_photo_queries')
            audit.preflight(item,{},'no_photo_queries')
            continue
        log=[]
        counts={}
        pages=collect(dict(item,_pages=memo,_counts=counts,_downloaded=memo.setdefault('_downloaded',set())),{},log)
        raw=pages
        pages,report=screen(item,pages)
        if os.getenv('RESEARCH_STOCK')=='true':
            from supply823 import trail
            from budget82 import identity
            for u,p in raw.items():
                result='screened' if u in pages else ('short_body' if not substantial(
                    [line for line in units(p) if eligible(line)]) else 'duplicate_or_off_topic')
                trail('page_screen',guide=item['guide'],url_id=identity(u),reason=result)
        stock=os.getenv('RESEARCH_STOCK')=='true'
        if stock:
            from conversion8233 import supplement
            from targeted884 import CheckpointConflict
            try:
                pages,report=supplement(item,pages,report,memo,log)
            except CheckpointConflict as exc:
                why='hash_mismatch' if 'digest mismatch' in str(exc) else 'checkpoint_missing'
                audit.inspect(item,pages,memo,[],{},[],why)
                audit.preflight(item,report,'checkpoint_conflict')
                trail('restore',guide=item['guide'],reason='checkpoint_conflict')
                continue
        elif report['hosts']==2 and report['potential']>=15 and os.getenv('STRICT_CATEGORY')=='true':
            pages,report=bridge(item,pages,memo,log)
        report.update(counts)
        report.update(category=item.get('category'),guide=item['guide'],reachable=list(pages),pictures=0)
        reports.append(report)
        if os.getenv('READY_ONLY')!='true':
            from ready815 import note
            note(item['question'],'DISCOVERED')
            if counts.get('downloaded'):
                note(item['question'],'ACCESS',pages=counts['downloaded'])
            if report['potential']:
                note(item['question'],'PASSAGES',potential=report['potential'],orgs=report['hosts'])
            from topic814 import update
            update(item['guide'],'SOURCE_CHECKED',pages=len(pages),hosts=report['hosts'],potential=report['potential'])
        from research893 import event
        event(dict(guide=item['guide'],pages=counts,screened=len(pages),potential=report['potential']))
        if report.get('blocked'):
            audit.preflight(item,report,report['blocked'])
            decision(item['question'],report['blocked'])
            report['screen_reason']=report['blocked']
            atomic(Path('output/preflight.json'),reports)
            continue
        if report['hosts']>=3 and max(report['potential'],report.get('restored',0))>=15:
            candidates=pictures(item['photos85'])
            denied=set()
            if stock:
                from conversion8233 import photo_pool
                candidates,denied=photo_pool(item,candidates)
            else:
                candidates=refresh_shortfall(item,candidates)
            report['pictures']=len(candidates)
            report['candidate_queries']=len({q for q,_ in candidates})
            if len(candidates)>=6 and report['candidate_queries']>=2:
                checked=usable(candidates,denied=denied) if denied else usable(candidates)
                if stock:
                    from conversion8233 import photo_receipt
                    photo_receipt(item,checked)
                report['usable']=len(checked)
                if len(checked)<3:
                    decision(item['question'],'photo_files',usable=len(checked))
                    audit.preflight(item,report,'photo_files')
                    report['screen_reason']='photo_files'
                    event(dict(guide=item['guide'],stage='photo_preflight',reason='insufficient_files',usable=len(checked)))
                    atomic(Path('output/preflight.json'),reports)
                    continue
                candidates=checked+[c for c in candidates if c not in checked]
                score=(min(item.get('query_matches',0),3),min(len(candidates),10),min(report['hosts'],5),report['potential'])
                if stock:
                    from admission8234 import begin
                    begin(item,report)
                qualified.append((score,dict(item,live85=pages,candidates85=candidates,usable=len(checked),query_diversity=report['candidate_queries'])))
        reason=('no_access' if not counts.get('extracted') and not pages else 'body_or_relevance' if not pages else 'institution_gap' if report['hosts']<3 else
                'passage_gap' if max(report['potential'],report.get('restored',0))<15 else 'photo_candidates' if report['pictures']<6
                else 'photo_diversity' if report['candidate_queries']<2 else 'eligible')
        decision(item['question'],reason,hosts=report['hosts'],potential=report['potential'],pictures=report['pictures'])
        audit.preflight(item,report,reason)
        report['screen_reason']=reason
        event(dict(guide=item['guide'],stage='preflight',reason=reason,hosts=report['hosts'],
                   potential=report['potential'],pictures=report['pictures'],usable=report.get('usable',0)))
        atomic(Path('output/preflight.json'),reports)
        # Source and photo preflight cannot see previously exhausted evidence
        # pools. Let portfolio compare every viable task in this category.
    return [x for _,x in sorted(qualified,key=lambda pair:pair[0],reverse=True)]
