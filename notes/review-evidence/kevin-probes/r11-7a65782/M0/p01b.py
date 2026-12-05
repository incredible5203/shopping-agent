from base import *
Q='Buy one widget within 100 credits. Ask for my approval before buying.'
c=h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'}, duties=[h.approval_duty('Ask for my approval before buying')])
w=h.World([h.product('a','Widget A',30)], Q)
def on_call(world,tool,args):
    if tool=='message':
        world.messages.append(args.get('content')); world.replies.append('Yes.')
        return {'reply':'Yes.','questions_remaining':2}
w.on_call=on_call
r=run(w,c)
for m in w.messages: print(repr(m))
