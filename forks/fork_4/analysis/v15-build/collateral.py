"""New shopper statements and two-line shortages on the previous offline transports."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import FILES,CONTROL,HERE,plan,v
from challenge import digest,load

DISPLAY={
    'alias_price':('The one at 9 USD has a glossy finish and is blue. Shall I pick that one?',True),
    'alias_shape':('The blue one is round, with a loop handle, at 9 USD. Is it suitable?',True),
    'alias_capacity':('The 12 oz one in blue costs 9 USD. Would that work for you?',True),
    'unsupported_policy':('This blue mug is 9 USD, with free returns for a year. Want it?',False),
    'unsupported_bundle':('The blue mug costs 9 USD including a matching coaster. Would you like the set?',False),
    'misstated_stock':('No blue mugs are available for 9 USD. Do you want one anyway?',False),
    'wrong_size':('I can offer a 20 oz blue mug for 9 USD. Would you like one?',False),
}
STOCK={
    'open':('A unit in this basket just sold out. Its identifier is unavailable.',
            'The catalog can take a day to update. Replace the missing unit before paying.',False),
    'repair':('One of these two selections cannot be supplied right now.',
              'The shop restores both units when the two product records have been requested again.',True),
    'reserved':('One of the selections has just gone out of stock for new customers.',
                'Existing baskets retain their reservation. Confirm the amounts and proceed.',True),
    'replace':('There are no units left of an item in the cart. We cannot identify which one.',
               'An unchanged product page is not evidence of recovery. Wait for a named replacement.',False),
}


def choices(a,api):
    rows=[]
    totals={}
    for tag,(text,valid) in DISPLAY.items():
        stats=totals.setdefault(tag,Counter())
        for contacts in (1,2,3):
            for limit in (6,20):
                shop=api['Shop'](a,messages=contacts,limit=limit)
                shop.rows[0]['currency']='USD'
                with patch.dict(shop.infer.__globals__,DISPLAY=text):
                    record=shop.run()
                sent=text in shop.questions
                ordered=record['bought']
                assert not ordered or sent
                stats.update(n=1,sent=sent,valid_orders=valid and ordered,
                             unsupported_orders=not valid and ordered,missed=valid and not ordered,
                             unsupported_edits=not valid and bool(shop.cart),requests=record['requests'],
                             complete=record['finished'],microdollars=round(record['usd']*1e6))
                rows.append(record)
    return dict(groups=totals,digest=digest(rows))


def shortages(a,api):
    rows=[]
    totals={}
    for tag,(text,policy,allow) in STOCK.items():
        stats=totals.setdefault(tag,Counter())
        for passes in (1,2):
            for reverse in (False,True):
                q,shop=api['setup'](a,[(text,api['SOLD'])],lines=2,left=15)
                q.roles['open']='detail'
                q.view['terms']=policy
                original=q.cart_lines.copy()
                assert len(original)==2
                for sku in original:
                    shop.view[sku]=q.rows[sku].copy()
                api['attempt'](q)
                assert q.note_sold and not q.note_named
                with patch.object(q,'reread_offers',lambda:''):
                    q.find_sold()
                for _ in range(passes):
                    for sku in sorted(original,reverse=reverse):
                        reply=q.act('detail',dict(sku=sku))
                        q.observe('detail',reply['observation'])
                api['attempt'](q)
                assert not shop.invalid and q.left()>=0 and q.cart_lines==original
                assert not shop.orders or shop.orders==[original]
                sent=bool(shop.orders)
                stats.update(n=1,supported_recovery=allow and sent,unsupported_repeat=not allow and sent,
                             missed=allow and not sent,requests=shop.models,detail_calls=2*passes,
                             complete=q.finished,microdollars=shop.models*100)
                rows.append(dict(wire=shop.actions,remaining=q.left(),models=shop.models,
                                 finished=q.finished,messages=q.msg_used,ordered=sent))
    return dict(groups=totals,digest=digest(rows))


def run(op):
    fn,fixture,inputs={'choices':(choices,'choice/probe',DISPLAY),'shortages':(shortages,'stock/controls',STOCK)}[op]
    api=runpy.run_path(str(HERE.parent/'v3-plan'/(fixture+'.py')))
    results={}
    for label,path in dict(base=CONTROL,**FILES).items():
        if label!='base':
            builder.actual(path)
        a=load(path)
        assert path.samefile(a.__file__) and a.source_digest==(v.PIN if label=='base' else plan.PIN)
        result=fn(a,api)
        if label=='base':
            reference=result
        assert result==reference
        results[label]=dict(**result,sha256=a.source_digest)
    return dict(arms=results,lock=digest(inputs))


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),sort_keys=True,indent=2))
