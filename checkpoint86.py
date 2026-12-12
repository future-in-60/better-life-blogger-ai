"""Bind an immutable failed run to its artifact and fork append-only recovery stages."""
import hashlib,json,os,time
from pathlib import Path
import resume82
from budget82 import atomic,PRIMARY
from quality import audit,history,remember
from research import allowed,sufficient
from resilience import ServicePaused
from recovery85 import retained
import editorial83,editorial86,supplement86,photo86

def require(ok,reason):
    if not ok:
        raise ServicePaused('HOLD '+reason)

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

def validate(run,state,read):
    source=read('run-info')
    require(str(source['run_id'])==run and source['version'].startswith(('8.5','8.6')),'source run/version mismatch')
    selection=read('selection')
    article=read('write')
    evidence=read('evidence-checked')
    review=read('review')
    question=selection['question']
    require(selection['automatic'] and question==state['question']==article['question'],'question mismatch')
    require(state['stage'] in ('review','photos') and state['model']==PRIMARY,'invalid stage/model')
    require(state['policy']==digest(resume82.policy(selection)),'editorial policy mismatch')
    require(0<=time.time()-state['saved']<resume82.TTL,'expired source checkpoint')
    require(state['sources']==resume82.signature(evidence) and sufficient(evidence) and all(allowed(e['url']) for e in evidence),'source signature or quality mismatch')
    require(all(article[k]==state['draft'][k] for k in ('body','title','description','evidence_log')),'draft mismatch')
    require({(e['url'],e['excerpt']) for e in article['evidence_log']}<={(e['url'],e['excerpt']) for e in evidence},'unverified evidence')
    require(read('quality')==audit(article['body'],article['evidence_log']),'quality record mismatch')
    hold=read('hold84')
    require(hold['run']==source and hold['question']==question and hold['stage']==state['stage'],'invalid HOLD record')
    require(article['title'] and article['description'] and len(article['description'])<=160 and not article.get('overlap_url'),'invalid metadata')
    if state['stage']=='photos':
        require(state['review']==review and review['status']=='READY FOR REVIEW' and not review.get('rejected') and not review['blockers'],'unapproved photo checkpoint')
        require(read('delivery')['status']=='HOLD' and read('photo-status')['photos']==len(read('photo-diagnostics')['photos'])<3,'photo HOLD mismatch')
    else:
        require(article['status']=='HOLD' and article['blockers'],'missing editorial HOLD')
        if state.get('findings'):
            require(state['findings']==review,'review findings mismatch')
    return selection,article,evidence,review


# Mandatory migration points for manuscripts with an already repaired draft.
BASELINES={
    '49012316787': ('49016373206','final-review',849,24),
    '49011903493': ('49016205589','mapping',824,18),
}


def check_resume(run,folder,progress,evidence):
    draft=progress['draft']
    words=audit(draft['body'],draft['evidence_log'])['words']
    if run in BASELINES:
        origin,stage,expected,count=BASELINES[run]
        snapshots=list(folder.glob('[0-9]*-*.json'))
        sequence=lambda path:int(path.stem.rsplit('-',1)[1])
        baseline=[p for p in snapshots if p.name.startswith(origin+'-')]
        require(baseline and len(evidence)==count,'missing partial draft or evidence')
        base=json.loads(max(baseline,key=sequence).read_text())
        old=base['draft']
        require(base['key']==progress['key'] and base['stage']==stage and not base['pending']
                and audit(old['body'],old['evidence_log'])['words']==expected,'unexpected partial draft')
        require(progress==json.loads(max(snapshots,key=sequence).read_text())
                and progress['round']>=base['round'],'stale recovery pointer')
        if progress['round']==base['round']:
            require(draft['body']==old['body'] and progress['stage'] in (stage,'final-review'),
                    'partial draft rollback')
    return dict(original=run,stage=progress['stage'],words=words,evidence=len(evidence),
                body_sha256=digest(draft['body']))


def recover_run(run,generate):
    out=Path('output')
    def read(name):
        return json.loads((Path('previous')/(name+'.json')).read_text())
    def write(name,value):
        atomic(out/(name+'.json'),value)
    try:
        state=json.loads(Path('source86/pending-auto.json').read_text())
        selection,article,evidence,review=validate(run,state,read)
        diag=read('photo-diagnostics') if state['stage']=='photos' else {}
        originals=list(retained(Path('previous'),diag.get('photos',[])))
        attempts=read('research-diagnostics')
        require(attempts[-1]['question']==selection['question'] and attempts[-1]['sufficient'],'research record mismatch')
    except (OSError,ValueError,KeyError,TypeError,IndexError,AttributeError) as e:
        raise ServicePaused('Incomplete checkpoint '+type(e).__name__+' '+str(e)[:100]) from None
    question=selection['question']
    require(not any(p.get('question')==question for p in history()),'already completed')
    write('start',dict(pending=question,stage=state['stage'],history=[r.get('question') for r in history()]))
    write('selection',selection)
    write('research-diagnostics',attempts)
    write('evidence-checked',evidence)
    folder=Path('checkpoint/recovery86')/run
    key=digest(state['policy']+state['sources']+article['body'])
    path=folder/'progress.json'
    progress=json.loads(path.read_text()) if path.exists() else dict(key=key,stage=state['stage'],draft=article,review=review,pending=list(review.get('rejected',[])),round=0)
    require(progress['key']==key,'recovery fingerprint mismatch')
    initial=check_resume(run,folder,progress,evidence)
    write('recovery-input',initial)
    print('::notice::'+json.dumps(initial))
    from budget82 import read
    budget=read()
    print('::notice::'+json.dumps(dict(before_calls=sum(budget['stages'].values()),before_models=budget.get('models',{}))))
    def save(stage):
        progress['stage']=stage
        atomic(path,progress)
        atomic(folder/(os.environ['GITHUB_RUN_ID']+'-'+stage+'-'+str(len(list(folder.glob('*.json'))))+'.json'),progress)
        write('resumed',dict(run=run,question=question,stage=stage,preserved=[m['sha256'] for _,m in originals]))
        write('write',progress['draft'])
        if progress['pending']:
            print('::notice::'+json.dumps(dict(pending=progress['pending'],stage=stage,round=progress['round'])))
        write('review',progress['review'])
        write('recovery-progress',dict(stage=stage,round=progress['round'],pending=progress['pending'],original=run))
        write('quality',audit(progress['draft']['body'],progress['draft']['evidence_log']))
        if 'mapping' in progress:
            write('claim-audit',progress['mapping'])
    save(progress['stage'])
    print('::notice::Validated source '+run+' stage '+progress['stage']+' preserved='+str(len(originals)))
    start_round=progress['round']
    while progress['stage']!='photos':
        while progress['pending']:
            ids=progress['pending']
            if (len(ids)==3 and ids==list(range(ids[0],ids[0]+3))
                    and any('repeat' in b.lower() or 'repetitive' in b.lower() for b in progress['review']['blockers'])
                    and all(n.name=='p' for j,n in enumerate(editorial83.blocks(editorial86.BeautifulSoup(progress['draft']['body'],'html.parser'))) if j in ids)):
                progress['draft']=editorial86.repair_repetitions(generate,progress['draft'],evidence,ids)
                progress['pending']=[]
                save('editing')
                break
            i=progress['pending'][0]
            progress['draft']=editorial86.patch_one(generate,progress['draft'],evidence,i,progress['review']['blockers'])
            progress['pending'].pop(0)
            save('editing')
        if progress['stage']=='final-review':
            draft,mapping=progress['draft'],progress['mapping']
            require(not progress['pending'],'invalid review stage')
        else:
            if progress['stage']!='mapping':
                progress['draft']=supplement86.expand(generate,progress['draft'],evidence)
                save('mapping')
            draft,mapping=editorial86.map_claims(generate,progress['draft'],evidence)
            progress.update(draft=draft,mapping=mapping)
            save('final-review')
        if mapping['status']=='READY FOR REVIEW' and not mapping['blockers'] and not mapping['rejected']:
            editorial86.verify_mapping(draft,mapping,evidence)
            review=editorial83.review(generate,resume82.policy(selection),draft,evidence,history(),progress['review'])
        else:
            review=mapping
        progress.update(review=review,pending=list(review['rejected']),round=progress['round']+1)
        if review['status']=='READY FOR REVIEW' and not review['rejected'] and not review['blockers']:
            require(not audit(draft['body'],draft['evidence_log'])['blockers'] and sufficient(draft['evidence_log']),'draft quality')
            progress['draft']=dict(draft,status='READY FOR REVIEW',blockers=[])
            save('photos')
            break
        save('review')
        if not progress['pending'] or progress['round']-start_round>=2:
            raise ServicePaused('Independent review HOLD')
    excluded=[p['title'] for p in diag.get('rejected',[]) if p.get('reason')=='visual_review_rejected']
    photo86.finish(progress['draft'],selection,originals,excluded,folder)
    remember(question,selection['category'],article['title'])
