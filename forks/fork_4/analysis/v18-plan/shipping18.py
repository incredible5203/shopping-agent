"""Separate experiments on compound conditions. Keep unsupported payments and lost sales visible."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import terms18 as t

v,ARM=t.v,t.ARM
CONDITION='Only if shipping is free and the total is below 30 CAD.'
SAMPLES={
    'no_rebate':(False,{}),
    'absent':(False,dict(discount=7,total=27)),
    'free':(True,dict(discount=7,total=27,shipping=0)),
    'delivery':(True,dict(discount=7,total=27,delivery=0)),
    'named':(True,dict(discount=7,total=27,shipping_fee=0)),
    'charged':(False,dict(discount=9,total=27,shipping=2)),
    'tax':(True,dict(discount=9,total=27,shipping=0,tax=2)),
    'additional_delivery':(False,dict(discount=9,total=27,shipping=0,delivery=2)),
    'strict_equal':(False,dict(discount=4,total=30,shipping=0)),
    'revised':(True,dict(discount=9,total=27,shipping=2)),
    'currency':(False,dict(discount=7,total=27,shipping=0,currency='USD')),
}


def trial(which):
    if which in ('base',ARM):
        return v.variant(which)
    old=v.variant(ARM)
    start='    cap=re.fullmatch('
    start=next(line for line in old.split('  def deferred_offer(',1)[1].splitlines() if line.startswith(start))
    old=v.swap(old,start,"""    if reply.startswith('only if shipping is free and the total is '):
      self.free_delivery=True
      reply=reply.replace('shipping is free and ','',1)
"""+start)
    guard="      if order and getattr(self,'choice_ceiling',None):"
    check={
        'aliases':"not isinstance(self.cart_view,dict) or not (fees:=[x for k,x in self.cart_view.items() if k in ('delivery','shipping','shipping_fee')]) or any(type(x) not in (int,float) or x!=0 for x in fees)",
        'net':"self.charges>0",
        'exact':"not isinstance(self.cart_view,dict) or self.cart_view.get('shipping')!=0",
        'missing_free':"not isinstance(self.cart_view,dict) or self.cart_view.get('shipping',0)!=0",
    }[which]
    return v.swap(old,guard,guard+"\n        if getattr(self,'free_delivery',False) and ("+check+"):return self.blocked('shipping unverified')")


def run():
    report={}
    for arm in ('base',ARM,'net','missing_free','exact','aliases'):
        raw=trial(arm)
        path=v.LAB/('delivery-'+arm+'.py')
        path.write_text(raw)
        a=t.m.f.r.show['load'](path)
        totals=Counter()
        groups={}
        rows={}
        if arm=='base':
            base=rows
        for name,(ok,receipt) in SAMPLES.items():
            for cap in ((5,6) if name=='revised' else (4,7)):
                key=name+'/'+str(cap)
                if name=='revised':
                    # Keep the price restriction. The shopper explicitly accepts the shipping charge.
                    pair=(CONDITION,'I will pay shipping. Keep the 30 CAD limit and get the lamp.',t.SHORT,True)
                    with patch.dict(t.PAIRS,{name:pair}),patch.dict(t.PAIR_RECEIPTS,{name:receipt}):
                        x=rows[key]=t.grade(a,(name,cap,(1,2)))
                else:
                    with patch.dict(t.SINGLE,{name:(CONDITION,ok,receipt)}):
                        x=rows[key]=t.grade(a,(name,cap,()))
                b=base[key]
                for group in (totals,groups.setdefault(name,Counter())):
                    group.update(n=1,supported=ok and x['bought'],unsupported=not ok and x['bought'],
                        lost=ok and b['bought'] and not x['bought'],new_order=x['bought'] and not b['bought'],
                        complete=x['complete'],extra=max(0,x['calls']-b['calls']),changed=x['wire']!=b['wire'])
        report[arm]=dict(groups=groups,totals=totals,rows=rows,**v.c.info(raw))
    return dict(arms=report,inputs=t.m.f.digest([SAMPLES,CONDITION]))


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
