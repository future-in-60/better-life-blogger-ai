"""Finish preview assets without sending previously approved photos to Gemini."""
from pathlib import Path
import html,json
from budget82 import atomic
from photos import add_photos
from photo_test import visual_verify
from recovery85 import retained
from resilience import ServicePaused
from verify_preview import verify

def finish(draft,selection,originals,excluded,folder):
    out=Path('output')
    title=draft['title']
    extra=next((t['photos85'] for t in json.loads(Path('tasks82.json').read_text()) if t['guide']==selection['guide'] and 'photos85' in t),[])
    if selection['guide']=='conflict':
        extra=['couple discussion','couple conversation','couple arguing','married couple','couple sitting','couple talking','couple walking','couple bench','talking couple','couple park','man woman talking','couples therapy','young couple']
    if 'tantrum' in title.lower():
        extra=['tantrum','crying toddler','temper tantrum','child crying','upset child',
               'mother comforting','father comforting','hugging child','toddler crying',
               'crying children','parent hugging','crying boy','crying girl','mother toddler',
               'father toddler','child upset','mother hugging','father hugging']+extra
    if 'tantrum' in title.lower() and len(originals)==2:
        extra=['crying','toddler','toddler mother','toddler father','child tears','child hug',
               'parent child','mother child','mother daughter','father daughter','father son',
               'child hugging','mother son','toddler playing','child comfort','child upset']+extra
    if 'breathing' in title.lower():
        extra=['meditation','breathing exercises','meditating','mindfulness','yoga meditation',
               'deep breathing','pranayama','meditation posture','relaxation','breathing']+extra
    previous=folder/'photos'
    if (previous/'records.json').exists():
        saved=json.loads((previous/'records.json').read_text())
        if len(saved)>len(originals):
            originals=list(retained(previous,saved))
            if selection['guide']=='loneliness':
                # The broad location queries already ran. Prefer interactions on resume.
                extra=[]
    def persist(records):
        previous.mkdir(parents=True,exist_ok=True)
        for m in records:
            dest=previous/m['src']
            if not dest.exists():
                with dest.open('xb') as f:
                    f.write((out/m['src']).read_bytes())
        atomic(previous/'records.json',records)
    body,count=add_photos(draft['body'],title,'preview',verifier=visual_verify,retained=originals,
                          excluded=excluded,extra=extra,on_approved=persist)
    atomic(out/'photo-status.json',dict(photos=count,retained=len(originals)))
    if count!=3:
        raise ServicePaused('Missing approved photos: '+str(3-count))
    (out/'article.html').write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+html.escape(title)+'</title><meta name="description" content="'+html.escape(draft['description'])+'"></head><body><article><h1>'+html.escape(title)+'</h1>'+body+'</article></body></html>')
    atomic(out/'delivery.json',dict(status='PREVIEW READY',category=selection['category'],title=title,description=draft['description'],photos=3,blogger_write_attempted=False,html='article.html',local_images=True))
    from queue87 import stage
    stage(out)
    verify(out)
