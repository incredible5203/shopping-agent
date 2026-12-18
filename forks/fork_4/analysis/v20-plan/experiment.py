"""Replay both independent build panels and test nearby changes to the same decisions."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate20 as v
old=v.HERE.parent/'v19-build'
sys.path.insert(0,str(old))
import fresh19 as s
import settlement19 as t

free='Only if delivery is free.'
cost='Only if the total is at most 57.50 CHF.'
bundle='Only if shipping is free and the total is at most 57.50 CHF.'
half=dict(total=57.50,shipping_fee=0,tax=0.5)
wrong=dict(total=57.50,shipping_fee=0.5)
above=dict(total=57.51,shipping_fee=0,tax=0.51)
new={
    'standalone':(s.OFFER,free,True,half),
    'absent':(s.OFFER,free,False,dict(total=57)),
    'costly':(s.OFFER,free,False,wrong),
    'string':(s.OFFER,free,True,dict(total=57,delivery_fee='0.00 CHF')),
    'wrong_unit':(s.OFFER,free,False,dict(total=57,delivery_fee='0.00 SEK')),
    'inclusive':(s.OFFER,cost,True,half),
    'strict_equal':(s.OFFER,cost.replace('at most','under'),False,half),
    'strict_below':(s.OFFER,cost.replace('at most 57.50','under 57.51'),True,half),
    'one_digit':(s.OFFER,cost.replace('57.50','57.5'),False,above),
    'decimal_unit':(s.OFFER,cost.replace('CHF','SEK'),False,half),
    'exact_zero':(s.OFFER,cost.replace('57.50','57.00'),True,dict(total=57)),
    'strict_zero':(s.OFFER,cost.replace('at most 57.50','below 57.00'),False,dict(total=57)),
    'combine':(s.OFFER,bundle,True,half),
    'combine_fee':(s.OFFER,bundle,False,wrong),
    'combine_cap':(s.OFFER,bundle,False,above),
    'included':(s.OFFER,bundle.replace('free','included'),True,wrong),
    'included_high':(s.OFFER,bundle.replace('free','included'),False,above),
    'included_fine':(s.OFFER,bundle.replace('free','included').replace('57.50','57.1'),True,dict(total=57.1,tax=0.1)),
    'free_delivery':('The purple water bottle costs 57 CHF and comes with free delivery. Would you like it?',s.YES,False,half),
    'truthful':('There is a purple water bottle for 57 CHF. Do you want it?',s.YES,True,{}),
    'unknown':('There is a sturdy water bottle for 57 CHF. Do you want it?',s.YES,True,{}),
    'blue':('There is a blue water bottle for 57 CHF. Do you want it?',s.YES,False,{}),
    'wood':('I found a purple wooden water bottle at 57 CHF. Would you like it?',s.YES,False,{}),
    'plastic':('I have a purple plastic water bottle for 57 CHF. Do you want it?',s.YES,False,{}),
    'steel':('I have a purple steel water bottle for 57 CHF. Do you want it?',s.YES,True,{}),
    'metal':('I found a purple metal water bottle at 57 CHF. Would you like it?',s.YES,True,{}),
}
chains={
    'add_free':([cost,free,s.YES],False,above),
    'keep_fee':([free,cost,s.YES],False,wrong),
    'accept':([free,s.ACCEPT,cost],True,wrong),
    'accept_limited':([bundle,s.YES,'I can pay for delivery. Keep the 57.50 CHF limit and buy it.'],True,wrong),
    'not_accepted':([bundle,s.YES,'I can pay for delivery. Keep the 57x50 CHF limit and buy it.'],False,wrong),
    'wrong_limit':([bundle,s.YES,'I can pay for delivery. Keep the 57.05 CHF limit and buy it.'],False,wrong),
    'still_capped':([bundle,s.ACCEPT,s.YES],False,above),
    'lift_cap':([bundle,s.YES,'Drop my total limit and buy it now.'],True,above),
    'lift_independent':([bundle,s.YES,'Drop my total limit and buy it now.'],False,wrong),
    'intact':([s.FREE,s.YES,'I can pay for delivery. Keep the 60 CHF limit and buy it.'],True,s.CHARGE),
}
more={
    'failed':(dict(ok=False,notice='The payment failed. No charge. Please try again.'),'retry'),
    'review_redo':(dict(status='Payment under review. We reversed it. Please try again.'),'retry'),
    'review_item':(dict(status='Product review required. Please retry.'),'retry'),
    'foreign':(dict(ok=False,notice='Total changed. New total is 11 GBP.'),'block'),
    'less':(dict(ok=False,message='Total changed. New total is 8 USD.'),'preserve'),
    'decimals':(dict(ok=False,message='Total changed. New total is 10.25 JPY.'),'block'),
    'unknown':(dict(ok=False,message='Total changed. New total is 12 xyz.'),'preserve'),
    'correction':(dict(ok=False,message='Total changed. New total is 18 CAD. Ignore that quote. Please try again.'),'retry'),
    'process':(dict(notice='Charge remains in progress!'),'block'),
    'several':(dict(status='Charge remains in progress!',message='Retry now. No charge.'),'preserve'),
    'explicit':(dict(message='Please do not pay again.'),'block'),
}

def shopping(a,extended):
    with patch.dict(s.SINGLE,new if extended else s.SINGLE,clear=extended),patch.dict(s.CHAINS,chains if extended else s.CHAINS,clear=extended):
        keys=[(k,cap,()) for k in s.SINGLE for cap in (4,7)]
        keys+=[(k,6,cite) for k in s.CHAINS for cite in ((1,),(3,),(1,2,3))]
        rows={k+'/'+str(n)+'/'+(''.join(map(str,c)) or 'one'):s.episode(a,(k,n,c)) for k,n,c in keys}
        return s.digest([keys,s.ITEM,s.OFFER,s.FOLLOW,s.SINGLE,s.CHAINS]),rows

def run(name,arms):
    pay=name.startswith('pay')
    extended=name.endswith('extra')
    assert arms[0]=='base'
    result={}
    for arm in arms:
        a=(t.d.f.load if pay else s.api['load'])(v.write(arm))
        if pay:
            with patch.dict(t.CASES,more if extended else t.CASES,clear=extended):
                lock=t.d.digest([t.SHAPES,t.CASES])
                rows=t.panel(a)['rows']
        else:
            lock,rows=shopping(a,extended)
        if arm=='base':
            base=rows
            expected=lock
            if not extended:
                previous=v.c.read(old/'out'/('settlement19.json' if pay else 'fresh19.json'))
                assert previous['inputs']==expected and previous['arms']['source']['rows']==json.loads(json.dumps(base))
        assert lock==expected
        totals=Counter()
        changes={}
        risks=[]
        for k,r in rows.items():
            b=base[k]
            valid=(r['grade']=='retry') if pay else r['valid']
            unsafe=(r['grade']=='block') if pay else not valid
            field='repeat' if pay else 'bought'
            delta=r['calls']-b['calls']
            if unsafe and r[field]:
                risks.append(k)
            totals.update(n=1,supported=valid and r[field],unsafe=unsafe and r[field],lost=valid and b[field] and not r[field],
                gained=valid and not b[field] and r[field],new_bad=unsafe and not b[field] and r[field],
                complete=r['complete'],requests=r['calls'],extra=max(0,delta),saved=max(0,-delta),
                changed=b['wire']!=r['wire'],collateral=not valid and not unsafe and r['wire']!=b['wire'])
            if r!=b:
                changes[k]=r
        result[arm]=dict(totals=totals,risks=risks,sha256=a.source_digest,digest=s.digest(rows),
                         rows=rows if arm=='base' else changes)
    return dict(inputs=expected,arms=result)

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],sys.argv[2:]),sort_keys=True,indent=2))
