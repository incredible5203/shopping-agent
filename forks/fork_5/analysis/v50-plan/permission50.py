"""Observe the full authority path without changing a message, dispatch or stored fact."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shop50 import *
def state(o):
    return dict(held=getattr(o,'held_topic',False),cancelled=o.order_cancelled,used=o.msg_used,limit=o.msg_limit,
        reserve=o.reserve,receipt=bool(o.gate_ok),turn=getattr(o,'approval_turn',None),step=o.step,
        active=[list(i.told) for i in o.items],musts=[list(i.musts) for i in o.items],
        duties=[r['step'] for r in o.process if r['when']=='order'])
def run(a):
    data={}
    m=shop.f.store.load(a)
    for c in study.cases():
        if c[0]!='permission' or c[1]>=6:continue
        obs=[]
        def observe(fn,original):
            def record(o,*args,**kw):
                watched=fn!='note_seen' or args[1]==o.roles.get('ask')
                if not watched:return original(o,*args,**kw)
                before=state(o)
                result=original(o,*args,**kw)
                obs.append(dict(fn=fn,before=before,after=state(o),value=result if fn=='turn_open' else None))
                return result
            return record
        with contextlib.ExitStack() as stack:
            for fn in ('note_seen','hear_answer','finish','turn_open','decline_now','keep_receipt'):
                stack.enter_context(patch.object(m.Loom,fn,observe(fn,getattr(m.Loom,fn))))
            r=study.one(m,c)
        ref=control[key(c)]
        assert json.loads(json.dumps(r))==ref
        data[key(c)]=dict(events=obs,sha256=digest(r))
    print(a,len(data),Counter((e['after']['held'],e['after']['cancelled'],e['after']['reserve']) for x in data.values() for e in x['events'] if e['fn']=='note_seen'),flush=True)
    return data
if __name__=='__main__':
    init(Path(sys.argv[1]))
    control=old.packed('full-ACR.json.xz')
    b=run('B')
    assert b==run(FINAL)
    write('authority.json.xz',b)
