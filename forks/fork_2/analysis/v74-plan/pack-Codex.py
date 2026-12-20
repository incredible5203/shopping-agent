"""Use the verified handoff simulator with the local fork_2 candidate. No winner programs."""
from pathlib import Path
import json,sys
W=Path(sys.argv[1]).resolve()
K=W.parent
B=W/'iso/fork2/work'
F=Path('forks/fork_2')
sys.path.insert(0,str(B))
import harness as h
import lab2 as lab
def use(arm):
    if arm in ('v48','v73'):
        src=F/('agent_'+arm+'.py')
        assert src.read_bytes()==(B.parent/('snapshot.py' if arm=='v73' else 'earlier.py')).read_bytes()
    else:src=K/'arms'/(arm+'.py')
    h.SNAP=str(src.resolve())
def run(arm,stubs=None,patch=None):
    use(arm)
    model=h.load(patch)
    rows=[]
    for stub in stubs or h.STUBS:
        for sid in h.ALL:
            r=h.run(sid,stub,mod=model)
            assert r['testable'] and not r['_err'],r['_err']
            log=r['_bus'].sess.log
            row={k:r[k]for k in ('scenario','stub','grade','final','steps','messages','model_calls','errors','cost','events','reason')}
            row['acts']=[[o['tool'],o['args']]for o in log]
            rows.append(row)
            model._instances.clear()
    return rows
def reference(arm,rows):
    files=['snapshot'] if arm=='v73' else ['earlier','earlier_extra']
    past={(r['stub'],r['scenario']):r for f in files for r in json.loads((B/('results_'+f+'.json')).read_bytes())}
    assert len(rows)==len(past)==138
    for r in rows:
        old=past[r['stub'],r['scenario']]
        assert all(r[k]==old[k]for k in ('grade','final','steps','messages','model_calls')),(r,old)
if __name__=='__main__':
    arm=sys.argv[2]
    if arm=='claude':
        choices=['total_names','qty_amount','quote','lower','may_go','reapprove','list1','askq1','quote+lower+may_go+reapprove+list1+askq1']
        results={k:run('v73',['good','wrong_loop'],lab.combine(k.split('+')))for k in choices}
    else:
        results=run(arm)
        if arm in ('v48','v73'):reference(arm,results)
    print(json.dumps(results,sort_keys=True,separators=(',',':')))
