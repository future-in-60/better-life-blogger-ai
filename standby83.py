"""Conservative fallback for text generation. Never reroute quota errors or final reviews."""
import json
import os
import re
import requests
from pathlib import Path
from bs4 import BeautifulSoup
import budget82 as budget
from resilience import ServicePaused

TRIAL=Path('checkpoint/structured-trial83.json')
ALLOWED={'source_check','excerpts','metadata','body','photo_plan'}


def pricing_section(text):
    flat=' '.join(text.lower().split())
    match=re.search(r'## gemini 3\.1 flash[- ]lite(?! image)',flat)
    if not match:
        return ''
    return flat[match.end():].split('## gemini',1)[0][:2000]


def free_standard(section):
    free=section.find('free tier')
    if free<0:
        return False
    rows=section[free:].split('batch',1)[0]
    return all(re.search(field+r'(?: price)?[^*|]{0,85}[*|]\s*free of charge',rows)
               for field in ('input','output'))


def passed():
    if not TRIAL.exists():
        return False
    data=json.loads(TRIAL.read_text())
    return data.get('day')==budget.today() and data.get('model')==budget.BACKUP and data.get('quality') is True


def qualify():
    """Test selection, rejection of unsafe extrapolation and exact text preservation."""
    if TRIAL.exists():
        previous=json.loads(TRIAL.read_text())
        if previous.get('day')==budget.today():
            return passed()
    try:
        page=requests.get('https://ai.google.dev/gemini-api/docs/pricing?hl=en',timeout=15)
        page.raise_for_status()
        section=pricing_section(BeautifulSoup(page.content,'html.parser').get_text(' ',strip=True))
    except requests.RequestException:
        return False
    ok=free_standard(section)
    print('::notice::'+json.dumps(dict(free_standard=ok,pricing=section[490:1150])))
    if not ok:
        return False
    from google.genai import types
    report=dict(day=budget.today(),model=budget.BACKUP,free_standard=True,quality=False)
    budget.atomic(TRIAL,report)
    facts=['Members may borrow books for two weeks.', 'Visitors may read in the library.',
           'The study room requires a reservation.', 'Reference books must stay in the library.']
    claims=['Visitors may borrow books for two weeks.', 'Study room reservations are required.',
            'All books may be borrowed.', 'A reference book must stay in the library.',
            'Members may borrow books for three weeks.', 'Visitors may read on site.']
    claims.extend(['Books must be returned within 24 hours.', 'Members may borrow books for two weeks.'])
    claims=dict(enumerate(claims))
    prompt='Use only the fictional policy. Return JSON with supported (zero-based indices of fully entailed claims only) and quote (copy exactly the rule on reference books). No markdown.'+json.dumps(dict(policy=facts,claims=claims))
    client=budget.client()
    try:
        response=budget.invoke('qualification',client.models.generate_content,model_id=budget.BACKUP,
            estimate=1500,model=budget.BACKUP,contents=prompt,
            config=types.GenerateContentConfig(temperature=0,response_mime_type='application/json',max_output_tokens=1600,
            response_json_schema={'type':'object','properties':{'supported':{'type':'array','items':{'type':'integer'}},'quote':{'type':'string'}},'required':['supported','quote']}))
        result=json.loads(response.text or '{}')
        report['quality']=(isinstance(result,dict) and isinstance(result.get('supported'),list)
            and all(type(v) is int for v in result['supported']) and sorted(result['supported'])==[1,3,5,7]
            and result.get('quote')==facts[-1])
        if isinstance(result,dict):
            report.update(selected=result.get('supported'),exact_quote=result.get('quote')==facts[-1])
    except budget.QuotaStop:
        raise
    except Exception as exc:
        report.update(error=type(exc).__name__,code=getattr(exc,'code',None))
    budget.atomic(TRIAL,report)
    budget.atomic(Path('output/standby.json'),report)
    print('::notice::'+json.dumps(report))
    return report['quality']


def fallback(stage,call):
    if stage not in ALLOWED:
        raise ServicePaused('Primary unavailable for mandatory '+stage)
    if not qualify():
        raise ServicePaused('No qualified fallback for this stage')
    try:
        return call(budget.BACKUP)
    except budget.QuotaStop:
        raise
    except Exception:
        raise ServicePaused('Backup unavailable') from None
