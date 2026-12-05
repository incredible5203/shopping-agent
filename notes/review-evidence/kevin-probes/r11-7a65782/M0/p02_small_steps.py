"""max_steps sweep: does the agent finish when a finish was feasible?"""
from base import *
QA='Buy one widget within 100 credits. Ask for my approval before buying.'
QN='Buy one widget within 100 credits.'
def ca():
    return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'}, duties=[h.approval_duty('Ask for my approval before buying')])
def cn():
    return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'})
Q2='Buy one widget and one gadget within 100 credits.'
def c2():
    return h.contract(items=[h.item('1','widget'),h.item('2','gadget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'})
for label,q,cf,prods in [('approval',QA,ca,[h.product('a','Widget A',30)]),('no-approval',QN,cn,[h.product('a','Widget A',30)]),
                        ('two-items',Q2,c2,[h.product('a','Widget A',30),h.product('g','Gadget G',20,category='gadgets')])]:
    for m in range(3,13):
        w=h.World(copy.deepcopy(prods), q, max_steps=m)
        r=run(w,cf())
        print(f'{label:12s} max_steps={m:2d} fin={w.finished} buys={len(w.purchases)} steps={len(w.calls)} acts={[c["name"] for c in w.calls]} stop={h.stops(r)[-1:]}')
