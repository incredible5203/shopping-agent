"""Paired calls and full order data for the retained proposal."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial22 import *
import products20 as p, trace19, cases17, mixed20

def witnesses(arm):
    code=variant(arm)
    changed=set(get(arm,'compare')['changed'])
    a=ex.load(code)
    visits={}
    _,_,_,transfer=shelves22.libraries()
    def goods(short):
        if short:
            args=('table','mixed','opposite')
            obj=p.Shop(a,*args)
            obj.view['max_steps']=3
        else:
            args=('audio','mixed','shade-near')
            obj=items22.shop(a,'audio','shade-near')
        with patch.object(p,'Shop',lambda *_:obj):
            return p.one(a,*args)
    with patch.object(trace19,'WATCH',changed),patch.dict(p.FAMILIES,items22.PRODUCTS),patch.object(ex,'load',lambda _:a):
        for short in (False,True):
            visits['short' if short else 'goods']=trace19.trace(lambda:goods(short),'agent_main')
        for k in ('pair/price/free/sold','legacy/price/contact-flag/priced','decide/stock/query/priced'):
            assert k in set(reader22.cases())
            visits[k]=trace19.trace(lambda:reader22.panel(code,[k]),'agent_main')
        visits['price']=trace19.trace(lambda:cases17.episode(a,'tight',
            ('Teal if under 6 US cents.','teal','red','teal',[]),'Z'),'fixture')
        visits['aisle']=trace19.trace(lambda:shelves22.fixture(a,transfer.init,shelves22.FAMILIES[0],
            'brand',True,False),'fixture')
    seen=set().union(*(row['events'] for row in visits.values()))
    assert seen==changed,changed-seen
    return normalize(visits)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    for arm in sys.argv[1:]:
        if arm=='--record':continue
        if arm!='v21':
            rows=witnesses(arm)
            check('data/'+arm+'/witness.json.xz',rows,'--record' in sys.argv)
            print(arm,'traces',len(rows),flush=True)
        rows=normalize(mixed20.run(variant(arm)))
        compact=old('mixed') if arm=='v21' else get(arm,'mixed')
        assert rows.keys()==compact.keys()
        assert all({k:v[k] for k in compact[q]}==compact[q] for q,v in rows.items())
        check('data/'+arm+'/full.json.xz',rows,'--record' in sys.argv)
        print(arm,'mixed',len(rows),flush=True)
