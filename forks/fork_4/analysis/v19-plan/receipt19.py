"""Vary an explicit delivery term, the final receipt and the scope of later revisions."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from compare19 import v,ARM,SAVED
import terms18 as t

FREE='Only if delivery is free and I pay at most 35 CAD.'
ALL='Only if shipping is included and I pay less than 35 CAD.'
PAID='I can pay for delivery.'
LIFT='Remove the total limit and get the lamp.'
FLAT=dict(total=34,shipping=0)
BILLED=dict(total=35,shipping=1)
MORE=dict(total=36,shipping=2)
SINGLE={
    'single':(FREE,True,FLAT),
    'zero_text':(FREE,True,dict(total=34,delivery='0.00 CAD')),
    'foreign':(FREE,False,dict(total=34,shipping='0 USD')),
    'bool':(FREE,False,dict(total=34,shipping=False)),
    'service':(FREE,True,dict(total=35,delivery=0,service_fee=1)),
    'tax':(FREE,True,dict(total=35,delivery_fee=0,tax=1)),
    'shipping_tax':(FREE,False,dict(total=35,shipping=0,delivery_fee=1)),
    'rounding':(FREE,False,dict(total=34.0000001,shipping=0.0000001)),
    'incomplete':(FREE,False,dict(total=34,tax=0)),
    'charge':(FREE,False,BILLED),
    'freight':(FREE,False,dict(total=34,shipping=0,freight=1)),
    'both':(FREE,True,dict(total=34,delivery_fee=0,shipping=0)),
    'ambiguous':(FREE,False,dict(total=34,shipping=dict(a=0,b=1))),
    'all_ok':(ALL,True,dict(total=34,shipping=1,discount=1)),
    'all_over':(ALL,False,BILLED),
    'all_waived':(ALL,True,FLAT),
    'other':('Shipping is not free. Go ahead and get it.',True,BILLED),
    'negative':('I do not need free delivery. Please get it.',True,BILLED),
    'different':('Only if delivery is free and I pay at most 35 EUR.',False,FLAT),
}
# "Included" clauses exercise only the stated all-in total, separately from "free".
PAIRS={
    'accept':(PAID,True,BILLED),
    'accept_too_high':(PAID,False,MORE),
    'plain_yes':(t.GO,False,BILLED),
    'remove_only_cap':(LIFT,False,MORE),
    'remove_only_cap_free':(LIFT,True,dict(shipping=0,tax=2,total=36)),
    'tighten':(t.LESS,False,FLAT),
    'loosen':('Only if the total is at most 45 CAD.',False,MORE),
    'revise':('I will pay shipping. Keep the 35 CAD limit and get the lamp.',True,BILLED),
    'revise_over':('I will pay shipping. Keep the 35 CAD limit and get the lamp.',False,MORE),
    'negative_accept':('I cannot pay shipping.',False,BILLED),
    'ask':('Can I pay for delivery?',False,BILLED),
    'insist':('I can pay for delivery only if it is free.',False,BILLED),
    'question_scope':(PAID,False,BILLED),
    'withdraw':('Cancel the purchase.',False,BILLED),
}


def run(arms):
    result={}
    for arm in arms:
        a=t.m.f.r.show['load'](v.write(arm))
        rows={}
        totals=Counter()
        if arm=='base':
            baseline=rows
        for group,cases in [('one',SINGLE),('pair',PAIRS)]:
            for tag,(reply,valid,receipt) in cases.items():
                for step in ((4,7) if group=='one' else (5,6)):
                    k=tag+'/'+str(step)
                    if group=='one':
                        with patch.dict(t.SINGLE,{tag:(reply,valid,receipt)}):
                            x=rows[k]=t.grade(a,(tag,step,()))
                    else:
                        question=t.OTHER if tag=='question_scope' else t.SHORT
                        with patch.dict(t.PAIRS,{tag:(FREE,reply,question,valid)}),patch.dict(t.PAIR_RECEIPTS,{tag:receipt}):
                            x=rows[k]=t.grade(a,(tag,step,(1,)))
                    assert x['allowed']==valid
                    b=baseline[k]
                    totals.update(n=1,supported=valid and x['bought'],unsupported=not valid and x['bought'],
                        complete=x['complete'],edits=not valid and x['edit'],changed=x['wire']!=b['wire'],
                        lost=valid and b['bought'] and not x['bought'],new=x['bought'] and not b['bought'],
                        extra=max(0,x['calls']-b['calls']),saved=max(0,b['calls']-x['calls']))
        result[arm]=dict(totals=totals,rows=rows,**v.c.info(v.variant(arm)))
    return dict(arms=result,inputs=t.m.f.digest([SINGLE,PAIRS,t.SHORT,t.OTHER,FREE]))


if __name__=='__main__':
    print(json.dumps(run(['base',*sys.argv[1:]]),sort_keys=True,indent=2))
