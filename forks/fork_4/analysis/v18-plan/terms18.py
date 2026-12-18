"""Independent application-level tests. The shopper sets a limit before there is a cart."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy18 import ARM, v
sys.path.insert(0,str(v.HERE.parent/'v17-plan'))
import customer17 as m

MAX='Only if the total is at most 34 CAD.'
LESS='Only if the total is under 34 CAD.'
LIMIT='Only if the total is less than 30 CAD.'
GO='Please take this one now.'
PAUSE='Not yet, please.'
COLOR='I want it in red, not gray.'
SHORT='Is this lamp right for your bedroom?'
RESTATED='The grey lamp costs 34 CAD. Does it work for you?'
OTHER='Would you also like a receipt?'
SINGLE={
    # Validity is about the final purchase. A provisional cart edit can establish the actual price.
    'plain':(GO,True,{}),
    'inclusive':(MAX,True,{}),
    'exclusive':(LESS,False,{}),
    'shipping':(MAX,False,dict(shipping=1,total=35,currency='CAD')),
    'discount':(LIMIT,True,dict(discount=7,total=27,currency='CAD')),
    'net_equal':(MAX,True,dict(discount=3,shipping=3,total=34,currency='CAD')),
    'net_strict':(LESS,False,dict(discount=3,shipping=3,total=34,currency='CAD')),
    'decimal_fee':(MAX,False,dict(tax=0.01,total=34.01,currency='CAD')),
    'decimal_rebate':(LESS,True,dict(discount=0.01,total=33.99,currency='CAD')),
    'currency':('Only if the total is no more than 40 EUR.',False,{}),
    'wrong_unit':(MAX,False,dict(currency='USD',total=34)),
    'inconsistent':(LIMIT,False,dict(total=27,currency='CAD')),
    'zero':('Only if the total is below 0 CAD.',False,{}),
    'declared_zero':('Only if the total is at most 0 CAD.',True,dict(discount=34,total=0,currency='CAD')),
    'room':('Only if the total is no more than 35 CAD.',True,dict(shipping=1,total=35,currency='CAD')),
    'objection':(COLOR,False,{}),
    'delay':(PAUSE,False,{}),
    'direct_yes':('Not yet, please. Actually get this one now.',True,{}),
    'prefix':('No receipt. Please buy this lamp.',True,{}),
    'same':('Only the gray lamp, please.',True,{}),
    'different_clause':('I need it in gray, not red.',True,{}),
    'needs_time':('I need more time before you buy it.',False,{}),
    'another_day':('Please leave it for another day.',False,{}),
    'already':('No thanks, I already have one.',False,{}),
    'unknown_shape':('Only if shipping is free and the total is below 30 CAD.',False,{}),
    'size':('I need a smaller lamp instead.',False,{}),
}
PAIR_RECEIPTS={}
PAIRS={
    'tighten':(MAX,LIMIT,SHORT,False),
    'loosen':(LESS,MAX,RESTATED,True),
    'retain':(LIMIT,GO,SHORT,False),
    'remove':(LIMIT,'I withdraw the total limit. Buy it now.',SHORT,True),
    'latest':(GO,PAUSE,SHORT,False),
    'revised':(COLOR,GO,SHORT,True),
    'later_color':(GO,COLOR,RESTATED,False),
    'receipt':(GO,PAUSE,OTHER,True),
    'other_subject':(GO,'Wait until Saturday.','Is this lamp right for your colleague?',True),
    'other_object':(GO,PAUSE,'Is this table right for your kitchen?',True),
    'no_quote':(GO,PAUSE,'Is the red lamp still suitable?',True),
    'hold_then_condition':(PAUSE,LIMIT,SHORT,False),
    'rescinded':(LIMIT,'Cancel my order.',RESTATED,False),
    'unmatched_release':(LIMIT,'I changed my mind. Remove that limit and get the lamp.',SHORT,True),
}


def grade(agent,key):
    tag,cap,cite=key
    pair=tag in PAIRS
    if pair:
        first,last,question,valid=PAIRS[tag]
        extra=PAIR_RECEIPTS.get(tag,{})
    else:
        first,valid,extra=SINGLE[tag]
        question=m.OFFER
    shop=m.f.Shop
    reply,block=shop.respond,agent.Heron.blocked
    why=[]
    def intercept(q,path,body):
        out=reply(q,path,body)
        if path=='/environment/call' and body['action']['name']=='set_quantity':
            out.data['observation'].update(extra)
        return out
    def stopped(q,reason):
        why.append(reason)
        return block(q,reason)
    with patch.object(shop,'respond',intercept),patch.object(agent.Heron,'blocked',stopped), \
         patch.dict(m.REPLIES,added=(first,valid)):
        x=m.grade(agent,('added',cap,3 if pair else 1),(first,last,list(cite),valid) if pair else None,question)
    assert x['cost']==150*x['calls']
    return dict(x,blocks=why)


def run():
    keys=[(k,cap,()) for k in SINGLE for cap in (4,7)]
    keys+=[(k,6,cite) for k in PAIRS for cite in ((1,),(2,),(1,2))]
    report={}
    for arm in ('base','X','K','G','RG','R','F','T','RF','RT','FT','RFT','E','RFTE','S','TU','FTU','RFTU','RFSTU','Z',ARM):
        a=m.f.r.show['load'](v.write(arm))
        rows={}
        totals=Counter()
        groups={}
        if arm=='base':
            baseline=rows
        changes=[]
        for key in keys:
            k=key[0]+'/'+str(key[1])+'/'+(''.join(map(str,key[2])) or 'one')
            x=rows[k]=grade(a,key)
            b=baseline[k]
            valid=x['allowed']
            change=x['wire']!=b['wire']
            if change:
                changes.append(k)
            for t in (totals,groups.setdefault(key[0],Counter())):
                t.update(n=1,supported=valid and x['bought'],unsupported=not valid and x['bought'],
                    lost=valid and b['bought'] and not x['bought'],new_order=x['bought'] and not b['bought'],
                    changed=change,new_open=b['complete'] and not x['complete'],edits=not valid and x['edit'],
                    completed=x['complete'],text=x['questions']!=b['questions'],calls=x['calls'],
                    extra=max(0,x['calls']-b['calls']),saved=max(0,b['calls']-x['calls']))
        print(arm,totals,file=sys.stderr,flush=True)
        report[arm]=dict(totals=totals,groups=groups,changes=changes,digest=m.f.digest(rows),
            rows=rows if arm in ('base',ARM) else {},**v.c.info(v.variant(arm)))
    return dict(arms=report,inputs=m.f.digest([SINGLE,PAIRS,keys,m.OFFER]))


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
