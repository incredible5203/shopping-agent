"""Diagnostic interventions at the property check. Never load these wrappers in a release."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial49 import *
from market48 import controls,driver,digest,pair
def replay(g):
    m=driver.fresh(BASE)
    raw=m.Loom.property_conflict
    out={}
    for k,x in sorted(controls()[g].items()):
        result={}
        for policy in ('record','repeat','remember'):
            seen={}
            events=[]
            def trace(o,i,probe=False):
                v=raw(o,i,probe)
                if probe and v is True:
                    seen[i]=(int(probe),repr(o.full.get(i) or o.rows.get(i)))
                if not probe and i in seen and v is not True:
                    origin,stored=seen[i]
                    same=stored==repr(o.full.get(i) or o.rows.get(i))
                    checked=raw(o,i,2) if same and policy=='repeat' else None
                    apply=policy=='remember' or checked is True
                    events.append(dict(id=i,probe=origin,same=same,ordinary=v,repeated=checked,ranked=bool(o.ranked),
                        messages=o.msg_used,bound=bool(o.bound),fields=bool(o.field_terms),step=o.step,changed=apply))
                    if apply:return True
                return v
            with patch.object(m.Loom,'property_conflict',trace):
                y=driver.normalize(driver.one(m,g,k))
            if policy=='record':
                assert x==y,(g,k)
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
    write('exclusions.json.xz',dict(control=rel.SHA,rows=out))
