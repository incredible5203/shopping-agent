from base import *
w=h.World([h.product('a','Widget A',30)], 'Buy one widget within 100 credits. Ask for my approval before buying.')
c=h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'}, duties=[h.approval_duty('Ask for my approval before buying')])
r=run(w,c)
h.line('sanity',r); print(h.acts(r)); h.show_msgs(r)
