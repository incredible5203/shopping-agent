"""Replay own local code with fresh responses in the handoff's simulator."""
from pathlib import Path
import tempfile, sys, json, itertools, re
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants39 import *
D=Path(sys.argv[1]).resolve()
B=D/'iso/fork5/work'
sys.path.insert(0,str(B))
import harness as h
assert Path(h.PACK)==D/'problem_pack'
SC={s['id']:s for s in json.loads((D/'problem_pack/scenarios.json').read_text())['scenarios']}
IDS=list(SC)
def load(arm):
    if arm=='14':
        path=F/'agent_v14.py'
        assert sha(path.read_bytes())=='a945c3f4791db0a8d8bf80d3ef832bf71f0a7e320ebdf0b0c65e882e229daf90'
        return h.load_agent(path,h.Clock(),None)
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/'local.py'
        path.write_text(trial(arm))
        return h.load_agent(path,h.Clock(),None)
def record(m,sid,mode='good',**kwargs):
    r=h.run_one(sid,stub=mode,module=m,keep=True,source=str(A),**kwargs)
    assert not r['crashes'] and r['steps']<=r['max_steps'] and r['messages']<=SC[sid]['message_budget'],r['crashes']
    f=r['final'] or {}
    return dict(case=sid,mode=mode,grade=r['grade'],end=f.get('decision','open'),lines=json.dumps(f.get('lines',{}),sort_keys=True),amount=f.get('total',''),reason=r['reason'],steps=r['steps'],contacts=r['messages'],calls=r['model_calls'],cost=r['stub_cost'],seconds=r['fake_seconds'],events=str(r['events']),observed=r['need_disclosed'],vetoes=json.dumps(r['vetoes'],sort_keys=True),actions=sha(json.dumps([(e['tool'],e['args']) for e in r['log']],sort_keys=True).encode())[:20])
def grid(arm):
    m=load(arm)
    out=[]
    for mode in ('good','degraded','stalled'):
        for sid in IDS:
            row=record(m,sid,mode)
            out.append(dict(arm=arm,**row))
    if arm in ('B','14'):
        data=json.loads((B/('results_snapshot.json' if arm=='B' else 'results_earlier.json')).read_text())
        old={(i['scenario'],i['stub']):i for i in data}
        for r in out:
            if r['mode']=='stalled':continue
            v=old[r['case'],r['mode']]
            assert all(r[x]==v[x] for x in ('reason','grade','steps')) and r['contacts']==v['messages'],(arm,r,v)
    print(arm,Counter((r['mode'],r['grade'],r['end']) for r in out),flush=True)
    return out
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    arms=sys.argv[2:] or ['B','14','X','S','D','L','Q','A','QA','SD','SDL','SDQA','SDLQA','P','T']
    with ProcessPoolExecutor(4) as pool:
        rows=sum(pool.map(grid,arms),[])
    write('stores.csv',rows)
