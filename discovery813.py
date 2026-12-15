"""One bounded public search per AUTO run for a depleted curated question."""
import json
import time
from pathlib import Path
import budget82
import research
from source_first import institution

# Curated leads only. Web search may be unavailable on hosted runners.
LEADS={
    'wildlifeview':[
        'https://www.audubon.org/photography/ethics/audubons-guide-ethical-bird-photography-and-videography',
        'https://www.audubon.org/photography/ethics/how-photograph-birds-ethically',
        'https://www.fws.gov/story/photographing-wildlife-ethically',
        'https://www.fws.gov/story/2022-04/wildlife-viewing-etiquette',
        'https://www.adfg.alaska.gov/index.cfm?adfg=viewing.ethics',
        'https://www.maine.gov/ifw/fish-wildlife/wildlife/watching-wildlife.html',
        'https://www.fs.usda.gov/visit/know-before-you-go/wildlife-safety',
        'https://www.dnr.state.mn.us/nature/viewing/index.html',
    ],
    'letter':[
        'https://career.berkeley.edu/start-exploring/cover-letters/cover-letter-samples/',
        'https://owl.purdue.edu/owl/job_search_writing/job_search_letters/cover_letters_2_preparing_to_write_a_cover_letter/index.html',
        'https://owl.purdue.edu/owl/job_search_writing/job_search_letters/cover_letters_3_writing_your_cover_letter/index.html',
        'https://careercenter.georgetown.edu/major-career-guides/resumes-cover-letters/cover-letters/cover-letter-tips/',
        'https://careercenter.illinois.edu/cover-letters',
        'https://careers.yale.edu/channels/cover-letters/',
        'https://writingcenter.gmu.edu/writing-resources/different-genres/writing-business-letters/cover-letters',
        'https://www.cmu.edu/career/documents/quick-tips/cover-letters.pdf',
    ],
    'breaks':[
        'https://learningcenter.unc.edu/tips-and-tools/take-a-break/',
        'https://learningcenter.unc.edu/tips-and-tools/dealing-with-distractions/',
        'https://www.health.harvard.edu/mind-and-mood/tips-to-improve-concentration',
        'https://health.clevelandclinic.org/science-clear-multitasking-doesnt-work'
    ]
}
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
    # Include previously unseen curated leads even after a cached empty search.
    if not counts['possible'] and not counts.get('pending') and counts.get('slots',0)>=2 and session.get('lead_task',q)==q:
        extra=LEADS.get(item.get('guide'),[])
        if extra:
            session['lead_task']=q
            urls=list(dict.fromkeys(urls+extra))
    pages={}
    for u in urls[:8]:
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
