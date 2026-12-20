"""Run the same independent contracts on proposed changes and adverse alternatives."""
from pathlib import Path
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import json,sys,runpy
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(J/'medals-Codex.py'))
M=A/'v83-plan'
O=runpy.run_path(str(M/'objects-Codex.py'))
G=runpy.run_path(str(M/'contrast-Codex.py'))
Z=runpy.run_path(str(M/'paths-Codex.py'))
def evaluate(job):
    q,a,kind=job
    path=q/f'arms/{a}.py'
    assert path.read_text()==T['build'](a)
    if kind=='slice':rows=R['run'](path,True)
    elif kind=='objects':rows=O['run'](path)
    elif kind=='cancellation':rows=O['C']['run'](path)
    elif kind=='medals':rows=R['run'](path)
    elif kind=='garden':rows=G['run'](path)
    elif kind=='evidence':
        Z['report'].__globals__['T']=T
        rows=Z['report'](q,a)
    elif kind=='stages':rows=stages(path)
    else:raise ValueError(kind)
    (q/f'{kind}-{a}.json').write_text(json.dumps(rows,sort_keys=True))
    return kind,a,len(rows),sum(not r['errors']for r in rows.values())if kind not in ('evidence','stages')else '-'
def stages(path):
    pair=R['H']['F']['load'](str(path))
    cls=pair[0].Loom
    old={n:getattr(cls,n)for n in ('note_reply','record_spending','act','purchase_hold','refusal_stands','cart_basket','whole_cart','approval_context')}
    fields='msg_used step mandate pay_term delivery_term delivery_turn trait_at cancelled_order cancel_pair print_turn reply_failed checkout_blocked'.split()
    def state(ep):return {k:getattr(ep,k,None)for k in fields}
    def watch(n,f):
        def observe(self,*args,**kw):
            log=dict(method=n,before=state(self))
            if n=='note_reply':log['question']=args[3]
            seen.append(log)
            result=f(self,*args,**kw)
            log['after']=state(self)
            if n in ('refusal_stands','purchase_hold'):log['reason']=result
            return result
        return observe
    data={}
    try:
        for n,f in old.items():setattr(cls,n,watch(n,f))
        for name in R['short']:
            seen=[]
            row=R['H']['one'](pair,name,'kit',0,'direct')
            data[name]=dict(row=row,log=seen)
    finally:
        for n,f in old.items():setattr(cls,n,f)
    return data
if __name__=='__main__':
    q=Path(sys.argv[1])
    if len(sys.argv)==2:jobs=[(q,a,'slice')for a in T['arms']]
    else:jobs=[(q,a,k)for a in sys.argv[2:]for k in ['medals','objects','cancellation','garden','stages','evidence']]
    with ProcessPoolExecutor(4)as pool:
        for info in pool.map(evaluate,jobs):print(*info,flush=True)
