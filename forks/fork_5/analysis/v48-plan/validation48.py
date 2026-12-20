"""Separate later authority from static merchandise credit and verify the shortest baskets."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from report48 import *
def dispatches():
    data=packed('dispatch.json.xz')
    d=[]
    for a in ('B',FINAL,'Z'):
        q=data[a]
        assert q.keys()==data['B'].keys() and len(q)==192
        for key,v in sorted(q.items()):
            x=data['B'][key]
            y=v['result']
            assert x['text']==v['text']==ast.literal_eval(y['answer1'])['value']
            assert x['result']['first']==y['first']
            for field in ('request','product','price','field','steps_allowed','fault','latency','position','style'):
                assert x['result'][field]==y[field]
            assert y['steps']==len(v['tools'])<=int(key.split('/')[-1]) and y['micro']<=48855
            assert y['contacts']==1 and y['end'] in ('order','decline')
            assert v['tools'][-1][0]==('SubmitOrder' if y['end']=='order' else 'DeclineOrder')
            if a==FINAL:
                if v['kind']=='near':assert x==v
                else:assert y['end']=='decline'
            d.append(dict(arm=a,case=key,kind=v['kind'],reply=v['text'],first=y['first'],product=y['product'],price=y['price'],
                steps=y['steps'],contacts=y['contacts'],calls=y['calls'],cost=y['micro'],end=y['end'],static_product_hit=y['grade'],
                changed=int(x!=v),record=digest(v)))
    totals=[]
    for a,k in itertools.product(('B',FINAL,'Z'),('duty','stop','near')):
        r=[v for v in d if v['arm']==a and v['kind']==k]
        totals.append(dict(arm=a,group=k,cases=len(r),orders=sum(v['end']=='order' for v in r),changed=sum(v['changed'] for v in r),
            static_product_hits=sum(v['static_product_hit'] for v in r),calls=sum(v['calls'] for v in r),steps=sum(v['steps'] for v in r),micro=sum(v['cost'] for v in r)))
    return totals,dict(dispatch=d,endings=totals)
def limited():
    data=packed('short.json.xz')
    matrix=[]
    for a,q in sorted(data.items()):
        assert q.keys()==data['B'].keys() and len(q)==128
        for k,r in sorted(q.items()):
            w=pair('short',k,data['B'][k],r)
            if a==FINAL:assert not w['flags'],(k,w)
            matrix.append(dict(arm=a,**w))
    totals=[]
    for a in sorted(data):
        for tag in ['all',*sorted({k.split('/')[0] for k in data[a]})]:
            rows=[r for r in matrix if r['arm']==a and (tag=='all' or r['case'].split('/')[0]==tag)]
            totals.append(dict(arm=a,tag=tag,**tally(rows)))
    return [r for r in totals if r['tag']=='all'],dict(limits=totals,short=[early(r) for r in matrix])
if __name__=='__main__':
    for fn in (dispatches,limited):
        d,t=fn()
        print(d,flush=True)
        for k,v in t.items():write(k+'.csv',table(v))
