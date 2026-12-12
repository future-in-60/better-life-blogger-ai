"""Private draft probe; never publishes. Reports only allowlisted fields."""
import requests, uuid
API='https://www.googleapis.com/blogger/v3'
SCOPE='https://www.googleapis.com/auth/blogger'

def diagnose(token, blog, save, probe=False, client_id=None):
    report={'checks':{},'probe_requested':probe}; checks=report['checks']
    def call(name,method,url,**kw):
        try:
            r=requests.request(method,url,timeout=30,allow_redirects=False,**kw)
            try: data=r.json()
            except ValueError: data={}
            if not isinstance(data,dict): data={}
            err=data.get('error',{}); err=err if isinstance(err,dict) else {}
            checks[name]={'http_status':r.status_code,'ok':r.ok,'status':err.get('status'),'reasons':[x.get('reason') for x in err.get('errors',[]) if isinstance(x,dict)]}
            save('blogger-diagnostics.json',report)
            return r.ok,data
        except requests.RequestException as e:
            checks[name]={'ok':False,'error':type(e).__name__}; save('blogger-diagnostics.json',report); return False,{}
    h={'Authorization':'Bearer '+token}; base=API+'/blogs/'+blog
    ok,d=call('token_scope','GET','https://oauth2.googleapis.com/tokeninfo',params={'access_token':token})
    if ok:
        checks['token_scope']['blogger_write_scope']=SCOPE in d.get('scope','').split()
        audience=d.get('aud') or d.get('issued_to') or d.get('azp')
        checks['token_scope']['client_matches']=audience==client_id if audience and client_id else None
    ok,d=call('user','GET',API+'/users/self',headers=h)
    if ok: checks['user']['identified']=bool(d.get('id'))
    ok,d=call('blogs','GET',API+'/users/self/blogs',headers=h,params={'fetchUserInfo':'true'})
    if ok:
        items=[x.get('blog',x) for x in d.get('blogUserInfos',d.get('items',[]))]; checks['blogs']['count']=len(items); checks['blogs']['target_found']=any(str(x.get('id'))==blog for x in items)
    ok,d=call('blog_admin','GET',base,headers=h,params={'view':'ADMIN'})
    ok,d=call('blog_user_info','GET',API+'/users/self/blogs/'+blog,headers=h)
    if ok: checks['blog_user_info']['role']=d.get('blog_user_info',d.get('blogUserInfo',{})).get('role')
    call('draft_list','GET',base+'/posts',headers=h,params={'status':'draft','view':'ADMIN','maxResults':1,'fetchBodies':'false'})
    if probe:
        title='PRIVATE API DIAGNOSTIC '+uuid.uuid4().hex[:12]; report['probe_title']=title; save('blogger-diagnostics.json',report)
        ok,d=call('draft_insert','POST',base+'/posts',headers=h,params={'isDraft':'true'},json={'kind':'blogger#post','blog':{'id':blog},'title':title,'content':'Temporary private API diagnostic.'})
        if ok and d.get('id'):
            report['probe_post_id']=str(d['id']); save('blogger-diagnostics.json',report)
            call('draft_delete','DELETE',base+'/posts/'+str(d['id']),headers=h)
        elif not ok: report['cleanup_note']='If insertion timed out, check for the probe title manually.'
    save('blogger-diagnostics.json',report)
    return report
