"""Observe the first attempted commitment and test a smaller question reserve offline."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shop50 import *
def test(a):
    m=shop.f.store.load(a)
    ready=m.Loom.ready_to_ask
    first=m.Loom.shopper_first
    data={}
    for k,z in designs():
        if not k.startswith('short/') or z[5]!=10:continue
        runs={}
        for policy in ('record','six','immediate'):
            events=[]
            def trace(o,kind):
                return dict(kind=kind,step=o.step,left=o.left(),keep=o.limits.ask_keep,contacts=o.msg_used,
                    full=len(o.full),asked=o.asked,process=bool(o.process),request=o.request,free=o.msgs_free())
            def ask(o):
                e=trace(o,'ready')
                e['allowed']=ready(o)
                events.append(e)
                return e['allowed']
            def commit(o,content,calls):
                e=trace(o,'commit')
                e['tools']=[c['function']['name'] for c in calls]
                if policy=='immediate':
                    with patch.object(o.limits,'ask_keep',6),patch.object(m.Loom,'widen',lambda o:None):
                        e['allowed']=first(o,content,calls)
                elif policy=='six':
                    with patch.object(o.limits,'ask_keep',6):e['allowed']=first(o,content,calls)
                else:e['allowed']=first(o,content,calls)
                events.append(e)
                return e['allowed']
            with patch.object(m.Loom,'ready_to_ask',ask),patch.object(m.Loom,'shopper_first',commit):
                d=json.loads(json.dumps(one(m,z)))
            if policy=='record':assert d==reference[k]
            runs[policy]=dict(events=events,record=d)
        data[k]=runs
    for p in ('record','six','immediate'):
        print(a,p,len(data),Counter((r[p]['record']['result']['contacts'],r[p]['record']['result']['end'],r[p]['record']['result']['grade']) for r in data.values()),flush=True)
    return data
if __name__=='__main__':
    init(Path(sys.argv[1]))
    reference=packed('base-B.json.xz')
    write('reserve.json.xz',{a:test(a) for a in ('B',FINAL)})
