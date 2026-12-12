import json, research as r, concurrent.futures
def probe(pair):
    i,u=pair
    p=r._fetch(u)
    if len(r.units(p))>=3:
        return [i,len(r.units(p)),p[:210]]
with concurrent.futures.ThreadPoolExecutor(8) as pool:
    for k,urls in json.load(open('guides82.json')).items():
        print('::notice::'+k+json.dumps(list(filter(None,pool.map(probe,enumerate(urls))))))
