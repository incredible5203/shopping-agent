"""Observe the unmodified transaction path. Contrast a bounded retry with identical first and second refusals."""
from pathlib import Path
from itertools import product
from functools import lru_cache
import sys,runpy,json,inspect
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
N=A/'v81-plan'
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(N/'links-Codex.py'))
W=runpy.run_path(str(J/'workshop-Codex.py'))
P=R['P']
one=T['one']
def retry(pair):
    # Reuse the instrumented pack store, changing only the duration of the write failure.
    src=inspect.getsource(P['one'])
    env=dict(P)
    src=one(src,"[(sku,'any')]","[(sku,i)for i in failures]")
    src=one(src,"expected,authorized,now,states,len(turns))","expected,can_buy,396,states,len(turns),True)")
    src=src[:src.index("    if mode=='partial':\n        #")] + src[src.index("    return dict(initial="):]
    src=one(src,'expected=store.cart.copy()',"expected=lines if can_buy else {goods[0][0]:1}")
    exec(compile(src,'<retry duration>','exec'),env)
    cls=pair[0].Loom
    original=cls.cart_basket
    out={}
    def capped(self,*args,**kwargs):
        if self.failed_edits>=2:return False
        return original(self,*args,**kwargs)
    try:
        for route,reverse,repeat in product(('direct','finish'),(0,1),(1,2,3)):
            env.update(failures=['any']if repeat==3 else list(range(1,repeat+1)),can_buy=repeat<3)
            for name,method in [('existing',original),('cap',capped)]:
                cls.cart_basket=method
                row=env['one'](pair,'partial',route,False,reverse)
                key=f'{route}/{reverse}/{repeat}/{name}'
                out[key]=dict(public=row['public'],errors=row['errors'])
    finally:cls.cart_basket=original
    return out
def trace(path):
    pair=W['F']['load'](str(path))
    cls=pair[0].Loom
    names=['note_reply','record_spending','purchase_hold','whole_cart','fill_facts','cart_basket']
    old={name:getattr(cls,name)for name in names}
    def state(ep):
        return [ep.msg_used,ep.mandate,getattr(ep,'pay_term',None),getattr(ep,'delivery_turn',None),
                getattr(ep,'delivery_term',None),bool(ep.cancelled_order),getattr(ep,'reply_failed',False),
                getattr(ep,'checkout_blocked',''),ep.step]
    def watch(name):
        def invoke(self,*args,**kw):
            entry=dict(name=name,before=state(self))
            if name=='note_reply':entry['question']=args[3]
            if name=='record_spending':entry['source']=args[1]
            seen.append(entry)
            result=old[name](self,*args,**kw)
            entry['after']=state(self)
            if name=='purchase_hold':entry['reason']=result
            return result
        return invoke
    out={}
    try:
        for name in names:setattr(cls,name,watch(name))
        for key in W['cases']:
            seen=[]
            row=W['H']['one'](pair,key,'kit',0,'direct')
            out[key]=dict(trace=seen,row=row)
    finally:
        for name in names:setattr(cls,name,old[name])
    return out
def report(q):
    result={}
    evidence=runpy.run_path(str(N/'evidence-Codex.py'))
    for arm in ['v81',T['final']]:
        path=q/f'arms/{arm}.py'
        assert path.read_text()==T['build'](arm)
        pair=W['F']['load'](str(path))
        result[arm]=dict(episodes=trace(path),rejects=R['rejects'](path),retry=retry(pair),facts=R['F']['study'](path),roles=evidence['run'](path))
    return result
if __name__=='__main__':print(json.dumps(report(Path(sys.argv[1])),sort_keys=True))
