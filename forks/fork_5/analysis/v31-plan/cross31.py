"""Independently vary the unobserved price and scope of a read charge."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial31 import *

SEPARATE={
 'included':('A 0.50 GBP service charge applies only to premium membership.',1),
 'independent':('Access fee 3.50 GBP applies only to returns.',1),
 'before':('Service fee 0.10 GBP per read. Handling fee 0.25 GBP applies only to gift wrapping.',1.1),
 'after':('Handling fee 0.25 GBP applies only to gift wrapping. Service fee 0.10 GBP per read.',1.1),
 'two':('Processing fee 1 GBP per page. Service fee 1 GBP applies only to returns.',2),
 'small':('Access charge 0.001 GBP per additional page.',1.001),
 'optional':('Handling fee 1.99 GBP applies only to engraving.',1),
 'nearby':('Processing fee 0.20 GBP applies only to page access.',1.2)}
CONFLICT={
 'charge':('Service charge 1 GBP per lookup. All pages are free.',1),
 'opposite':('Extra pages cost 2 GBP. All pages are free.',2),
 'positive':('Processing fee 0.25 GBP for each additional page. All pages are free.',.25),
 'separate':('Handling fee 1.75 GBP applies only to assembly. Reading every page is free.',0),
 'visible':('The lowest item price is 3 GBP. Reading every page is free.',0),
 'reversed':('All pages are free. The lowest item price is 3 GBP.',0),
 'zero':('Access fee 0.00 GBP per additional page. All pages are free.',0),
 'clean':('No access fee. Reading each page is free.',0)}
def trial(a,g,tag,delay,shape,high):
    k=f'{tag}/1/{delay}/{shape}'
    obj=stores31.Shop(a,g,k)
    if high:
        for item in obj.groups[1]:item['price']+=15
        obj.ref=obj.expected=obj.choose(sum(obj.groups,[]),True)
    with patch.object(fee28,'Store',lambda *_:obj):r=normalize(fee28.one(a,g,k))
    assert r['fees']==[obj.rate for page in r['pages'] if page and obj.rate]
    assert len(r['terminal'])==1 and not r['unknown'] and r['steps']<=r['limit'] and not r['stray_writes']
    return r
def run(arm):
    a=fresh(variant(arm))
    res={}
    with patch.dict(stores31.CHARGES,CONFLICT),patch.dict(stores31.QUOTES,SEPARATE):
        for g,items in [('charge31',stores31.CASES['charge31']),('charge31',CONFLICT),('quote31',SEPARATE)]:
            for tag in items:
                for delay in (1,9):
                    for shape in ('one','pair'):
                        x,y=[trial(a,g,tag,delay,shape,w) for w in (0,1)]
                        assert x['test_input']==y['test_input'] and x['inventory']!=y['inventory'] and x['expected']!=y['expected']
                        assert x['observations'][0]==y['observations'][0]
                        if not any(x['pages']):
                            for f in ('models','actions','observations','actual','fees'):assert x[f]==y[f],(tag,f)
                        for i,r in enumerate((x,y)):
                            key=f'{g}/{tag}/{delay}/{shape}/{i}'
                            assert key not in res
                            res[key]=r
    assert len(res)==256
    return res
def exercise(arm):
    pinned()
    data=run(arm)
    check(f'cross/{arm}.json.xz',data,'--record' in sys.argv)
    return arm,Counter(v['result'] for v in data.values())
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    args=[x for x in sys.argv[1:] if x!='--record']
    with ProcessPoolExecutor(max_workers=5) as pool:
        for j in as_completed([pool.submit(exercise,a) for a in args]):print(*j.result(),flush=True)
