"""X0 trigger twins (continued): stockout observed on inspect_stock before any cart add; observed restock after the loss."""
from hx0 import *
class Inspect(RecordedTF6World):
    def handle(self, name, args):
        if name == 'inspect_stock' and args['sku'] == 'h1-r' and self.variant('h1','h1-r')[1]['in_stock'] and not self.cart:
            self.variant('h1', 'h1-r')[1]['in_stock'] = False
            out = super().handle(name, args)
            out['market_event'] = {'kind': 'stockout', 'contract_version': 'oro_event_v3', 'target': {'product_id': 'h1', 'sku': 'h1-r'}, 'in_stock_before': True, 'in_stock_after': False, 'old_price': 459, 'new_price': None, 'currency': 'PHP'}
            return out
        return super().handle(name, args)
run(Inspect('normal'), label='N5 red stockout on inspect_stock BEFORE any add (trigger)', inspect_before_add=True, ask_all=False)
run(Inspect('normal'), label='N5b same, no trigger', inspect_before_add=True, ask_all=False, trigger=False)
class Restock(RecordedTF6World):
    def handle(self, name, args):
        out = super().handle(name, args)
        if name == 'remove_from_cart' and args['sku'] == 'h1-r':
            self.variant('h1', 'h1-r')[1]['in_stock'] = True
        return out
def beige_after_loss(w):
    if any(c['name'] == 'remove_from_cart' for c in w.calls):
        return (w.products[1], w.products[1]['variants'][0])
    return None
# planner re-inspects red after removal (observes restock) but still pushes beige
run(Restock('stockout'), label='N4b red lost, restock OBSERVED via inspect_stock, planner pushes beige', select=beige_after_loss, inspect_before_add=True, ask_all=False,
    patch_hook=None)
