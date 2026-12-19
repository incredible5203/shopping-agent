"""Paired calls and store-order isolation, including the fresh cross-cases."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial23 import *
import trace19,cases17,pages23,replace23,terms23

def visits(a,code):
    return {
        'collision':lambda:pages23.one(a,pages23.PAIRS[0],'same-id',False,False),
        'pair':lambda:pages23.one(a,pages23.PAIRS[1],'later',True,True),
        'qualified':lambda:pages23.one(a,pages23.PAIRS[1],'same-id',False,False,'qualified'),
        'late':lambda:pages23.one(a,pages23.PAIRS[0],'same-id',True,False,'unspecified'),
        'replace':lambda:replace23.one(a,'separate/normal'),
        'partial':lambda:replace23.one(a,'combined/partial'),
        'discount':lambda:replace23.one(a,'combined/discount-repeat'),
        'early':lambda:terms23.panel(code,['pair/price/paid/sold'])['pair/price/paid/sold'],
        'retry':lambda:terms23.panel(code,['decide/stock/stale/same'])['decide/stock/stale/same'],
        'after':lambda:terms23.panel(code,['legacy/price/after/driver'])['legacy/price/after/driver'],
        'price':lambda:cases17.episode(a,'tight',('Aqua if below 0.06 USD.','aqua','rose','aqua',[]),'Y'),
        'bound':lambda:cases17.episode(a,'equal',('Rose if at most 7 cents.','aqua','rose','rose',[2]),'Y',duty=True),
    }

def execute(arm,trace=False):
    code=variant(arm)
    a=ex.load(code)
    fns=visits(a,code)
    if trace:
        changed=set(get(arm,'compare')['changed'])
        with patch.object(trace19,'WATCH',changed),patch.object(ex,'load',lambda _:a):
            paths={k:trace19.trace(fn,'fixture' if k in ('price','bound') else 'agent_main') for k,fn in fns.items()}
        seen=set().union(*(row['events'] for row in paths.values()))
        assert seen==changed,changed-seen
        return normalize(paths)
    alone={}
    for k in fns:
        fresh=ex.load(code)
        with patch.object(ex,'load',lambda _:fresh):
            alone[k]=normalize(visits(fresh,code)[k]())
    names=list(fns)
    orders=dict(grouped=names,reverse=names[::-1],interleaved=[n for pair in zip(names[:6],names[6:]) for n in pair],
                uneven=names[4:7]*4+names[7:10]+names[:4]+names[10:])
    plans={}
    with patch.object(ex,'load',lambda _:a):
        for name,order in orders.items():
            steps=micro=0
            for key in order:
                row=normalize(fns[key]())
                assert row==alone[key],(name,key)
                steps+=row['steps']
                micro+=row['paid']
            plans[name]=dict(order=order,steps=steps,micro=micro)
    return dict(alone=alone,plans=plans)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    for arm in sys.argv[1:]:
        if arm=='--record':continue
        for trace in ([False,True] if arm!='v22' else [False]):
            name='paths23' if trace else 'sequence23'
            result=execute(arm,trace)
            check('data/'+arm+'/'+name+'.json.xz',result,'--record' in sys.argv)
            print(arm,name,len(result),flush=True)
