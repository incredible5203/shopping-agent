"""Instrument shortage recovery on the frozen source. These handlers run only in the harness."""
from pathlib import Path
from itertools import product
from copy import deepcopy
from collections import Counter
import json,sys,runpy,lzma
J=Path(__file__).resolve().parent
M=runpy.run_path(str(J.parent/'v90-build/bench-Codex.py'))
A,C,D,sha,pack=[M[k]for k in ('A','C','D','sha','pack')]
source=J.parent.parent/'agent_v90.py'
assert sha(source.read_bytes())==M['pins']['v90']
def run():
    cases=M['cases']()
    old=json.loads(lzma.decompress((J.parent/'v90-build/bench-Codex.json.xz').read_bytes()))['rows']['v90']
    pair=M['H']['FIX']['load'](str(source))
    cls=pair[0].Loom
    act,basket,links=cls.act,cls.proven_basket,cls.pair_links
    original=M['catalog'][D]
    def watch(self,n,a,*args,**kwargs):
        if n in [self.role('cart'),self.role('buy')]:
            f=sys._getframe(1)
            path=[]
            while f and f.f_code.co_name!='visit':
                path.append([f.f_code.co_name,f.f_lineno])
                f=f.f_back
            log.append(dict(step=self.step,kind='proposal',args=deepcopy(a),path=path))
        return act(self,n,a,*args,**kwargs)
    def check(self,part,main,lines,index):
        out=links(self,part,main,lines,index)
        if D in lines:
            log.append(dict(kind='fit',step=self.step,state=out,marks={i:index['marks'].get(i)for i in (A,D)}))
        return out
    def choose(self):
        selected=basket(self)
        if selected and D in selected:
            detail=[(self.full.get(i)or{}).get('attributes',{}).get('details','')for i in (A,D)]
            log.append(dict(kind='substitution',step=self.step,selected=selected,detail=detail))
            if variant=='never':return None
            if variant=='observed' and detail!=['Slate. Clamping rail J5.','Only fits the J5 rail.']:return None
        return selected
    cls.act,cls.proven_basket,cls.pair_links=watch,choose,check
    data={}
    for variant,match,sparse,room,mode,ending,route in product(('as-is','never','observed'),(False,True),(False,True),(False,True),M['roles'],M['ends'],('direct','finish')):
        M['catalog'][D]=original[:-1]+('Only fits the J5 rail.',)if match else original
        key='/'.join(['shortage','complete','check out',mode,ending,route])
        c=cases[key]
        spec=dict(c,tight=not room,limit=10 if room else 3,sparse=sparse)
        log=[]
        r=M['visit'](pair,spec)
        if variant=='as-is' and not match and c==spec:assert json.loads(pack(r))==old[key]
        label='/'.join([variant,'fits'if match else'wrong','sparse'if sparse else'full','room'if room else'tight',mode,ending,route])
        data[label]=dict(trace=log,observed=r)
    M['catalog'][D]=original
    return data
def verify(q):
    f=q/'links-Codex.json.xz'
    if q!=J:f.write_bytes(lzma.compress(pack(run())))
    data=json.loads(lzma.decompress(f.read_bytes()))
    assert len(data)==192
    totals={}
    for key,row in data.items():
        name,fit,detail,room,*_=key.split('/')
        r=row['observed']
        result=r['result']
        paid=bool(result['paid'])
        sub=D in result['cart']
        assert result['cart'].get(A)==1
        if paid:assert sub and result['receipt']=={A:1,D:2}and result['paid']==2656
        if name=='observed' and sub:assert detail=='full'and fit=='fits'
        base=data['as-is/'+key.split('/',1)[1]]['observed']
        assert base['contacts']==r['contacts']
        if name!='as-is':assert r['effort']['steps']<=base['effort']['steps']
        unknown=any(m['kind']=='fit'and m['state']==['unknown',[]]for m in row['trace'])
        for tag in [name,name+'/'+fit,name+'/'+fit+'/'+detail+'/'+room]:
            totals.setdefault(tag,Counter()).update(n=1,paid=int(paid),wrong=int(paid and fit=='wrong'),good=int(paid and fit=='fits'),
                edits=int(sub),unknown=int(unknown),repeated=int(result['refused']>1),steps=r['effort']['steps'])
    summary=dict(archive=sha(f.read_bytes()),source=sha(source.read_bytes()),groups=totals)
    dest=q/'links-Codex.json'
    if q==J:assert json.loads(dest.read_bytes())==summary
    else:dest.write_text(json.dumps(summary,indent=1,sort_keys=True)+'\n')
    for n in ('as-is','never','observed'):print(n,totals[n])
if __name__=='__main__':verify(Path(sys.argv[1]).resolve())
