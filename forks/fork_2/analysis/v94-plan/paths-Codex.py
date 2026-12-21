"""Observe the actual frozen source and candidate. Match all dynamic records before attribution."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
from multiprocessing import get_context
J=Path(__file__).resolve().parent
M=runpy.run_path(str(J/'matrix-Codex.py'))
A=runpy.run_path(str(J.parent/'v92-plan/paths-Codex.py'))
T,pack,sha=M['T'],M['pack'],M['sha']
snap=A['snap']
def observe(a):
    s=snap(a)
    for name in ('cart_rule','joint_at'):
        if hasattr(a,name):s[name]=json.loads(pack(getattr(a,name)))
    s.update(process_count=len(a.process),event_count=len(a.order_events))
    return s
A['trace'].__globals__['snap']=observe
def run(job):
    n,q=job
    m,cs,ref=M['cases'](n)
    data=M['unpack'](J/f'matrix-{n}-Codex.json.xz')
    b=ref or data['control']
    d=data['delta']['scope94']
    keys={}
    for k in sorted(cs):
        c=cs[k]
        part=(c['script'],c.get('shape',c.get('profile')),bool(M['faults'](c,b[k])),k in d)
        keys.setdefault(part,k)
    fixture=m if 'FIX'in m else dict(m,FIX=m['H']['FIX'])
    out={}
    for arm,path,rows in [('base93',T['F']/'agent_v93.py',b),('scope94',q/'arms/scope94.py',b|d)]:
        assert path.read_text()==T['build'](arm)
        out[arm]=A['trace'](fixture,n,cs,list(keys.values()),path,rows)
    print(n,len(keys),flush=True)
    return n,out
def compare(q):
    f=q/'paths-Codex.json.xz'
    if q!=J:
        with get_context('fork').Pool(3,maxtasksperchild=1)as pool:obs=dict(pool.map(run,[(n,q)for n in M['panels']],chunksize=1))
        f.write_bytes(lzma.compress(pack(obs),preset=3))
    data=M['unpack'](f)
    summary={}
    for n in M['panels']:
        r=data[n]
        assert r['base93'].keys()==r['scope94'].keys()
        pairs=Counter()
        for k,a in r['base93'].items():
            b=r['scope94'][k]
            assert a['answers']==b['answers'] and a['request']==b['request']
            pairs.update(paths=1,writes=int(a['observed']['writes']!=b['observed']['writes']),
                        payment=int(a['observed']['paid']!=b['observed']['paid']),state=int(a['steps']!=b['steps']))
        summary[n]=pairs
    dest=q/'paths-Codex.json'
    result=dict(sha256=sha(f.read_bytes()),counts=summary)
    if q==J:assert json.loads(dest.read_bytes())==result
    else:dest.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':compare(Path(sys.argv[1]).resolve())
