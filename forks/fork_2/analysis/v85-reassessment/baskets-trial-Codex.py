"""Disposable probes. No imports from a live service."""
ANCHOR='        moves=self.reply_moves(calls,cart)\n        out={}\n'
GATE="""        if(self.left()==2 and verdict and len(calls)==len(moves)==1 and moves[0][2]and moves[0][1]in now
and self.items and self.role('buy')and self.cart_sets(cart)and self.current_view()
and not(self.process or self.mandate or self.buys or self.checkout_pending or self.refused_orders or self.failed_edits or self.checkout_quote_pending)
and self.assignments_fit(self.positive_cart())):
            return{moves[0][0]:'Not run: a removal, replacement and finish need three steps. Recheck requirements and permission.'}
"""
BEFORE=" FINAL STEPS: check out now when the cart holds a line for each item; end without a purchase only when your search showed that an item has no fitting listing (running out of steps does not show that)."
AFTER=" FINAL STEPS: reserve the required steps and a finish. Before a swap count removal and replacement. Buy only if all needs, checks and permission hold. Lack of time does not prove no fit."
def veto(source):
    assert source.count(ANCHOR)==1
    return source.replace(ANCHOR,ANCHOR+GATE)
def patch(source: str)->str:
    assert source.count(BEFORE)==1
    return source.replace(BEFORE,AFTER)
