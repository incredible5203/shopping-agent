"""Show what the program could see before the first diverging call, edit and approval."""
from pathlib import Path
import sys,contextlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial28 import *

CASES={'review28':('yes/0/1/pair','no/0/0/one','empty/1/1/pair','above/1/0/one'),
       'rank28':('cheaper/1/0/pair','above/1/0/one','partial/0/0/one','stock/1/1/one'),
       'fee28':('normal/0/1/pair','additional/0/1/one','operator/0/0/one','declined/1/0/pair','reversed/1/1/one'),
       'money28':('marked/0/0','default/0/0','words/1/1','fee/1/0'),
       'border28':('empty/0/0/one','unknown/1/0/pair','duplicate/1/0/one')}

def one(a,g,key):
    events=[]
    def snapshot(self):
        return [self.step,self.left(),self.tail(),self.msg_used,None in self.page_gap,
                sorted(x for x in self.page_gap if isinstance(x,str)),self.page_paid or '',self.cart_touched]
    def event(name,fn):
        def measured(self,*args,**kwargs):
            before=snapshot(self)
            ev=dict(method=name,before=before)
            events.append(ev)
            if name=='act':ev.update(tool=args[0],args=deepcopy(args[1]))
            if name=='take_fit':ev.update(proposal=deepcopy(args[0]))
            value=fn(self,*args,**kwargs)
            ev['after']=snapshot(self)
            if name=='act':
                ev.update(dispatched=self.step!=before[0],hold=self.dispatch_hold)
            if name=='tools_kept':
                ev['permitted']=value[1] is None or self.roles.get('search') in value[1]
            if name=='take_fit':ev['accepted']=[[n if isinstance(n,(int,float)) and n!=float('inf') else None,i] for n,i in args[2]]
            return value
        return measured
    with contextlib.ExitStack() as stack:
        for name in ('act','pick_pages','tools_kept','take_fit'):
            stack.enter_context(patch.object(a.Loom,name,event(name,getattr(a.Loom,name))))
        if g=='money28':v=money28.one(a,key)
        elif g=='fee28':v=fee28.one(a,g,key)
        else:v=cases28.one(a,g,key)
    return normalize(v),events
def study(arm):
    a=fresh(variant(arm))
    results={}
    for g,cases in CASES.items():
        rows=get(arm,g)
        for key in cases:
            v,events=one(a,g,key)
            assert v==rows[key],(g,key)
            results[g+'/'+key]=dict(result=v['result'],actions=v['actions'],events=events)
    return results
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    pinned()
    data={a:study(a) for a in ('v27',FINAL)}
    check('evidence.json.xz',data,'--record' in sys.argv)
    print('Verified',sum(map(len,data.values())),'instrumented episodes')
