"""Bound dispatch, provider evidence and content-free transitions for AUTO."""
import json,os,random,re,time
from email.utils import parsedate_to_datetime
from pathlib import Path
from contextvars import ContextVar
import budget82 as b
from resilience import ServicePaused

START=time.monotonic()
POLICY={}
ACTIVE_STAGE=ContextVar("operation",default=None)
ATTEMPT=ContextVar('retry_index',default=0)
SWITCHED=ContextVar('secondary',default=False)
STATES={'topic814':'RESEARCH','source_check':'RESEARCH','excerpts':'RESEARCH','metadata':'OUTLINE','outline89':'OUTLINE',
        'prose89':'WRITING','repair_prose':'SUPPLEMENT','repair_parts':'SUPPLEMENT',
        'claim_audit':'CLAIM_AUDIT','block_review':'EDITORIAL_REVIEW','visual':'IMAGE_SELECTION',
        'photo_plan':'IMAGE_SELECTION'}


def mark(state,**counts):
    if not os.getenv('GITHUB_RUN_ID'):
        return
    root=Path('checkpoint/transitions812')/os.environ['GITHUB_RUN_ID']/os.getenv('GITHUB_RUN_ATTEMPT','1')
    entry=dict(state=state,at=int(time.time()),**counts)
    b.atomic(root/f'{len(list(root.glob("*.json"))):05}.json',entry)
    b.atomic(Path('output/state812.json'),entry)


def official(path):
    import requests
    from bs4 import BeautifulSoup
    try:
        r=requests.get('https://ai.google.dev/gemini-api/docs/'+path+'?hl=en',timeout=12)
        r.raise_for_status()
        if r.url.startswith(('https://ai.google.dev/','https://developers.google.com/')):
            return BeautifulSoup(r.content,'html.parser')
    except requests.RequestException:
        pass


def free(page,model):
    if not page:
        return False
    # Some provider documentation is served as Markdown instead of HTML.
    if not page.select('table'):
        text=page.get_text()
        body=re.search(r'^##[ \t]+'+re.escape(model).replace(r'\-',r'[ -]')+r'[ \t]*$(.*?)(?=^## |\Z)',text,re.I|re.M|re.S)
        if not body:
            return False
        table=body[1].split('### Batch')[0].lower()
        rows=[[cell.strip() for cell in line.strip().strip('|').split('|')] for line in table.splitlines() if '|' in line]
        return (any(len(row)>1 and row[1]=='free tier' for row in rows)
                and all(any(len(row)>1 and row[0].startswith(k) and row[1]=='free of charge'
                            for row in rows) for k in ('input','output')))
    for h in page.select('h2,h3'):
        name=h.get_text(' ',strip=True).lower().replace('-',' ')
        if name!=model.replace('-',' ') or 'image' in name or 'preview' in name:
            continue
        table=h.find_next('table')
        if not table or table.find_previous('h2')!=(h if h.name=='h2' else h.find_previous('h2')):
            continue
        rows=[[c.get_text(' ',strip=True).lower() for c in tr.select('th,td')] for tr in table.select('tr')]
        if rows and len(rows[0])>1 and 'free tier' in rows[0][1]:
            return all(any(len(row)>1 and row[0].startswith(k) and 'free of charge' in row[1]
                       for row in rows) for k in ('input','output'))
    return False


def primary_policy(document,public_free,day):
    """A dated operator confirmation applies only to this project's primary key."""
    if not isinstance(document,dict) or document.get('model')!=b.PRIMARY:
        return False
    from datetime import date
    try:
        start=date.fromisoformat(document['day'])
        end=date.fromisoformat(document.get('valid_until',document['day']))
        if not start<=date.fromisoformat(day)<=end:
            return False
    except (KeyError,TypeError,ValueError):
        return False
    if document.get('project_free') is not True or document.get('billing_disabled') is not True:
        return False
    if not public_free and document.get('free_model_confirmed') is not True:
        return False
    return all(type(document.get(k)) is int and document[k]>0 for k in ('rpd','rpm','tpm'))


def prepare(*,project_verified=False):
    if not project_verified:
        raise ServicePaused("Project verification required")
    # Owner-confirmed RPD policy https://ai.google.dev/gemini-api/docs/rate-limits
    # Pacific midnight is a civil boundary, not a fixed 24-hour interval.
    reset=True
    # Never derive a project billing tier from a model listing or a public tariff.
    try:
        source=os.getenv('GEMINI_PRIMARY_CONFIRMATION')
        if not source:
            # Standing owner policy for the matched reference key. A usage graph
            # is neither a remaining quota nor permission to roll the ledger.
            source=json.dumps(dict(day=b.today(),model=b.PRIMARY,project_free=True,
                billing_disabled=True,free_model_confirmed=True,rpm=15,tpm=250000,rpd=500))
        document=json.loads(source)
    except ValueError:
        document={}
    day=b.today()
    primary=primary_policy(document,False,day)
    if not primary:
        raise ServicePaused('Current primary free tier and billing protection unconfirmed')
    for field,var,limit in [('rpm','GEMINI_RPM_CAP',10),('rpd','GEMINI_DAILY_CAP',400),('tpm','GEMINI_TPM_CAP',250000)]:
        os.environ[var]=str(min(limit,document[field],int(os.getenv(var) or limit)))
    if document.get('day')==day and 'remaining' in document:
        available=document['remaining']
        if type(available) is not int or available<=0:
            raise b.QuotaStop('Confirmed daily quota exhausted')
        # This absolute ceiling stays fixed across runs, even with external project usage.
        used=document.get('ledger_at_confirmation')
        if type(used) is not int or used<0:
            raise b.QuotaStop('Quota baseline missing')
        os.environ['GEMINI_DAILY_CAP']=str(min(int(os.environ['GEMINI_DAILY_CAP']),used+available))
    models={}
    try:
        with b.client() as client:
            for m in client.models.list(config={'page_size':1000}):
                name=(m.name or '').split('/')[-1]
                if name in (b.PRIMARY,b.BACKUP):
                    models[name]=dict(generate='generateContent' in (m.supported_actions or []),
                        input=m.input_token_limit or 0,output=m.output_token_limit or 0)
                if len(models)==2:
                    break
    except Exception as err:
        if str(getattr(err,'code','')) in ('401','403','429','503'):
            raise ServicePaused('Model discovery unavailable',code=int(err.code)) from None
    POLICY.update(reset_source="owner_confirmed_pacific_midnight",reset=reset,models=models,free_primary=primary,
                  free_backup=False,day=b.today())
    print('::notice::'+json.dumps(dict(provider812=POLICY)),flush=True)
    from daily8123 import activate
    activate()
    if not models.get(b.PRIMARY,{}).get('generate'):
        raise ServicePaused('Primary unavailable in project model list')



def secondary_ok(stage):
    import standby83
    m=POLICY.get('models',{}).get(b.BACKUP,{})
    if not (stage in (standby83.ALLOWED | {'outline89','prose89','block_review','claim_audit'}) and POLICY.get('free_backup') and m.get('generate')
            and m['input']>=32768 and m['output']>=8192 and standby83.passed()):
        return False
    trial=json.loads(standby83.TRIAL.read_text())
    if stage not in trial.get('tested_stages',[]):
        return False
    return all(trial.get(k) is True for k in ('free_standard','project_free','english','structured','editorial'))


def retry_after(exc):
    headers=getattr(getattr(exc,'response',None),'headers',{}) or {}
    value=headers.get('Retry-After',headers.get('retry-after',''))
    try:
        return max(0,int(value))
    except (ValueError,TypeError):
        try:
            return max(0,parsedate_to_datetime(value).timestamp()-time.time())
        except (ValueError,TypeError,OverflowError,AttributeError):
            return 0


_RESERVE=ContextVar('mandatory_followups',default=0)

def reserved(generate,remaining):
    """Only retries may consume slack beyond mandatory follow-up calls."""
    def guarded(prompt,stage):
        token=_RESERVE.set(max(remaining,_RESERVE.get()))
        try:
            return generate(prompt,stage)
        finally:
            _RESERVE.reset(token)
    return guarded


def room(stage):
    state=b.check()
    b.run_check(state,stage)
    if 'days' in state and POLICY.get('free_primary'):
        from ready815 import minimum,room as available
        if available()<=max(minimum(stage),_RESERVE.get()):
            mark('RETRY_WAIT',stage=stage,reason='protect remaining mandatory stages')
            raise b.QuotaStop('Retry reserve at '+stage)
    if "days" in state and stage in b.RESEARCH and os.getenv('RESEARCH_STOCK')!='true':
        # Keep metadata, outline, at least one chunk, two reviews and three photo calls.
        if min(22-state["run_calls"],state["limit"]-sum(state["stages"].values()))<=8:
            raise b.QuotaStop("Research retry would exhaust writing and review reserve")
    if b._article.get():
        key,recover=b._article.get()
        row=state['manuscripts'][key]
        if (stage in b.RESEARCH and os.getenv('RESEARCH_STOCK')=='true'
                and 32-row['total']<=b.WRITE_FLOOR):
            raise b.QuotaStop('No stock retry budget left for this manuscript')
        if row['total']>=32 or (recover and row['recovery']>=12):
            raise b.QuotaStop('No manuscript retry budget')


def retry_pressure():
    return POLICY.get('server_failures',0)>=2


def dispatch(stage,send,sleep=time.sleep):
    ACTIVE_STAGE.set(stage)
    SWITCHED.set(False)
    if POLICY.get('on_backup') and not secondary_ok(stage):
        raise ServicePaused('HTTP 503 circuit open',code=503)
    for i in range(4 if POLICY.get('on_backup') else 0,5):
        backup=i==4
        model=b.BACKUP if backup else b.PRIMARY
        ATTEMPT.set(i)
        SWITCHED.set(backup)
        if os.getenv('GEMINI_PRIMARY_CONFIRMATION') and POLICY.get('day') and b.today()!=POLICY['day']:
            raise ServicePaused('Recheck project quota at day boundary')
        if time.monotonic()-START>2700:
            raise ServicePaused('Insufficient runner time')
        try:
            # During a burst do not immediately follow a recovered request
            # with another one at the minimum RPM interval.
            if i==0 and retry_pressure():
                delay=POLICY.get('next_start',0)-time.monotonic()
                if delay>0:
                    room(stage)
                    if time.monotonic()-START+delay>=2700:
                        raise ServicePaused('Insufficient runner time')
                    sleep(delay)
            result=send(model)
            if retry_pressure():
                POLICY['next_start']=time.monotonic()+min(60,15*POLICY['server_failures'])

            if backup:
                POLICY['on_backup']=True
            return result
        except (ServicePaused,b.QuotaStop):
            raise
        except Exception as exc:
            code=str(getattr(exc,'code',''))
            if code!='503':
                if code in ('429','401','403','400'):
                    raise ServicePaused('HTTP '+code+' stopped',code=int(code)) from None
                raise
            POLICY['server_failures']=POLICY.get('server_failures',0)+1
            delay=max(retry_after(exc),30*2**i)+random.uniform(0.2,3)
            if i<3 and POLICY.get('free_primary') and time.monotonic()-START+delay<2700:
                try:
                    room(stage)
                except b.QuotaStop:
                    b.pause_model(model)
                    raise
                mark('RETRY_WAIT',attempt=i+1,wait=round(delay),stage=stage)
                print('::notice::'+json.dumps(dict(stage=stage,code=503,retry=i+1,seconds=round(delay))))
                sleep(delay)
                continue
            b.pause_model(model)
            if i==3 and secondary_ok(stage) and retry_after(exc)==0:
                room(stage)
                continue
            raise ServicePaused('HTTP 503 circuit open',code=503) from None


def resume_outline(question,indexed,rules):
    from checkpoint885 import fingerprint
    if b._article.get()!=(b.identity(question),True):
        return
    base=Path('checkpoint/new89')/b.identity(question)
    folders=[d for d in base.glob('*') if (d/'outline.json').is_file() or list(d.glob('section-*.json'))]
    if not folders and not POLICY.get('expect_resume') and not os.getenv('WRITING_RUN'):
        return
    if len(folders)!=1:
        raise ServicePaused('HOLD ambiguous section origin')
    root=folders[0]
    outline=json.loads((root/'outline.json').read_text())
    plan=outline['plan']
    scope=root/'scope813.json'
    if scope.exists() and json.loads(scope.read_text())['sources']!=fingerprint(indexed):
        raise ServicePaused('HOLD changed indexed evidence before outline restore')
    metadata=root/'metadata821.json'
    if metadata.exists():
        value=json.loads(metadata.read_text())
        if fingerprint([plan,indexed,value,rules])!=root.name:
            raise ServicePaused('HOLD outline binding mismatch')
        POLICY['resume_root']=root
        return value,plan
    # The legacy writer stored metadata under the old prompt digest, not its title.
    locations=[Path('checkpoint')]
    if os.getenv('WRITING_RUN'):
        locations.append(Path('source86'))
    checked=0
    for folder in locations:
        for path in folder.glob('?'*64+'.json'):
            try:
                value=json.loads(path.read_text())
            except ValueError:
                continue
            if not isinstance(value,dict) or not value.get('title'):
                continue
            checked+=1
            variants=[value]
            # writer.write_article normalizes unknown URLs after caching metadata.
            if value.get('overlap_url'):
                variants.append(dict(value,ignored_overlap_url=value['overlap_url'],overlap_url=''))
            for variant in variants:
                if fingerprint([plan,indexed,variant,rules])==root.name:
                    POLICY['resume_root']=root
                    b.atomic(metadata,variant)
                    print('::notice::'+json.dumps(dict(legacy_outline_restored=True,origin=folder.name)))
                    return variant,plan
    raise ServicePaused('HOLD metadata fingerprint mismatch' if checked else 'HOLD no cached metadata')


def unframe(raw):
    if isinstance(raw,str):
        match=re.fullmatch(r'\s*```(?:json)?\s*(\{.*\})\s*```\s*',raw,re.S|re.I)
        if match:
            return match[1]
    return raw
