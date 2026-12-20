"""Isolate exposure to a wrong reading on a new contact and hold the final target fixed."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shop49 import *
def holdout():
    for k,i,j,p,t in itertools.product((0,1),range(2),range(2),('low','high'),range(4)):
        yield k,i,j,p,t
def tested(m,z):
    k,i,j,p,t=z
    _,field,good,bad=shop.PRODUCTS[i]
    text=[f'I need {good} for the {field}. No rush.',f'Actually, use {good} instead.',
          f'{bad}? Actually make that {good}.',f'Not {bad}. My {field} must be {good}.'][t]
    base=shop.f.t.h.run_one
    def run(*a,**kw):
        original=kw['edit']
        def edit(s):
            original(s)
            s['shopper']['hidden_needs'][0]['reply']=text
        kw['edit']=edit
        return base(*a,**kw)
    with patch.object(shop.f.t.h,'run_one',run):
        out=one(m,('split',k,i,j,p,30,4,'conflict','direct'))
    assert ast.literal_eval(out['result']['answer1'])['value']==SPLIT[k]
    if out['result']['contacts']==2:assert ast.literal_eval(out['result']['answer2'])['value']==text
    return dict(text=text,**out)
def run(a):
    mod=shop.f.store.load(a)
    out={key(c):tested(mod,c) for c in holdout()}
    print(a,Counter((k[-1],v['result']['grade']) for k,v in out.items()),flush=True)
    return out
def full(a):
    mod=shop.f.store.load(a)
    d={key(c):one(mod,c) for c in cases()}
    print(a,len(d),Counter((k.split('/')[0],r['result']['grade']) for k,r in d.items()),flush=True)
    return d
if __name__=='__main__':
    init(Path(sys.argv[1]))
    if '--full' in sys.argv:
        write('full-'+sys.argv[3]+'.json.xz',full(sys.argv[3]))
    else:write('holdout.json.xz',{a:run(a) for a in ('B','S','ACSR','ACR')})
