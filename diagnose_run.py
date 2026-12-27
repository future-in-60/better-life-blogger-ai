"""Summarise artifact counts without exposing prompts, credentials or excerpts."""
import json
import sys
import os
from collections import Counter
from source_first import institution
from pathlib import Path

root = Path(sys.argv[1])
def read(name, default=None):
    path = root / (name + '.json')
    return json.loads(path.read_text()) if path.is_file() else default
if (root/'pipeline8244.json').exists():
    from pipeline8244 import notices as pipeline_notices
    pipeline_notices(read('pipeline8244'))
if (root/'integrity8243.json').exists():
    from integrity8243 import notices
    notices(read('integrity8243'))


if read('first-pass'):
    print('::notice::'+json.dumps(dict(initial_writing=read('first-pass'))))
if read("write",{}).get("bound89"):
    from writing811 import profile
    print("::notice::"+json.dumps(dict(block_section_words_links_ids=profile(read("write"),read("evidence-checked",[])))))

attempts = read('research-diagnostics', [])
details = [d for a in attempts for d in a.get('details', [])]
summary = dict(
    viability=[(r['guide'],r['coverage'],r['pictures']) for r in read('preflight',[])],
    candidates=[(a.get('guide'),a.get('reachable_institutions'),a.get('approved_excerpts')) for a in attempts],
    checked_coverage=[dict(guide=a.get("guide"),prior=a.get("prior_yield"),reused=d.get("reused"),
                           estimate=a.get("estimate"),basis=a.get("estimate_basis"),
                           restored_pending=d.get("restored_pending"),
                           pending=d.get("pending_count"),verified=d["verified"],institutions=d.get("institutions"),
                           words=d.get("words"),distribution=d.get("distribution"),calls=d.get("calls"))
                 for a in attempts for d in a.get("details",[]) if "verified" in d and "distribution" in d],
    recovery_input=read('recovery-input',{}),
    final_review=({} if read('pause',{}).get('next_stage')=='final-review' else read('review',{})),
    pause=read('pause', {}),
    budget=read('gemini-budget', {}),
    resumed=read('resumed', {}),
    selection=read('selection', {}),
    calls=read('model-calls', {}),
    institutions=sorted({institution(e["url"]) for e in read("write", {}).get("evidence_log", [])}),
    licenses=[p["license"] for p in read("photo-diagnostics", {}).get("photos", [])],
    reused=sum(d.get("reused",0) for d in details),
    hosts=len({e['url'].split('/')[2] for e in read('evidence-checked', [])}),
    title=read('delivery', {}).get('title') or read('write',{}).get('title'),
    cited=len({e['excerpt'] for e in read('write', {}).get('evidence_log', [])}),
    blockers=[str(x)[:150] for x in read('write', {}).get('blockers', [])[:2]],
    photo_rejections=read('photo-diagnostics', {}).get('rejection_counts', {}),
    visual_calls=read("photo-diagnostics", {}).get("visual_calls"),
    visual_checks=read('photo-diagnostics', {}).get('visual_checks'),
    provider_status=Counter(str(x.get('provider'))+' '+str(x.get('http_status')) for x in read('photo-diagnostics', {}).get('searches', [])),
    search_status=Counter(str(x.get('http_status')) for x in read('photo-diagnostics', {}).get('searches', [])),
    photo_errors=read('photo-diagnostics', {}).get('errors', [])[:1],
    files=len(list(root.glob('*.json'))),
    attempts=len(attempts),
    reachable=max((a.get('reachable_institutions', 0) for a in attempts), default=0),
    failures=Counter(d.get('reason') for d in details if d.get('reason')).most_common(5),
    evidence=len(read('evidence-checked', [])),
    words=read('quality', {}).get('words'),
    photos=read('photo-status', {}).get('photos'),
    status=read('delivery', {}).get('status') or read('write', {}).get('status'),
    error=read('execution-error', {}).get('type'),
)
# GitHub truncates large annotations. Full mappings remain in the artifact.
summary['final_review'].pop('claims',None)
if 'blockers' in summary['final_review']:
    summary['final_review']['blockers']=[str(b)[:240] for b in summary['final_review']['blockers'][:5]]
for attempt in attempts:
    print('::notice::'+json.dumps({'research_candidate':{k:attempt.get(k) for k in
        ('guide','category','question','approved_excerpts','pictures','usable','reason')}}))
summary['overlap_count']=len(read('overlaps',[]))
stock=os.getenv('RESEARCH_STOCK')=='true'
if stock:
    from queue87 import CATEGORIES
    counts=read('research-stock')
    delivery=read('delivery',{})
    valid=(os.getenv('EDITOR_MODE')=='AUTO' and os.getenv('DELIVERY')=='preview'
           and summary['status']=='RESEARCH ONLY' and delivery.get('blogger_write_attempted') is False
           and not (root/'write.json').exists() and not (root/'article.html').exists()
           and isinstance(counts,dict) and set(counts)==set(CATEGORIES)
           and all(type(v) is int and 0<=v<=3 for v in counts.values()))
    if not valid:
        print('::notice::'+json.dumps(dict(stock_error=summary['error'],status=summary['status'],pause_kind=summary['pause'].get('kind'))))
        sys.exit('Invalid research-only result')
    print('::notice::'+json.dumps(dict(live_stock_checked=counts,restoration=read('queue-restored'))))
    for label,record in [('catalog818',read('catalog818',{})),
                         ('full_inventory',read('../checkpoint/evidence818/catalog-check',{}))]:
        if record:
            print('::notice::'+json.dumps({label:{k:v for k,v in record.items() if k!='urls'}}))
coverage=summary.pop('viability')
def compact():
    return json.dumps(summary,separators=(',',':'))
if len(compact())>3900:
    for key in ('tokens','starts','outages','stages'):
        summary['budget'].pop(key,None)
    for key in ('resumed','provider_status','search_status','photo_errors','failures'):
        summary.pop(key,None)
if len(compact())>3900:
    summary['final_review']={k:v for k,v in summary['final_review'].items() if k in ('status','rejected')}
    summary.pop('recovery_input',None)
print('::notice::'+compact())

# Emit only fixed error codes and numeric slot IDs, never wire data or excerpts.
for journal in sorted(root.glob('patch824-*.json')):
    row=read(journal.stem,{}).get('data',{})
    if row.get('schema')=='p-only-8247':
        import re
        from scope82411 import GUIDE
        codes={k:v for k,v in row.get('errors',{}).items()
               if re.fullmatch(r'p[0-9]+',k) and v in set(GUIDE) | {
                   'malformed_json','invalid_root_type','duplicate_patch_key','missing_patch_key',
                   'unexpected_patch_key','invalid_patch_type','empty_patch','forbidden_markup',
                   'assembly_failed','truncated_response','scope_mismatch','unsupported_quantity',
                   'unsupported_duration','unsupported_unit','unsupported_population','unsupported_range'}}
        print('::notice::'+json.dumps(dict(patch8247=codes,
              source_ids={k:row['slots'][k]['source_id'] for k in codes
                          if isinstance(row.get('slots',{}).get(k,{}).get('source_id'),int)},round=row['round'],remaining=row['remaining'])))

# Keep recovery and accounting visible even if GitHub truncates the full summary.
if (root/'recovery-input.json').exists():
    budget=summary['budget']
    print('::notice::'+json.dumps(dict(
        recovery=summary['recovery_input'],progress=read('recovery-progress',{}),
        run_calls=budget.get('run_calls'),day_total=sum(budget.get('stages',{}).values()),
        pause=summary['pause'],words=summary['words'],cited=summary['cited'],
        verified=summary['evidence'],photos=summary['photos'])))

if summary['status']=='NO_READY':
    if (os.getenv('READY_ONLY')!='true' or os.getenv('EDITOR_MODE')!='AUTO' or
            os.getenv('DELIVERY')!='preview' or read('delivery',{}).get('blogger_write_attempted') is not False
            or (root/'write.json').exists() or (root/'article.html').exists()):
        sys.exit('Invalid NO_READY result')
    sys.exit(0)
if stock:
    sys.exit(0)

for i in range(0,len(coverage),6):
    print('::notice::'+json.dumps(dict(viability=coverage[i:i+6]),separators=(',',':')))

if sys.argv[1]=='output' and __import__('os').getenv('EDITOR_MODE') in ('AUTO','WRITE'):
    if (summary['status']=='HOLD' and read('delivery',{}).get('pending_inspect') is True
            and __import__('os').getenv('EDITOR_MODE')=='AUTO'):
        sys.exit(0)
    if summary['status'] not in ('PREVIEW READY','draft requested'):
        sys.exit('Article did not pass all gates')
