"""Record paths are compiled once, from tool schemas only (no observation yet), and never checked or repaired.
A plausible wrong guess for one field silently makes every offer unpurchasable."""
from base import *
Q='Buy one widget within 100 credits.'
def c(): return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'})
def mutate(path_role,newpath,which='detail'):
    cc=c()
    for a in cc['actions']:
        if a['role']==which: a['records'][path_role]=newpath
    return cc
for label,cc in [('exact paths',c()),
                 ("detail stock path ['stock'] (actual key 'in_stock')",mutate('stock',['stock'])),
                 ("detail unit path ['currency_code'] (actual 'currency')",mutate('unit',['currency_code'])),
                 ("search rows ['products'] (actual 'results')",mutate('rows',['products'],'search'))]:
    w=h.World([h.product('a','Widget A',30)],Q)
    r=run(w,cc)
    print(f'{label:55s} fin={w.finished} buys={len(w.purchases)} steps={len(w.calls)}/30 acts={[x["name"] for x in w.calls]} stop={h.stops(r)[-1:]}')
