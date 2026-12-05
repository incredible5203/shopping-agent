"""Ordinary money operand spellings: currency symbol, unit-before-number, thousands separator.
The compiler is honest (amount, literal unit, verbatim quote) and, if asked by the R10 monetary
diagnostic, adds money_uncertainty with the verbatim clause."""
from base import *
def case(query, quote, value, unit, price, currency):
    c=h.contract(items=[h.item('1','widget')], budget={'value':value,'unit':unit,'quote':quote,'strict':True})
    w=h.World([h.product('a','Widget A',price,currency=currency)], query)
    def retry(n,payload,proxy):
        if proxy.purpose(payload)!='compile': return NotImplemented
        data=json.loads(payload['messages'][-1]['content']); rep=data.get('repair',{})
        out=copy.deepcopy(c)
        if rep: out['money_uncertainty']={'quote':quote}
        return {'model':payload['model'],'choices':[{'finish_reason':'stop','message':{'content':json.dumps(out)}}],'usage':{'cost':0.001}}
    r=run(w,c,reject=retry)
    reps=[json.loads(p['messages'][-1]['content']).get('repair',{}).get('detail','')[:70] for p in r.proxy.requests if r.proxy.purpose(p)=='compile']
    print(f'{query!r:50s} fin={w.finished} buys={len(w.purchases)} env_steps={len(w.calls)} msgs={len(w.messages)} compile_errors={reps}')
case('Buy one widget under 50 USD.','under 50 USD',50,'USD',30,'USD')
case('Buy one widget under $50.','under $50',50,'$',30,'$')
case('Buy one widget under $50.','under $50',50,'USD',30,'USD')
case('Buy one widget for less than 1,299 PHP.','less than 1,299 PHP',1299,'PHP',999,'PHP')
case('Buy one widget for less than PHP 1299.','less than PHP 1299',1299,'PHP',999,'PHP')
case('Buy one widget for less than ₱1299.','less than ₱1299',1299,'₱',999,'₱')
case('Buy one widget, max 50 USD.','max 50 USD',50,'USD',30,'USD')
case('Buy one widget under 50 USD (about 2,800 PHP).','under 50 USD',50,'USD',30,'USD')
