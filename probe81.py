"""Run on the Actions network to distinguish reachable guides from untested leads."""
from concurrent.futures import ThreadPoolExecutor
import json
import research as r
from sources81 import enrich

urls = list(dict.fromkeys(u for x in r.catalog()[-2:] for u in enrich(x)['urls']))
def probe(u):
    page = r._fetch(u)
    return len(r.units(page))

with ThreadPoolExecutor(6) as pool:
    counts = list(pool.map(probe, urls))
print('::notice::' + json.dumps({i:n for i,n in enumerate(counts) if n >= 3}))
