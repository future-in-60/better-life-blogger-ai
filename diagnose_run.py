"""Summarise artifact counts without exposing prompts, credentials or excerpts."""
import json
import sys
from collections import Counter
from pathlib import Path

root = Path(sys.argv[1])
def read(name, default=None):
    path = root / (name + '.json')
    return json.loads(path.read_text()) if path.is_file() else default

attempts = read('research-diagnostics', [])
details = [d for a in attempts for d in a.get('details', [])]
summary = dict(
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
print('::notice::' + json.dumps(summary))
