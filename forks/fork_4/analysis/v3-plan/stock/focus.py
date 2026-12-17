"""Instrument control and trial without exposing private conversations or replaying beyond a mismatch."""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from recordings import FORK, PIN, read, run, load, trial


def focus(a,world,receipts):
    trace=[]
    old={k:getattr(a.Heron,k) for k in ('mark_gone','find_sold','act','basket_ok')}
    def state(q):
        return dict(step=q.step,lines=len(q.cart_lines),sold_held=sum(q.sold_out(i) for i in q.cart_lines),
                    not_buyable=sum(not q.buyable(i) for i in q.cart_lines),risk_sizes=list(map(len,getattr(q,'stock_risks',[]))))
    def mark_gone(q,got,lines):
        gone=old['mark_gone'](q,got,lines)
        trace.append(dict(stage='note',named=len(gone),signal=bool(q.note_sold),**state(q)))
        return gone
    def find_sold(q):
        before=q.step
        result=old['find_sold'](q)
        trace.append(dict(stage='find_sold',reads=q.step-before,**state(q)))
        return result
    def act(q,name,args):
        if name==q.roles.get('buy') and q.is_buy(name,args):
            trace.append(dict(stage='order_entry',**state(q)))
        return old['act'](q,name,args)
    def basket_ok(q):
        ready=old['basket_ok'](q)
        if trace and trace[-1]['stage'] not in ('order_entry','note'):
            row=dict(stage='basket_ok',ready=ready,**state(q))
            if row!=trace[-1]:
                trace.append(row)
        return ready
    hooks=locals()
    for k in old:
        setattr(a.Heron,k,hooks[k])
    try:
        result=run(a,world,receipts)
    finally:
        for k in old:
            delattr(a.Heron,k)
    return dict(result=result,trace=trace)


def main(base,trial_path):
    os.environ['REPLICA_SHOPPER_SEED']='0'
    agents=dict(control=load(FORK/'agent_v2.py'),trial=load(trial_path))
    assert __debug__ and agents['control'].source_digest==PIN
    results=[]
    for cell in ('AE','KE6'):
        folder=base/(cell+'-v2-s0')
        plan=read(folder/'plan.json')
        assert plan['artifacts']['X0'][1]==PIN and not plan['dry']
        slot,task=plan['jobs'][0]
        record=read(folder/'worlds'/(slot+'-'+task+'.json'))
        with (folder/'calls.jsonl').open() as stream:
            receipts=[r for r in map(json.loads,stream) if r['episode']==slot+':'+task]
        calls=record['canonical_calls']
        refusal=next(i for i,obs in enumerate(record['canonical_observations'])
                     if isinstance(obs,dict) and obs.get('refusal'))
        observed=Counter(r['name'] for r in calls[refusal+1:])
        assert all(r['name'] in ('detail_product','contrast_products','put_quantity','find_goods',
            'contact_customer','trolley_contents','submit_purchase','decline') for r in calls)
        results.append(dict(cell=cell,task=task,refusal_step=refusal+1,recorded_after=observed,
                       **{label:focus(a,record,receipts) for label,a in agents.items()}))
    return dict(pins={k:a.source_digest for k,a in agents.items()},rows=results)


if __name__=='__main__':
    root=Path('/tmp/oro-f4-v1')
    root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        path=Path(tmp)/'trial.py'
        path.write_text(trial.scoped((FORK/'agent_v2.py').read_text()))
        print(json.dumps(main(Path(sys.argv[1]),path),indent=2,sort_keys=True))
