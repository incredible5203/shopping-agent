"""Message observation with an extra metadata key (world-defined shape) vs single-key."""
from base import *
Q='Buy one widget within 100 credits. Ask for my approval before buying.'
def contract():
    return h.contract(items=[h.item('1','widget')], budget={'value':100,'unit':'credits','quote':'within 100 credits'}, duties=[h.approval_duty('Ask for my approval before buying')])
shapes={
 'single {"reply"}': lambda rep: {'reply':rep},
 'plain string': lambda rep: rep,
 '{"reply", "questions_remaining"}': lambda rep: {'reply':rep,'questions_remaining':2},
 '{"sent", "reply"}': lambda rep: {'sent':True,'reply':rep},
 '{"from":"shopper","text"}': lambda rep: {'from':'shopper','text':rep},
}
for name,shape in shapes.items():
    w=h.World([h.product('a','Widget A',30)], Q)
    def on_call(world,tool,args,shape=shape):
        if tool=='message':
            world.messages.append(args.get('content')); world.replies.append('Yes.')
            return shape('Yes.')
        return None
    w.on_call=on_call
    r=run(w,contract())
    h.line(name,r); print('   ',h.acts(r)); print('   stops',h.stops(r))
