"""Pacific-day buckets. All mutations are under budget82.locked()."""
from collections import Counter
from datetime import datetime
from pathlib import Path
import hashlib
import json
import budget82 as b

ROOT=Path('checkpoint/daily8123')
HEAD=ROOT/'head.json'


def require(ok):
    if not ok:
        raise b.QuotaStop('Usage ledger continuity failure')


def day_of(stamp):
    return datetime.fromtimestamp(stamp,b.PACIFIC).date().isoformat()


def bucket(state):
    return dict(stages=state['stages'],models=state.get('models',{}))


def totals(state):
    return {d:sum(x['stages'].values()) for d,x in state['days'].items()}


def validate(state):
    require(HEAD.exists() or state["generation"]==0)
    require(state['days'][state['day']]==bucket(state))
    require(all(sum(row['stages'].values())==sum(row['models'].values()) for row in state['days'].values()))
    require(sum(totals(state).values())==state['baseline']+len(state['reservations']))
    if HEAD.exists():
        h=json.loads(HEAD.read_text())
        require(state['generation']==h['generation'] and state['day']>=h['day']
                and h['sha']==hashlib.sha256(b.LEDGER.read_bytes()).hexdigest())


def migrate(state,seed,digest):
    require(digest==seed['sha'] and state['day']==seed['day'])
    base=sum(seed['stages'].values())
    require(state['models']=={b.PRIMARY:base+len(seed['requests'])})
    counts=Counter(seed['stages'])
    days={state['day']:dict(stages=seed['stages'],models={b.PRIMARY:base})}
    requests={}
    for key,(stamp,stage) in seed['requests'].items():
        date=day_of(stamp)
        require(state['day']<date<=b.today())
        run,n=key.rsplit('/',1)
        require(0<int(n)<=state['runs'][run][0])
        requests[key]=[stamp,stage,b.PRIMARY]
        counts[stage]+=1
        row=days.setdefault(date,dict(stages={},models={b.PRIMARY:0}))
        row['stages'][stage]=row['stages'].get(stage,0)+1
        row['models'][b.PRIMARY]+=1
    require(counts==state['stages'])
    require(sum(x['total'] for x in state['manuscripts'].values())==sum(counts.values()))
    state.update(days=days,baseline=base,reservations=requests,generation=0)
    # The snapshot includes later calls, so replace its mixed aggregate.
    state.update(**days[state['day']])
    return state


def roll(state,day):
    require(day>=state['day'])
    if day!=state['day']:
        current=state['days'].setdefault(day,dict(stages={},models={}))
        state.update(day=day,**current)
        if state['blocked'] in ('local daily budget','provider day quota'):
            state['blocked']=None
            state.pop('last_429',None)
    return state


def commit(state):
    if HEAD.exists():
        h=json.loads(HEAD.read_text())
        require(state.get('generation')==h['generation'] and state['day']>=h['day']
                and h['sha']==hashlib.sha256(b.LEDGER.read_bytes()).hexdigest())
    state['days'][state['day']]=bucket(state)
    validate(state)
    state['generation']+=1
    b.atomic(b.LEDGER,state)
    b.atomic(HEAD,dict(generation=state['generation'],day=state['day'],
                      sha=hashlib.sha256(b.LEDGER.read_bytes()).hexdigest()))


def activate():
    with b.locked():
        raw=b.LEDGER.read_bytes()
        state=json.loads(raw)
        if 'days' not in state:
            require(not HEAD.exists())
            seed=json.loads(Path(__file__).with_name('migration8123.json').read_text())
            digest=hashlib.sha256(raw).hexdigest()
            migrate(state,seed,digest)
            archive=ROOT/(digest+'.json')
            archive.parent.mkdir(exist_ok=True,parents=True)
            if not archive.exists():
                with archive.open('xb') as f:
                    f.write(raw)
            require(archive.read_bytes()==raw)
        else:
            validate(state)
        roll(state,b.today())
        b.run_check(state,"activate")
        b.save(state)
        print('::notice::'+json.dumps(dict(pacific_days=totals(state),current_models=state['models'],
                                           cumulative=sum(totals(state).values()))),flush=True)
