"""Bound dispatch, provider evidence and content-free transitions for AUTO."""
import json,os,random,re,time
from email.utils import parsedate_to_datetime
from pathlib import Path
from contextvars import ContextVar
import budget82 as b
from resilience import ServicePaused

START=time.monotonic()
POLICY={}
ATTEMPT=ContextVar('retry_index',default=0)
SWITCHED=ContextVar('secondary',default=False)
STATES={'source_check':'RESEARCH','excerpts':'RESEARCH','metadata':'OUTLINE','outline89':'OUTLINE',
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
    # Never infer
    # entitlement to a second model from public pricing alone.
    rate=official('rate-limits')
    text=' '.join(rate.stripped_strings).lower() if rate else ''
    reset=bool(re.search(r'(?:rpd|requests per day).{0,90}reset.{0,30}midnight.{0,18}pacific',text))
    page=official('pricing')
    if not reset:
        md=official('rate-limits.md')
        if md:
            text=' '.join(' '.join(md.stripped_strings).lower().split())
            reset=bool(re.search(r'(?:rpd|requests per day).{0,120}reset.{0,35}midnight.{0,25}pacific',text))
    # Never derive a project billing tier from a model listing or a public tariff.
    try:
        source=os.getenv('GEMINI_PRIMARY_CONFIRMATION')
        if not source:
            # Owner checked AI Studio on this Pacific date. A usage graph
            # is neither a remaining quota nor permission to roll the ledger.
            source=json.dumps(dict(day='2026-12-14',model=b.PRIMARY,project_free=True,
                billing_disabled=True,free_model_confirmed=True,rpm=15,tpm=250000,rpd=500))
        document=json.loads(source)
    except ValueError:
        document={}
    day=b.today()
    primary=primary_policy(document,free(page,b.PRIMARY),day)
    if not primary:
        raise ServicePaused('Current primary free tier and billing protection unconfirmed')
    for field,var,limit in [('rpm','GEMINI_RPM_CAP',10),('rpd','GEMINI_DAILY_CAP',400),('tpm','GEMINI_TPM_CAP',250000)]:
        os.environ[var]=str(min(limit,document[field],int(os.getenv(var) or limit)))
    reset=reset or document.get('reset')=='midnight America/Los_Angeles'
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
    POLICY.update(rate_page=bool(rate),pricing_page=bool(page),reset=reset,models=models,free_primary=primary,
                  free_backup=False,day=b.today())
    print('::notice::'+json.dumps(dict(provider812=POLICY)),flush=True)
    if b.LEDGER.exists():
        prior=json.loads(b.LEDGER.read_text())
        if prior.get('run')==['49231061352','1']:
            import hashlib
            if hashlib.sha256(b.LEDGER.read_bytes()).hexdigest()!='87b4cd7ec6b27af7042c275ae76991b07a69114b7628f6fca32174763e25e19a':
                raise ServicePaused('Original ledger mismatch')
            POLICY['expect_resume']=True
        if prior['day']!=b.today() and reset:
            b.atomic(Path('checkpoint/daily812')/(prior['day']+'.json'),prior)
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


def room(stage):
    state=b.check()
    b.run_check(state,stage)
    if b._article.get():
        key,recover=b._article.get()
        row=state['manuscripts'][key]
        if row['total']>=32 or (recover and row['recovery']>=12):
            raise b.QuotaStop('No manuscript retry budget')


def retry_pressure():
    return POLICY.get('server_failures',0)>=2


def dispatch(stage,send,sleep=time.sleep):
    SWITCHED.set(False)
    if POLICY.get('on_backup') and not secondary_ok(stage):
        raise ServicePaused('HTTP 503 circuit open',code=503)
    for i in range(4 if POLICY.get('on_backup') else 0,5):
        backup=i==4
        model=b.BACKUP if backup else b.PRIMARY
        ATTEMPT.set(i)
        SWITCHED.set(backup)
        if POLICY.get('day') and b.today()!=POLICY['day']:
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
    folders=[d for d in base.glob('*') if list(d.glob('section-*.json'))]
    if not folders and not POLICY.get('expect_resume'):
        return
    if len(folders)!=1:
        raise ServicePaused('HOLD ambiguous section origin')
    root=folders[0]
    outline=json.loads((root/'outline.json').read_text())
    plan=outline['plan']
    # The legacy writer stored metadata under the old prompt digest, not its title.
    for path in Path('checkpoint').glob('?'*64+'.json'):
        try:
            value=json.loads(path.read_text())
        except ValueError:
            continue
        if not isinstance(value,dict) or not value.get('title'):
            continue
        if fingerprint([plan,indexed,value,rules])==root.name:
            POLICY['resume_root']=root
            return value,plan
    raise ServicePaused('HOLD missing metadata or changed source order')


def unframe(raw):
    if isinstance(raw,str):
        match=re.fullmatch(r'\s*```(?:json)?\s*(\{.*\})\s*```\s*',raw,re.S|re.I)
        if match:
            return match[1]
    return raw
