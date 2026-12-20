"""Recover the actual rejection chain and compare temporary and lasting refusals in the same store."""
from pathlib import Path
from itertools import product
from functools import lru_cache
import runpy,sys,json,inspect
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
P=runpy.run_path(str(A/'v80-build/packs-Codex.py'))
T=runpy.run_path(str(J/'trials-Codex.py'))
F=runpy.run_path(str(A/'v80-plan/facts-Codex.py'))
def rejects(path):
    pair=P['M']['M']['F']['load'](str(path))
    cls=pair[0].Loom
    act=cls.act
    def watch(self,name,args,*a,**kw):
        if name!=self.role('cart'):return act(self,name,args,*a,**kw)
        stack=[]
        f=sys._getframe(1)
        while f:
            if f.f_locals.get('self')is self:stack.append(f.f_code.co_name)
            f=f.f_back
        entry=dict(path=stack[::-1],args=args.copy(),prior_failures=self.failed_edits,lines=self.cart_lines.copy())
        trace.append(entry)
        answer=act(self,name,args,*a,**kw)
        entry['failures']=self.failed_edits
        return answer
    cls.act=watch
    # Change only the duration of a refusal and allow the shopper's original target if the edit later succeeds.
    src=inspect.getsource(P['one'])
    env=dict(P)
    src=T['one'](src,"(sku,'any')","(sku,rule)")
    # In this isolated partial-write case the buyer permits both original rows.
    src=T['one'](src,"expected,authorized,now,states,len(turns))","expected,rule==1,396,states,len(turns),True)")
    src=src[:src.index("    if mode=='partial':\n        #")] + src[src.index("    return dict(initial="):]
    src=T['one'](src,'expected=store.cart.copy()',"expected=lines if rule==1 else {goods[0][0]:1}")
    exec(compile(src,'<refusal duration>','exec'),env)
    out={}
    try:
        for route,reverse,rule in product(('direct','finish'),(0,1),('any',1)):
            trace=[]
            env['rule']=rule
            row=env['one'](pair,'partial',route,False,reverse)
            public=row['public']
            assert not row['errors']and public['paid']==(396 if rule==1 else 0)
            assert all(row['requested'].get(i)==n for i,n in public['cart'].items())
            assert sum(c.endswith(' refused')for c in public['calls'])==(1 if rule==1 else 3)
            key=f'{route}/{reverse}/{rule}'
            out[key]=dict(trace=trace,public=row['public'],errors=row['errors'])
    finally:cls.act=act
    return out
def report(q):
    out={}
    for arm in ('v80',T['flags']):
        path=q/f'arms/{arm}.py'
        assert path.read_text()==T['build'](arm)
        out[arm]=dict(rejects=rejects(path),facts=F['study'](path))
    assert out['v80']==out[T['flags']]
    # Remove just the new scope condition. Reproduce changed history on valid customer-defined exceptions.
    raw=T['one'](T['build'](T['flags']),'and(literal and self.request_scope()or full(','and(literal or full(')
    path=q/'arms/unscoped.py'
    path.write_text(raw)
    compare=runpy.run_path(str(A/'v77-plan/edits-Codex.py'))['run']
    before=compare(q/'arms/v80.py','control')
    after=compare(q/('arms/'+T['flags']+'.py'),'control')
    loose=compare(path,'control')
    assert before==after and len(before)==176
    delta={k:dict(before=r['trace'],unscoped=loose[k]['trace'])for k,r in before.items()if r!=loose[k]}
    assert len(delta)==32 and {k.split('/')[0]for k in delta}=={'mapped','paraphrase'}
    assert all(r['public']==loose[k]['public']and not r['errors']and not loose[k]['errors']for k,r in before.items())
    return dict(**out['v80'],custom=dict(sha256=T['H'](raw),changes=delta))
if __name__=='__main__':print(json.dumps(report(Path(sys.argv[1])),sort_keys=True,indent=1))
