"""Independent exact-price oracles, original seller boundaries and adversarial near-equality cases."""
from decimal import Decimal
from pathlib import Path
from itertools import product
from collections import Counter
import runpy,sys,json
K=Path(__file__).resolve().parent
X=runpy.run_path(str(K.parent/'v120-plan/dispatch-Codex.py'))
R,H,E=X['R'],X['H'],X['E']
def exercise(m):
    s=H['episode'](m)
    i=H['I']
    s.absorb(m._restore(H['card'](attributes={'material':'steel','color':'blue'})))
    s.cart_lines={i:1}
    s.cart_at=s.cart_seen_at=1
    for limit,strict,delta,unit in product((1,29,57,58,99,113,116,503,997,1759,25001,999999),(True,False),
                                     ('-0.01','-0.0000000001','0','0.0000000001','0.01'),('USD',m.CENTS)):
        val=Decimal(limit)+Decimal(delta)
        text=format(val/100 if unit=='USD'else val,'f')+' '+unit
        s.cart_view=dict(total=text,lines=[dict(item_id=i,quantity=1,price=text)])
        s.spending_limits={('total',m.CENTS):dict(scope='total',unit=m.CENTS,strict=strict,unknown=False,cap=limit)}
        num,actual=s.payable_amount(s.cart_lines)
        reason=s.spending_hold(s.cart_lines,True)
        yield dict(key=f'{limit}/{strict}/{delta}/{unit}',raw=text,bound=limit,strict=strict,delta=delta,
                   actual=[num,actual],converted=s.convert_money(num,actual,m.CENTS),allowed=not reason,
                   expected=val<limit if strict else val<=limit,reason=reason)
def main(q,out,*arms):
    data={};stats={}
    for arm in ('base',*arms):
        m=R['load'](q,arm)[0]
        movements=list(X['cart'](m))
        boundaries=[r for fn in ('price','dimensions','revisions','items','cart')for r in H[fn](m)]
        extra=list(exercise(m))
        data[arm]=dict(rows=movements,boundaries=boundaries,extended=extra)
        assert len(boundaries)==1288 and len(movements)==64 and len(extra)==240
        assert data['base']['rows']==movements and all(all(v['tests'].values())for v in movements)
        by=stats[arm]={}
        for key,a,b,field in [('boundary',data['base']['boundaries'],boundaries,'baseline'),('extended',data['base']['extended'],extra,'allowed')]:
            for old,v in zip(a,b,strict=True):
                assert v['key']==old['key']and old['expected']==v['expected']
                before=old['expected']==old[field]
                ok=v['expected']==v[field]
                for label in (key,v.get('group',key+str(v.get('strict')))):
                    by.setdefault(label,Counter()).update(n=1,correct=int(ok),gain=int(ok and not before),lost=int(before and not ok),
                          new_charge=int(before and not ok and bool(v[field])),changed=int(old!=v))
        if arm=='share':assert data[arm]==data['base']
        print(arm,by['boundary'],by['extended'],flush=True)
    E['save'](out,'money',data,dict(by=stats,programs=json.loads((q/'meta.json').read_text())))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
