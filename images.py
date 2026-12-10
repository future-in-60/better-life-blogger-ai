import os, io, base64, hashlib, requests, textwrap
from PIL import Image, ImageDraw, ImageFont

def illustrate(query,title,mode,variant=0):
    # Original editorial graphics: no stock redistribution or third-party hotlinking.
    palette=[('#183e36','#b9c9a9'),('#344b62','#c5d9e8'),('#60483d','#e8cba7'),('#414d36','#dce4b8')]; bg,accent=palette[(int(hashlib.sha256(query.encode()).hexdigest()[:4],16)+variant)%4]
    canvas=Image.new('RGB',(960,540),bg); d=ImageDraw.Draw(canvas)
    for j in range(4): d.arc((650+j*25,270+j*15,1100+j*25,720+j*15),180,300,fill=accent,width=2)
    fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    try: font=ImageFont.truetype(fontpath,40); small=ImageFont.truetype(fontpath,20)
    except OSError: font=small=ImageFont.load_default()
    d.rounded_rectangle((35,35,925,505),radius=25,outline=accent,width=3)
    d.text((70,75),'THE BETTER LIFE JOURNAL',font=small,fill=accent)
    for i,line in enumerate(textwrap.wrap(title,35)[:6]):d.text((70,150+i*49),line,font=font,fill='#fff9eb')
    buf=io.BytesIO();canvas.save(buf,'JPEG',quality=85);data=buf.getvalue()
    name=hashlib.sha256(data).hexdigest()[:24]+'.jpg';os.makedirs('output',exist_ok=True)
    with open('output/'+name,'wb') as f:f.write(data)
    hit={'tags':title,'user':'The Better Life Journal','original':True}
    if mode=='preview':return name,hit
    repo=os.getenv('IMAGE_REPO','future-in-60/better-life-images');path='articles/'+name
    api=f'https://api.github.com/repos/{repo}/contents/{path}'
    headers={'Authorization':'Bearer '+os.environ['IMAGE_REPO_TOKEN'],'Accept':'application/vnd.github+json'}
    r=requests.get(api,headers=headers,timeout=30)
    if r.status_code==404:
        r=requests.put(api,headers=headers,json={'message':'Add original editorial graphic','content':base64.b64encode(data).decode()},timeout=30)
        if r.status_code not in (200,201):raise RuntimeError('Image upload HTTP '+str(r.status_code))
    elif r.status_code!=200:raise RuntimeError('Image lookup HTTP '+str(r.status_code))
    src=f'https://raw.githubusercontent.com/{repo}/HEAD/{path}'
    r=requests.get(src,timeout=30)
    if not r.ok or not r.headers.get('Content-Type','').startswith('image/'):raise RuntimeError('Public image verification failed')
    return src,hit
