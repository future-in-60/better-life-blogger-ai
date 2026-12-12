import json,pathlib
for root in pathlib.Path('prior').glob('*'):
 for p in root.glob('*.json'):
    if p.stem not in ['blogger-diagnostics','http-diagnostics','execution-error']: continue
    d=json.loads(p.read_text())
    for name,fields in d.get('checks',{'http':d}).items():
        print('::notice::'+root.name+' '+name+' '+json.dumps({k:fields[k] for k in ('http_status','status','reasons','detail_reasons','method','role','blogger_write_scope','code') if k in fields}))
