import os, io, base64, hashlib, requests
from PIL import Image, ImageOps, ImageDraw
from urllib.parse import urlsplit

def illustrate(query,title,mode):
    r=requests.get('https://pixabay.com/api/',params={'key':os.environ['PIXABAY_API_KEY'],'q':query[:100],'image_type':'photo','orientation':'horizontal','safesearch':'true','per_page':10},timeout=25)
    if not r.ok: raise RuntimeError('Pixabay HTTP '+str(r.status_code))
    hits=r.json().get('hits',[])
    if not hits:return None
    hit=hits[0]; url=hit['webformatURL']
    if urlsplit(url).hostname not in ('pixabay.com','cdn.pixabay.com'):return None
    r=requests.get(url,timeout=25);r.raise_for_status()
    im=ImageOps.fit(Image.open(io.BytesIO(r.content)).convert('RGB'),(960,540))
    # Editorial composite rather than a standalone stock original.
    canvas=Image.new('RGB',(960,640),'#183e36');canvas.paste(im,(0,0));d=ImageDraw.Draw(canvas)
    import textwrap
    for i,line in enumerate(textwrap.wrap(title,65)[:3]):d.text((24,550+i*18),line,fill='white')
    d.text((24,615),'THE BETTER LIFE JOURNAL',fill='white')
    buf=io.BytesIO();canvas.save(buf,'JPEG',quality=82);data=buf.getvalue()
    name=hashlib.sha256(data).hexdigest()[:24]+'.jpg';os.makedirs('output',exist_ok=True)
    with open('output/'+name,'wb') as f:f.write(data)
    if mode=='preview':return name,hit
    if os.getenv('IMAGE_HOSTING_APPROVED')!='true':return None
    repo=os.getenv('IMAGE_REPO','future-in-60/better-life-images');path='articles/'+name
    r=requests.put(f'https://api.github.com/repos/{repo}/contents/{path}',headers={'Authorization':'Bearer '+os.environ['IMAGE_REPO_TOKEN'],'Accept':'application/vnd.github+json'},json={'message':'Add editorial illustration','content':base64.b64encode(data).decode()},timeout=30)
    if r.status_code not in (200,201):raise RuntimeError('Image upload HTTP '+str(r.status_code))
    return f'https://raw.githubusercontent.com/{repo}/HEAD/{path}',hit
