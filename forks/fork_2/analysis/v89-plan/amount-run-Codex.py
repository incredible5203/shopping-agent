"""Re-run v88 and disposable price candidates on fixed local stores under Python 3.12.15 -IB."""
from copy import deepcopy
from collections import Counter
from hashlib import sha256
from pathlib import Path
from multiprocessing import get_context
import sys,runpy,json,lzma
J=Path(__file__).parent
B=Path('forks/fork_2/analysis/v88-plan')
G=runpy.run_path(str(J/'amount-Codex.py'))
R=runpy.run_path(str(B/'veto-run-Codex.py'))
A=R['A']
S=runpy.run_path(str(B/'veto-schedule-Codex.py'))
N=S['R']
norm=lambda x:json.loads(json.dumps(x))
pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
sha=lambda x:sha256(x).hexdigest()
unpack=lambda f:json.loads(lzma.decompress(f.read_bytes()))
def paired(specs):
    out={}
    for k,s in specs.items():
        key='Do not check out if the total exceeds'
        out['checkout/'+k]=s
        if key in s['request']:
            out['pay/'+k]=dict(s,request=s['request'].replace(key,'Do not pay if the total exceeds'))
    return out
def inputs(name):
    R['inputs']('weaving')
    if name=='interrupted':specs=R['inputs']('interrupted')
    elif name=='schedule':specs=S['make']()
    elif name=='envelope':specs=runpy.run_path(str(B/'veto-envelope-Codex.py'))['make']()
    elif name=='novel':return runpy.run_path(str(J/'amount-new-Codex.py'))['make'](A)
    elif name=='stock':return runpy.run_path(str(J/'amount-stock-Codex.py'))['make'](A)
    elif name=='controls':return runpy.run_path(str(J/'amount-controls-Codex.py'))['make'](A)
    else:raise ValueError(name)
    return paired(specs)
def run(task):
    q,name,arm=task
    specs=inputs(name)
    source=q/'arms'/(arm+'.py')
    if name=='schedule':
        pair=N['FIX']['load'](str(source))
        rows={k:N['visit'](pair,c)for k,c in specs.items()}
        for k in list(specs)[::-19]:assert rows[k]==N['visit'](pair,specs[k])
    elif name=='stock':
        rows=runpy.run_path(str(J/'amount-stock-Codex.py'))['execute'](A,source,specs)
    else:rows=A['run_arm']((arm,source,specs))
    (q/f'{name}-{arm}.json').write_bytes(pack(rows))
    print(name,arm,len(specs),sum(not r['errors'] for r in rows.values()),flush=True)
def generate(q,v,arms):
    s=v.read_text()
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode and sys.version_info[:3]==(3,12,15)
    assert sha(s.encode())==G['PIN']
    out={a:s if a=='base'else G[a](s)for a in arms}
    if q is not None:
        w=q/'arms'
        w.mkdir(exist_ok=True,parents=True)
        for a,t in out.items():(w/(a+'.py')).write_text(t)
    return {a:dict(bytes=len(t.encode()),sha256=sha(t.encode()))for a,t in out.items()}
if __name__=='__main__':
    q,v=map(Path,sys.argv[1:3])
    arms=sys.argv[3].split(',')
    panels=sys.argv[4:]
    generate(q,v,arms)
    with get_context('fork').Pool(2)as pool:pool.map(run,[(q,n,a)for n in panels for a in arms],chunksize=1)
