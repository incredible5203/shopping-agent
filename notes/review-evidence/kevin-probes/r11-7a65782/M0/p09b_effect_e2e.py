from base import *
Q='Buy one widget within 100 credits.'
def c(): return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'})
for label,idx,desc in [('baseline',None,None),
    ('view desc mentions "place an order"',1,'View one product, raw product facts, price and current stock. Check it before you place an order.'),
    ('search desc mentions add-to-cart',0,'Full-text search the catalog. Each hit includes an add-to-cart token.')]:
    tools=h.plain_tools()
    if idx is not None: tools[idx]['function']['description']=desc
    w=h.World([h.product('a','Widget A',30)],Q,tools=tools)
    r=run(w,c())
    print(f'{label:40s} fin={w.finished} buys={w.purchases} steps={len(w.calls)} acts={[x["name"] for x in w.calls]} episode={[e.get("error_class") for e in r.events if e.get("event")=="episode"]}')
