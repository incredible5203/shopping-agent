"""Recheck interruptions and simulated runtime billing, then test decimal comparisons separately."""
from pathlib import Path
from decimal import Decimal
from collections import Counter
import runpy,sys,json
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(T['B']/'resources-Codex.py'))
E=T['E']
def timing(q,out):
    T['adapt'](T['P']/'timing-Codex.py',[('v118-plan/final','v119-build')])['main'](q,out,'previous','repriced','selected')
def accounting(q,out):
    base=E['raw'](T['B']/'accounting-Codex.json.xz')
    fn=R['accounting']()
    results={};summaries={}
    for arm in ('base','selected'):
        pair=R['load'](q,arm)
        for n,d in base.items():
            idx=arm+'/'+n
            data=results[idx]={}
            totals=summaries[idx]=Counter()
            for k,c in d['inputs'].items():
                a=d['rows']['selected'][k]
                r=json.loads(E['pack'](fn(pair,c,arm)))
                if a!=r:data[k]=r
                assert r==a,(arm,n,k)
                totals.update(n=1,correct=int(not r['errors']),calls=r['account']['invocations'],steps=len(r['actions']))
            print(idx,totals,flush=True)
    E['save'](out,'accounting',results,dict(by=summaries))
def decimal(q,out):
    H=runpy.run_path(str(T['U']/'boundaries-Codex.py'))
    rows={};tally=Counter()
    for arm in ('base','selected'):
        m=R['load'](q,arm)[0]
        s=H['episode'](m)
        ident=H['I']
        s.absorb(m._restore(H['card'](attributes={'material':'steel'})))
        s.cart_lines={ident:1}
        s.cart_at=s.cart_seen_at=1
        trials={}
        for limit in (29,57,58,101,503):
            for delta in ('-0.01','-0.001','-0.000000000001','0','0.000000000001','0.001','0.01'):
                dollars=Decimal(limit)/100+Decimal(delta)
                total=format(dollars,'f')+' USD'
                s.cart_view=dict(total=total,lines=[dict(item_id=ident,quantity=1,price=total)])
                for strict in (True,False):
                    s.spending_limits={('total',m.CENTS):dict(scope='total',unit=m.CENTS,strict=strict,unknown=False,cap=limit)}
                    value,unit=s.payable_amount(s.cart_lines)
                    floating=s.convert_money(value,unit,m.CENTS)
                    floor=dollars*100
                    expected=floor<limit if strict else floor<=limit
                    held=s.spending_hold(s.cart_lines,True)
                    rounded=round(floating)
                    trials[f'{limit}/{delta}/{strict}']=dict(usd=total,converted=floating,strict=strict,cap=limit,
                        wanted=expected,agent=not held,reason=held,integer=rounded<limit if strict else rounded<=limit,
                        exact=Decimal(total.split()[0])*100<limit if strict else Decimal(total.split()[0])*100<=limit)
        rows[arm]=trials
    assert rows['base']==rows['selected']
    for k,t in rows['base'].items():
        tally.update(n=1)
        for key in ('agent','integer','exact'):
            if t['wanted']!=t[key]:tally[key+(' over'if t[key]else' missed')]+=1
    print(tally)
    E['save'](out,'subcent',rows,dict(by=tally))
if __name__=='__main__':globals()[sys.argv[3]](*map(Path,sys.argv[1:3]))
