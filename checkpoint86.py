"""Bind an immutable failed run to its artifact and fork append-only recovery stages."""
import hashlib,json,os,time
from pathlib import Path
import resume82
from budget82 import atomic,PRIMARY
from quality import audit,history
from checkpoint885 import SHORT_RUN
import checkpoint811
from integrity87 import protect
import budget82
from research import allowed,sufficient
from resilience import ServicePaused
from recovery85 import retained
import editorial83,editorial86,photo86
from blocks864 import inventory, merge_pending
from grounded864 import revise
from research import dedupe
from source_first import institution

def require(ok,reason):
    if not ok:
        raise ServicePaused('HOLD '+reason)

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

TODDLER='49465549825'
BREATH='49519914406'
PHOTO_INPUTS={
    TODDLER: ('791dadb78cf63db26979f61505e4a18a0c749c61','3652f970508e90291e84d9aa8e9f4b7761e208fd2d61a493b24cf0d57cb1af08',932,24,18,25,3),
    BREATH: ('a5ec522596da13e8f429bb2fe0dd2e786a98fd10','99409557ac56948fccc3628326ff87abdd0b22efdfe99525be1ff3da518b8fdc',877,16,15,19,0)
}

def before_search(run,read):
    if run!=BREATH:
        return False
    pause=read('pause')
    return (pause.get('operation')=='photo_plan' and pause.get('next_stage')=='photos'
            and pause.get('reason')=='per-run request limit'
            and not any((Path('previous')/(name+'.json')).exists() for name in ('photo-diagnostics','photo-status')))

def validate(run,state,read):
    source=read('run-info')
    photo_only=source["version"] in ("8.13.0","8.14.0","8.15.0") and state["stage"]=="photos"
    interrupted=run==checkpoint811.ORIGIN
    short=run==SHORT_RUN and source['version']=='8.10.14'
    require(run!=SHORT_RUN or short,'short source version mismatch')
    require(str(source['run_id'])==run and (source['version'].startswith(('8.5','8.6','8.7')) or source['version']=='8.8.4' or short or interrupted or photo_only),'source run/version mismatch')
    selection=read('selection')
    article=read('write')
    evidence=read('evidence-checked')
    modern=short or source['version']=='8.8.4'
    if interrupted:
        modern=True
        article,review=checkpoint811.validate(state,read)
    elif modern:
        from checkpoint885 import validate as import884
        article,review=import884(run,state,read)
    else:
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
        if photo_only:
            from grounded89 import bindings
            actual=bindings(article,evidence)
            if run==TODDLER:
                previous=Path('source86/recovery86/49462545276')
                saved=json.loads((previous/'progress.json').read_text())
                require(digest(article['body'])=='1764a20f1f0304c71c91bbd80b11f70da3a221e161906bfe05fc3cbe4cc07a58'
                        and saved['draft']==article and saved['mapping']==read('claim-audit')
                        and saved['review']==review and saved['stage']=='photos','previous recovery mismatch')
                photos=read('photo-diagnostics')['photos']
                require(len(photos)==2 and photos==json.loads((previous/'photos/records.json').read_text()),'photo chain mismatch')
                list(retained(previous/'photos',photos))
            else:
                require(actual==read('bindings89'),'citation bindings changed')
            mapping=read('claim-audit')
            require(mapping['status']=='READY FOR REVIEW' and not mapping['rejected'] and not mapping['blockers'],'invalid claim audit')
            editorial86.verify_mapping(article,mapping,evidence)
            raw=Path('source86/gemini-budget.json').read_bytes()
            original=json.loads(raw)
            key=budget82.identity(question)
            prior=original['manuscripts'][key]
            live=budget82.read()['manuscripts'][key]
            require(live==prior and min(32-live['total'],12-live['recovery'])>0,'photo budget mismatch or exhausted')
            if run in PHOTO_INPUTS:
                sha,ledger,words,count,cited,total,recovered=PHOTO_INPUTS[run]
                require(source['commit']==sha and hashlib.sha256(raw).hexdigest()==ledger
                        and read('quality')['words']==words and len(evidence)==count and
                        len(article['evidence_log'])==cited and live['total']==total and
                        live['recovery']==recovered,'photo snapshot mismatch')
            if run=='49462545276':
                require(hashlib.sha256(raw).hexdigest()=='ae9a612a13dd463fb2fff3d3b1f35074f054a6a2ce8688c05018c4d66f93a7fc'
                        and source['commit']=='6a002174b31b520c981801e632bc3ca7d1a97d8c'
                        and read('quality')['words']==932 and len(evidence)==24
                        and len({institution(e['url']) for e in evidence})==4
                        and len(article['evidence_log'])==18 and len(read('photo-diagnostics')['photos'])==1,
                        'source snapshot mismatch')
        require(state['review']==review and review['status']=='READY FOR REVIEW' and not review.get('rejected') and not review['blockers'],'unapproved photo checkpoint')
        require(read('delivery')['status']=='HOLD' and (before_search(run,read) or read('photo-status')['photos']==len(read('photo-diagnostics')['photos'])<3),'photo HOLD mismatch')
    else:
        if not modern:
            require(article['status']=='HOLD' and article['blockers'],'missing editorial HOLD')
        if state.get('findings'):
            require(state['findings']==review,'review findings mismatch')
    return selection,article,evidence,review


# Mandatory migration points for manuscripts with an already repaired draft.
BASELINES={
    '49012316787': ('49018476371','editing',942,24),
    '49011903493': ('49018600721','mapping',None,18),
    '49012612942': ('49018778425','editing',764,16),
}
PENDING={'49012316787':[16,18], '49011903493':[], '49012612942':[12,14]}


def migrate(run,progress):
    if run not in BASELINES or progress.get('migration864'):
        return
    require(progress['pending']==PENDING[run],'unexpected pending blocks')
    if run=='49012316787':
        progress['pending']=[0,16,18]
    progress['migration864']=BASELINES[run][0]
    progress.pop('mapping',None)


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
        require(base['key']==progress['key'] and base['stage']==stage and base['pending']==PENDING[run]
                and (expected is None or audit(old['body'],old['evidence_log'])['words']==expected),'unexpected partial draft')
        require(progress==json.loads(max(snapshots,key=sequence).read_text())
                and progress['round']>=base['round'],'stale recovery pointer')
        if not progress.get('migration864'):
            require(progress==base,'partial draft rollback')
        else:
            require(progress['migration864']==origin,'wrong recovery lineage')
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
        diag=read('photo-diagnostics') if state['stage']=='photos' and not before_search(run,read) else {}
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
    if state['stage']=='photos':
        require(progress['draft']==article and progress['stage']=='photos','photo recovery changed article')
    require(progress['key']==key,'recovery fingerprint mismatch')
    from checkpoint885 import ORIGINS
    if (run in ORIGINS or run in (SHORT_RUN,checkpoint811.ORIGIN)) and path.exists():
        from checkpoint885 import verify_progress
        verify_progress(folder,progress)
    initial=check_resume(run,folder,progress,evidence)
    if os.getenv('CHECKPOINT_RUN'):
        write('recovery-input',initial)
        if run=='49012612942' and initial['words']<764:
            raise ServicePaused('Damaged hiking revision quarantined; compare snapshot 49018778425')
        budget82.bind(question,recovery=True)
    migrate(run,progress)
    write('recovery-input',initial)
    print('::notice::'+json.dumps(initial))
    budget=budget82.read()
    print('::notice::'+json.dumps(dict(before_calls=sum(budget['stages'].values()),before_models=budget.get('models',{}))))
    def save(stage):
        progress['stage']=stage
        atomic(path,progress)
        atomic(folder/(os.environ['GITHUB_RUN_ID']+'-'+stage+'-'+str(len(list(folder.glob('*.json'))))+'.json'),progress)
        write('resumed',dict(run=run,question=question,stage=stage,preserved=[m['sha256'] for _,m in originals]))
        write('write',progress['draft'])
        if 'mapping' in progress or stage!='photos':
            write('block-index',inventory(progress['draft'],evidence))
        if progress['pending']:
            print('::notice::'+json.dumps(dict(pending=progress['pending'],stage=stage,round=progress['round'])))
        write('review',progress['review'])
        write('recovery-progress',dict(stage=stage,round=progress['round'],pending=progress['pending'],original=run))
        write('quality',audit(progress['draft']['body'],progress['draft']['evidence_log']))
        if 'mapping' in progress:
            write('claim-audit',progress['mapping'])
        elif (out/'claim-audit.json').exists():
            write('claim-audit',dict(status='HOLD',blockers=['Mapping invalidated by edit'],claims=[],rejected=[]))
    if run==checkpoint811.ORIGIN:
        from grounded89 import bindings
        require(os.getenv('CHECKPOINT_RUN')==run and
                (not progress['round'] or progress['stage']=='photos'), 'No further editing round')
        expected=bindings(article,evidence)
        candidate=checkpoint811.finish_example(article,evidence)
        if progress['pending']:
            require(progress['pending']==[20] and progress['draft']==article,'Unexpected edit scope')
            save('review')
            budget82.revision('new-1')
            progress.update(draft=candidate,pending=[])
            save('mapping')
        require(progress['draft']['body']==candidate['body'] and
                bindings(progress['draft'],evidence)==expected,'Example recovery mismatch')
        write('bindings89',expected)
    if run==SHORT_RUN:
        from grounded89 import bindings
        from supplement86 import supplement
        from repair887 import preflight
        expected=bindings(article,evidence)
        require(os.getenv('CHECKPOINT_RUN')==run and not progress['pending']
                and (not progress['round'] or (progress['stage']=='photos' and progress.get('extended811'))),
                'Short recovery requires explicit request and an unused review')
        require(not progress.get('extension_hold'),'Additional verified evidence required')
        require(bindings(progress['draft'],evidence)==expected,'Changed evidence assignment')
        if progress.get('extended811'):
            require(progress['stage'] in ('mapping','final-review','photos','review')
                    and digest(progress['draft']['body'])==progress.get('extension_sha256'),
                    'Changed extension checkpoint')
        else:
            require(progress['draft']==article,'Changed original')
            save('review')
            preflight(question,dict(extension=1,claim_audit=1,block_review=1,photos=3))
            budget82.revision('extend811-'+run)
            try:
                proposal=supplement(generate,article,evidence)
            except ServicePaused as exc:
                if not getattr(exc,'code',None) and str(exc).startswith('Additional verified evidence'):
                    progress['extension_hold']=True
                    save('review')
                raise
            progress.update(draft=protect(article,proposal,evidence),extended811=True,
                            extension_sha256=digest(proposal['body']))
            save('mapping')
        write('bindings89',expected)
    save(progress['stage'])
    print('::notice::Validated source '+run+' stage '+progress['stage']+' preserved='+str(len(originals)))
    start_round=progress['round']
    while progress['stage']!='photos':
        if run in ORIGINS and progress['pending']:
            from repair886 import compose,audit_patch
            budget82.revision('recovery-'+run+'-'+str(progress['round']))
            before=progress['draft']
            proposed=compose(generate,before,evidence,progress['pending'],progress['review']['blockers'],folder)
            atomic(folder/('proposal-'+os.environ['GITHUB_RUN_ID']+'.json'),proposed)
            mapped,mapping=audit_patch(generate,before,proposed,evidence,folder)
            progress.update(draft=mapped,mapping=mapping,pending=[])
            save('final-review')
        while progress['pending']:
            if os.getenv('CHECKPOINT_RUN'):
                budget82.revision('recovery-'+run+'-'+str(progress['round']))
            before=progress['draft']
            i=progress['pending'][0]
            merged=merge_pending(progress['draft'],evidence,progress['pending'])
            if merged:
                progress['draft'],progress['pending']=merged
                progress['review']=dict(progress['review'],rejected=list(progress['pending']),
                    blockers=['Exact duplicate removed. Reassess remaining targets at their current indices.'])
            else:
                progress['draft']=revise(generate,progress['draft'],evidence,i,progress['review']['blockers'])
                progress['pending'].pop(0)
            protect(before,progress['draft'],evidence)
            progress.pop('mapping',None)
            save('editing')
        if progress['stage']=='final-review':
            draft,mapping=progress['draft'],progress['mapping']
            require(not progress['pending'],'invalid review stage')
        else:
            save('mapping')
            while True:
                draft,mapping=editorial86.map_claims(generate,progress['draft'],evidence,allow_partial=True)
                if mapping['status']!='READY FOR REVIEW' or mapping['blockers'] or mapping['rejected']:
                    break
                if run in (SHORT_RUN,checkpoint811.ORIGIN):
                    require(bindings(draft,evidence)==expected and sufficient(draft['evidence_log']),
                            'Short recovery lost assigned evidence')
                protect(progress['draft'],draft,evidence)
                log=draft['evidence_log']
                words=audit(draft['body'],log)['words']
                if sufficient(log) and words>=800:
                    break
                progress.update(draft=draft,mapping=mapping)
                save('mapping')
                count=len(dedupe(log))
                require(words<1150 and (count<15 or words<800) and progress.get('extensions',0)<3,
                        f'Insufficient independently mapped citations: {count}, words: {words}')
                if os.getenv('CHECKPOINT_RUN'):
                    budget82.revision('recovery-'+run+'-'+str(progress['round']))
                proposed=revise(generate,draft,evidence,None,
                    ['Explain a missing practical decision using previously uncited evidence'],append=True)
                progress['draft']=protect(draft,proposed,evidence)
                progress['extensions']=progress.get('extensions',0)+1
                progress.pop('mapping',None)
                save('mapping')
            progress.update(draft=draft,mapping=mapping)
            save('final-review')
        if mapping['status']=='READY FOR REVIEW' and not mapping['blockers'] and not mapping['rejected']:
            editorial86.verify_mapping(draft,mapping,evidence)
            require(not audit(draft['body'],draft['evidence_log'])['blockers'] and
                    len({institution(e['url']) for e in draft['evidence_log']})>=3,'Pre-review quality HOLD')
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
        if run in (SHORT_RUN,checkpoint811.ORIGIN) or not progress['pending'] or progress['round']-start_round>=2:
            raise ServicePaused('Independent review HOLD')
    if 'mapping' not in progress:
        require((Path('previous')/'claim-audit.json').exists(),'Missing previous claim audit')
        mapping=read('claim-audit')
        editorial86.verify_mapping(progress['draft'],mapping,evidence)
        progress['mapping']=mapping
        save('photos')
    excluded=[p['title'] for p in diag.get('rejected',[]) if p.get('reason')=='visual_review_rejected']
    if article.get('bound89'):
        from grounded89 import bindings
        write('bindings89',bindings(progress['draft'],evidence))
    photo86.finish(progress['draft'],selection,originals,excluded,folder)
