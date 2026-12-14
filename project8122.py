"""Read-only identity check. Never log Google URLs, credentials or raw errors."""
import hashlib
import hmac
import os
import re
import requests
from resilience import ServicePaused

EXPECTED='32f26dd5ec6edbb8f5359f7bc00b4af0175ebf69ce79ad3ccf3d127837ff835e'


def verify(token):
    key=os.getenv('GEMINI_API_KEY')
    if not key:
        raise ServicePaused('Missing primary credential')
    reference=os.getenv('GEMINI_VERIFIED_PROJECT_KEY')
    if reference:
        if not hmac.compare_digest(key.encode(),reference.encode()):
            raise ServicePaused('Project reference mismatch')
        return 'project_reference'
    headers={'Authorization':'Bearer '+token}
    def read(endpoint,stage,**kwargs):
        try:
            response=requests.get(endpoint,headers=headers,timeout=15,allow_redirects=False,**kwargs)
            if response.status_code!=200:
                raise ServicePaused('Project verification '+stage+' HTTP '+str(int(response.status_code)))
            value=response.json()
            if isinstance(value,dict):
                return value
        except (requests.RequestException,ValueError,TypeError):
            pass
        raise ServicePaused('Project verification unavailable: '+stage) from None

    # Only use Google's authenticated key lookup endpoint. Its response names
    # the owning project by number, not by the operator-facing project ID.
    lookup=read('https://apikeys.googleapis.com/v2/keys:lookupKey','lookup',
                params={'keyString':key})
    parent=lookup.get('parent')
    if not isinstance(parent,str) or not re.fullmatch(r'projects/[0-9]+',parent):
        raise ServicePaused('Missing project number')
    project=read('https://cloudresourcemanager.googleapis.com/v3/'+parent,'identity')
    digest=hashlib.sha256(str(project.get('projectId','')).encode()).hexdigest()
    if project.get('name')!=parent or not hmac.compare_digest(EXPECTED,digest):
        raise ServicePaused('Project identity mismatch')
    return 'google_lookup'
