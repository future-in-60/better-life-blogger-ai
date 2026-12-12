import os,json
from main import request,save,BLOG
from blogger_diagnostic import diagnose
token=request('POST','https://oauth2.googleapis.com/token',data={k:os.environ['GOOGLE_'+k.upper()] for k in ['client_id','client_secret','refresh_token']}|{'grant_type':'refresh_token'}).json()['access_token']
report=diagnose(token,BLOG,save,probe=False,client_id=os.environ['GOOGLE_CLIENT_ID'])
print('::notice::'+json.dumps(report))
