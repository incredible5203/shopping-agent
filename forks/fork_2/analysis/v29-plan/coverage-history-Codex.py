"""Replay 14 archived basket paths. Separate the native grade and the observed owner state."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
H=runpy.run_path(str(HERE.parent/'v28-residual/history-Codex.py'))
R,I=H['R'],H['I']
V28=HERE.parents[1]/'agent_v28.py'
PATCH=runpy.run_path(str(HERE/'coverage-Codex.py'))['change']
PIN=sha256(PATCH(V28.read_text()).encode()).hexdigest()


def snapshot(a,fn,result):
    cart=a.held_cart()
    owners=a.line_owners(cart)
    active=a.needs_now()
    rows=[]
    for n,item in a.numbered():
        needs=[need for k,need in active if k==n]
        seen=a.item_ids(n)
        named=a.named_ids(n)
        pool=a.proven_candidates(n)
        unit=a.price_cap(n)
        def first(i):
            if i not in a.full: return 'detail'
            price=a.price_of(i)
            if price is None: return 'price'
            if not a.review_available(i,item.qty): return 'stock_or_unavailable'
            if unit is not None and price>unit+1e-9: return 'line_cap'
            if a.has_budget() and price*(1 if a.per_item_budget() else item.qty)>a.budget+1e-9: return 'budget'
            if not a.line_proven(i,n): return 'requirement'
            return 'admitted'
        counts=Counter(map(first,named))
        assert counts['admitted']==len(pool)
        outside=[i for i in seen if i not in named and first(i)=='admitted']
        held=[i for i,ns in owners.items() if n in ns]
        proofs=[dict(quantity=cart[i],unique=owners[i]==[n],full=i in a.full,
                     strict=sum(a.need_holds(i,req,True) for req in needs),in_pool=i in pool) for i in held]
        rows.append(dict(owner=n,qty=item.qty,active=len(needs),held=proofs,owned=len(seen),named=len(named),
                         first=counts,otherwise_eligible=len(outside),strict_outside=sum(bool(a.review_listing(i,n,item.qty)) for i in outside)))
    return dict(method=fn,step=a.step,remaining=a.left(),contacts_left=a.msg_limit-a.msg_used,held=len(cart),
                rows=len(a.rows),owners=len(a.items),process=bool(a.process),bound=bool(a.bound),
                budget=a.has_budget(),pick=a.pick_mode,one_short=len(a.items)==len(cart)+1,
                empty=[row['owner'] for row in rows if not row['first']['admitted']],positions=rows,
                result=('veto' if result else 'clear') if fn=='purchase_hold' else len(result or {}))


def study(job):
    archive,arms,cell,index=job
    frozen,ep,disk,rows=list(R['records']('v27',archive,cell))[index]
    key=cell,ep['task']
    gold,label=H['prior'][key],H['labels'][key]
    clock=gold['clock']=='provider estimate'
    rows.sort(key=lambda r:r['call'])
    original=R['replay'](frozen,ep,disk,rows,clock)
    assert original['summary']['exact'] and I['sha'](frozen)==H['M']['M']['PIN']
    out=dict(cell=cell,task=ep['task'],outcome=label['outcome'],credited=label['items'][1],positions=label['positions'],
             misses=label['misses'],arms={})
    observations=[]
    def profile(frame,event,value):
        if event!='return' or frame.f_code.co_name not in ('proven_basket','purchase_hold'): return
        fn=frame.f_code.co_name
        a=frame.f_locals.get('self')
        if a is None or frame.f_code is not getattr(getattr(type(a),fn,None),'__code__',None): return
        clone=object.__new__(type(a))
        for field,v in vars(a).items():
            try: isolated=deepcopy(v)
            except (TypeError,ValueError,AttributeError): isolated=v
            setattr(clone,field,isolated)
        observations.append((clone,fn,value))
    for k,path in arms.items():
        old=sys.getprofile()
        try:
            if k=='base':sys.setprofile(profile)
            result=I['trace'](path,ep,disk,rows,clock,original['states'])
        finally:
            sys.setprofile(old)
        result.pop('states',None)
        if k=='base': assert result==gold['native'], (key,str(result)[:600],str(gold['native'])[:600])
        out['arms'][k]={field:result[field] for field in ('exact','matched','prefix','reason') if field in result}
    out['observations']=[snapshot(*obs) for obs in observations]
    return out


def main(archive,folder):
    paths={'base':V28,'solo':folder/'c.py','combined':folder/'epct.py'}
    pins={k:I['sha'](p) for k,p in paths.items()}
    assert pins['base']==H['PIN'] and pins['solo']==PIN
    jobs=[(archive,paths,k,i) for k,n in [('K6',4),('KE6',4),('smoke-basket',6)] for i in range(n)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(study,jobs))
    assert pins=={k:I['sha'](p) for k,p in paths.items()}
    assert len({(r['cell'],r['task']) for r in rows})==14 and sum(r['positions'] for r in rows)==72
    info=dict(sha256=pins,exact={k:sum(r['arms'][k]['exact'] for r in rows) for k in paths},
              matched_wins={k:sum(r['arms'][k]['exact'] and r['positions']==r['credited'] for r in rows) for k in paths})
    print(json.dumps(info,indent=2))
    (HERE/'coverage-history-Codex.json').write_text(json.dumps(dict(summary=info,episodes=rows),indent=2)+'\n')


if __name__=='__main__':main(*map(Path,sys.argv[1:]))
