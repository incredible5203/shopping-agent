"""Counterfactual shop contracts and an instrumented, bounded stock-conflict replay."""
from collections import Counter
import json
import os
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy11 import ARM, v
import history8

api=runpy.run_path(str(v.HERE.parent/'v5-plan/stock/probe.py'))
d=api['c']
tape=history8.p.tape
withdrawal='The shortage is withdrawn. All lines are reserved for you. Please resubmit the order.'
ambiguous='A product is no longer available at the warehouse. Your unit is reserved. You need no replacement. Retry now.'
restored='After a shortage, a positive detail read on every line reserves those units for you. Retry that order.'
unchanged='Catalog stock is a delayed estimate. If the order has a shortage, you must replace an item before retrying.'


def measure(a):
    rows={}
    for count in (1,2):
        for kind in ('delayed','automatic','correction','misread','explicit'):
            text=ambiguous if kind=='misread' else d.NOTICE
            if kind=='explicit':
                text='That choice is gone. You must select a replacement before paying again.'
            q,s=d.setup(a,[(text,d.SOLD)])
            q.view['terms']=restored if kind=='automatic' else unchanged if kind=='delayed' else 'Consult the latest store notice.'
            q.roles['open']='detail'
            for sku in q.cart_lines:
                s.view[sku]=dict(q.rows[sku])
            if kind=='correction':
                s.view[d.SKU]['notice']=withdrawal
            d.attempt(q)
            assert q.note_sold and not q.note_named
            with patch.object(q,'reread_offers',lambda:''):
                q.find_sold()
            for step in range(count):
                for sku in q.cart_lines:
                    out=q.act('detail',dict(sku=sku))
                    q.observe('detail',out['observation'])
            d.attempt(q)
            assert not s.invalid and q.left()>=0 and len(s.orders)<=1
            allow=kind in ('automatic','misread','correction')
            rows[kind+str(count)]=dict(allowed=allow, sent=bool(s.orders),correct=allow==bool(s.orders),
                finished=q.finished, calls=s.models, steps=len(s.actions), messages=q.msg_used)
    return rows


def focused(path,world,receipts):
    os.environ['REPLICA_SHOPPER_SEED']='0'
    a=tape.load(path)
    act=a.Runtime.act
    obs=Counter()
    def trace(q,name,args):
        order=name==q.buy_tool and q.is_buy(name,args)
        between=obs['attempts']==1
        before=q.rows.copy()
        if order:
            obs['attempts']+=1
            if between:
                obs.update(lines=len(q.cart_lines),named=int(q.note_named),recognized=int(q.note_sold),
                    gone=len(q.gone),unavailable=len(q.unavailable),veto=int(q.stale_order==q.cart_lines))
        data=act(q,name,args)
        if order and data is not None:
            obs['sent']+=1
            if not between:
                obs.update(initial_veto=int(q.stale_order==q.cart_lines), first=q.step)
        if between and data and not order:
            role=next((k for k,n in q.roles.items() if n==name),'other')
            obs[role]+=1
            row=data['observation']
            if q.step==98 and hasattr(q,'unchanged_offer'):
                obs.update(first_read_eligible=int(q.unchanged_offer(data)), carried=int(q.stale_order==q.cart_lines))
            group=row
            while isinstance(group,dict) and len(group)==1:
                group=next(iter(group.values()))
            records=group if isinstance(group,list) else [group]
            for r in records:
                if isinstance(r,dict) and q.id_key in r:
                    sku=r[q.id_key]
                    obs['records']+=1
                    obs['reported_available']+=int(r.get(q.stock_key) is True)
                    obs['identical_fields']+=int(sku in before and all(before[sku].get(k)==val for k,val in r.items()))
        return data
    find=a.Heron.find_sold
    def locate(q):
        if obs['attempts']==1:
            obs.update(find_calls=1, finding_sold=int(q.note_sold), finding_named=int(q.note_named),
                       finding_step=q.step, notices=len(q.sold_lines))
        return find(q)
    with patch.object(a.Runtime,'act',trace),patch.object(a.Heron,'find_sold',locate):
        result=tape.run(a,world,receipts)
    return dict(replay=result,observed=obs)


def run(paid):
    report={}
    groups={}
    totals=Counter()
    reference=v.c.read(v.HERE.parent/'v3-plan/prefixes.json')['rows']
    for case in reference:
        folder=paid/(case['cell']+'-v2-s0')
        data=v.c.read(next((folder/'worlds').glob('*-'+case['task']+'.json')))
        names=[action['name'] for action in data['canonical_calls'][:case['trial']['actions']]]
        buys=[n for n,name in enumerate(names) if name=='submit_purchase']
        totals['payments']+=len(buys)
        for i,k in enumerate(buys):
            if k+1==len(names) and not case['trial']['stop']:continue
            if i+1==len(buys):
                group='no_repeat'
            else:
                between=names[k+1:buys[i+1]]
                group='adjacent' if not between else 'edited' if 'put_quantity' in between else 'other'
            g=groups.setdefault(group,Counter())
            g['n']+=1
            g['logged_credit']+=int(case['logged']['original_credit'])
            if group=='adjacent':
                g['mentions_any_more']+=int('any more' in str(data['canonical_observations'][k]).lower())
        if case['logged']['stock_conflict']:
            world=data
            receipts=[m for m in map(json.loads,(folder/'calls.jsonl').read_text().splitlines())
                      if m['episode'].endswith(':'+case['task'])]
    for arm in ('base','B','H','U','S','G',ARM):
        path=v.write(arm)
        a=d.load(path)
        a.time=api['old']['Clock']()
        rows=measure(a)
        if arm=='base':baseline=rows
        assert [(r['calls'],r['messages']) for r in rows.values()]==[(r['calls'],r['messages']) for r in baseline.values()]
        report[arm]=dict(**v.c.info(path.read_text()),rows=rows,
            gains=[k for k,r in rows.items() if r['correct'] and not baseline[k]['correct']],
            losses=[k for k,r in rows.items() if baseline[k]['correct'] and not r['correct']],
            focus=focused(path,world,receipts))
        print(arm,report[arm]['gains'],report[arm]['losses'],report[arm]['focus'],file=sys.stderr,flush=True)
    old=api['exercise'](v.write('base'))
    current=api['exercise'](v.write(ARM))
    assert old==current
    return dict(retained={k:len(rows) for k,rows in current.items()},exposure=groups,totals=totals,arms=report)


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve()),sort_keys=True,indent=2))
