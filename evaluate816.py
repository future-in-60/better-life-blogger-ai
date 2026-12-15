"""Offline only. Historical outcomes and controlled ranking probes are separate."""
import json
from pathlib import Path


def history():
    return json.loads(Path(__file__).with_name('history816.json').read_text())


def enough(c):
    return c['verified']>=15 and c['institutions']>=3 and c['words']>=180


def stats(version):
    rows=[r for r in history() if r['version']==version and not r['recovery']]
    observed=[c for r in rows for c in r['coverage']]
    return dict(runs=len(rows),approved=sum(r['approved'] for r in rows),
                supplied=sum(any(map(enough,r['coverage'])) for r in rows),
                calls=sum(r['requests'] for r in rows),missing=sum(not r['coverage'] for r in rows),
                observations=len(observed),usable=sum(map(enough,observed)))


def comparisons():
    """Run the original portfolio functions with identical mocked forecast inputs."""
    import subprocess
    import os
    from unittest.mock import patch
    import research893
    from types import ModuleType
    versions={}
    for rev in ('6a00217','8421895'):
        src=subprocess.check_output(['git','show',rev+':research893.py'],cwd=Path(__file__).resolve().parent)
        mod=ModuleType('baseline')
        exec(compile(src,rev,'exec'),mod.__dict__)
        versions[rev]=mod
    versions['816']=research893
    # Synthetic scheduling probes, not production snapshots. No outcomes or
    # article identifiers are passed to the scoring functions.
    def case(n,org,depth,**kw):
        return dict(dict(verified=n,institutions=org,possible=True,remaining=60,
                         pending=0,potential_orgs=5,practical_orgs=3,direct_orgs=depth,
                         sufficient=n>=15 and org>=3,estimated_requests=0 if n>=15 else 2),**kw)
    probes={
        'verified before depth':(case(15,3,0),case(13,3,3)),
        'audit before fresh search':(case(11,3,1,pending=6,one_audit_possible=True),case(13,3,3)),
        'multi-host action vs weak prior':(case(0,0,3),case(8,3,1,prior=dict(audited=40,conversion=.1))),
        'affordable gap':(case(12,3,2),case(13,3,3,estimated_requests=9,slots=4)),
        'sparse fallback':(case(4,2,1),case(0,0,0,possible=False))}
    with patch.dict(os.environ,GITHUB_ACTIONS='false'):
        for label,pair in probes.items():
            items=[dict(question=str(i),live85={},usable=3,candidates85=[1]*6) for i in range(2)]
            with patch('targeted884.potential',side_effect=lambda q,p:pair[int(q)]),patch('discovery813.replenish',side_effect=lambda _,c,s:c),patch('ready815.strength',side_effect=lambda _,c:(c['direct_orgs'],12)):
                yield label,{k:mod.portfolio(items)[0]['question']=='0' for k,mod in versions.items()}


if __name__=='__main__':
    import sys
    def offline(event,args):
        if event in ('socket.connect','socket.getaddrinfo'):
            raise AssertionError('offline only')
    sys.addaudithook(offline)
    for version in ('813','814','815'):
        print(version,stats(version))
    for result in comparisons():
        print(result)
