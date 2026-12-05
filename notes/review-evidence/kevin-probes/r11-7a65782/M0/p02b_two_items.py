from base import *
Q2='Buy one widget and one gadget within 100 credits.'
def c2(appr=False):
    c=h.contract(items=[h.item('1','widget'),h.item('2','gadget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'}, lines_buy=True,
        duties=[h.approval_duty('Ask for my approval before buying')] if appr else ())
    return c
for appr in (False,True):
    q=Q2+(' Ask for my approval before buying.' if appr else '')
    for m in range(4,14):
        w=h.World([h.product('a','Widget A',30),h.product('g','Gadget G',20,category='gadgets')], q, max_steps=m, tools=h.plain_tools(lines_buy=True))
        r=run(w,c2(appr))
        print(f'appr={appr} max_steps={m:2d} fin={w.finished} buys={w.purchases} steps={len(w.calls)} acts={[c["name"] for c in w.calls]} stop={h.stops(r)[-1:]}')
