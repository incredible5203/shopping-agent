"""Replay prior transitions and require affirmative evidence for replacement rows."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial50 import *
from market48 import controls,driver,digest,pair
from concurrent.futures import ProcessPoolExecutor
def replay(g):
    m=driver.fresh(BASE)
    raw=m.Loom.property_conflict
    out={}
    # The earlier panel defines the diagnostic population. It is never a runtime feature.
    prior=old.packed('exclusions.json.xz')['rows'][g]
    for k,x in sorted(controls()[g].items()):
        result={}
        for policy in ('record','one','all','closed'):
            seen={}
            events=[]
            def trace(o,i,probe=False):
                v=raw(o,i,probe)
                if probe and v is True:seen[i]=repr(o.full.get(i) or o.rows.get(i))
                if probe or i not in seen or v is True:return v
                same=seen[i]==repr(o.full.get(i) or o.rows.get(i))
                support={}
                for n in range(1,len(o.items)+1):
                    available={}
                    for j in o.named_ids(n):
                        if j not in o.full or o.item_number(j)!=n or not o.buyable(j) or not o.states_needs(j,n):continue
                        p=o.price_of(j)
                        if p is None:continue
                        available[j]=[p,raw(o,j,2)]
                    support[n]=available
                n=o.item_number(i)
                def offered(d):
                    return [j for j,(p,reason) in d.items() if reason is False]
                def complete(d):
                    return bool(offered(d)) and all(reason is not None for p,reason in d.values())
                use=bool(same and not o.msg_used and not o.bound and not o.field_terms and raw(o,i,2) is True and n
                    and (policy=='one' and offered(support[n]) or policy=='all' and all(map(offered,support.values()))
                        or policy=='closed' and all(map(complete,support.values()))))
                events.append(dict(step=o.step,identifier=i,owner=n,support=support,changed=use,same=same,
                    tried=i in o.suggested_edits,remaining=o.left(),calls=o.calls,current=v))
                return True if use else v
            with patch.object(m.Loom,'property_conflict',trace):
                y=driver.normalize(driver.one(m,g,k))
            if policy=='record':
                assert x==y,(g,k)
                assert bool(events)==(k in prior),(g,k)
                if not events:break
            record=pair(g,k,x,y)
            result[policy]=dict(events=events,comparison=record,**({'record':y} if x!=y else {}))
        if result:out[k]=result
    print(g,len(out),Counter((a,v['comparison']['before'],v['comparison']['after']) for d in out.values() for a,v in d.items()),flush=True)
    return out
if __name__=='__main__':
    controls()
    with ProcessPoolExecutor(3) as pool:
        out=dict(zip(driver.PANELS,pool.map(replay,driver.PANELS)))
    write('alternatives.json.xz',dict(control=rel.SHA,rows=out))
