import json

def write_article(generate, rules, context):
    evidence=context['checked_source_excerpts']
    indexed=[dict(e,id=i) for i,e in enumerate(evidence)]
    payload=json.dumps(dict(context,checked_source_excerpts=indexed),ensure_ascii=False)
    meta=generate(rules+'\nThis stage overrides the full WRITE output format above. WRITE metadata ONLY. Return title, description (max 160 characters), category, status, blockers, overlap_url. Do not return body.\n'+payload,'metadata')
    if meta['status']!='READY FOR REVIEW' or meta['blockers'] or meta.get('overlap_url'): return dict(meta,status='HOLD')
    draft=generate(rules+'\nThis stage overrides the full WRITE output format above. WRITE body ONLY. Return body (HTML), evidence_log (list of objects with claim and integer source_id from supplied evidence), status, blockers. Use source URLs near claims. Do not repeat metadata.\n'+payload+'\nMetadata: '+json.dumps(meta),'body')
    result=dict(meta,question=context['brief'],body=draft.get('body',''),evidence_log=[])
    result['blockers']=meta['blockers']+draft['blockers']; result['status']=draft['status']
    for c in draft.get('evidence_log',[]):
        i=c['source_id']
        if not 0<=i<len(evidence):
            result['blockers'].append('Unknown evidence ID'); result['status']='HOLD'; continue
        e=evidence[i]; result['evidence_log'].append(dict(claim=c['claim'],url=e['url'],excerpt=e['excerpt']))
    return result
