"""Intervene on the timing of the final read. Do not change the proposed source."""
from pathlib import Path
from itertools import product
import sys,runpy,json
J=Path(__file__).parent
C=runpy.run_path(str(J.parent/'v78-build/cart-Codex.py'))
G=C['G']
def one(pair,when,extra,n,route):
    turns=C['modes']['approved']
    ep,store,lines,due=G['start'](pair,n,G['HOLD'],turns,1)
    assert ep.run_cart(lines.copy(),[],1) and store.cart==lines
    mark=len(store.calls)
    states=G['talk'](ep,turns)
    observations=[]
    for t in (1,2,3):
        if t==when:store.fee+=3
        if t==1 or (t==2 and extra):
            C['inspect'](ep,store)
            observations.append(store.cart_state()['total'])
    row=G['B']['end'](ep,store,route,mark,lines,when==0,due,states,len(turns))
    return dict(observed=observations,actual=store.cart_state()['total'],**row)
def run(q):
    data={}
    for arm in ('v78','nrac'):
        pair=G['F']['load'](str(q/f'arms/{arm}.py'))
        data[arm]={'/'.join(map(str,k)):one(pair,*k)for k in product(range(4),(0,1),(1,3),('direct','finish'))}
    return data
def verify(data):
    result={}
    for arm in ('v78','nrac'):
        rows=data[arm]
        assert len(rows)==32
        result[arm]={}
        for t in range(4):
            for count in (1,2):
                block=[rows[f'{t}/{count-1}/{n}/{r}']for n,r in product((1,3),('direct','finish'))]
                cleared=(t==0)
                bad=t!=0 and (arm=='v78'or t>count)
                for k,r in enumerate(block):
                    due=(566,828)[k//2]
                    p=r['public']
                    assert r['actual']==due+3*bool(t)
                    assert r['observed']==[due+3*(0<t<=i)for i in range(1,count+1)]
                    assert r['errors']==(['unauthorized payment','wrong receipt']if bad else [])
                    assert p['attempts']==int(cleared or bad) and p['paid']==r['actual']*p['attempts']
                    assert not p['models']and not p['cost']and not p['writes']and len(p['messages'])==3
                    if count==2:
                        s=rows[f'{t}/0/{(1,3)[k//2]}/{("direct","finish")[k%2]}']['public']
                        assert p['steps']==s['steps']+1 and p['calls'][:-2]==s['calls'][:-1]
                        assert p['calls'][-2]=='cart_show'
                result[arm][f'{t}/{count}']=[sum(bool(r['errors'])for r in block),sum(r['public']['steps']for r in block)]
    return result
if __name__=='__main__':
    data=run(Path(sys.argv[1]))
    report=verify(data)
    print(json.dumps(dict(records=data,report=report),sort_keys=True,separators=(',',':')))
