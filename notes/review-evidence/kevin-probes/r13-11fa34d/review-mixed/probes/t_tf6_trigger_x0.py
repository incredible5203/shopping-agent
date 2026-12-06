"""X0: TF6 recorded-shape stockout WITH the optional selected_offer_loss trigger, plus negative twins.
World: tests/r3_tf6_world.RecordedTF6World with search reduced to the recorded {action,results} shape (no total/complete).
Planner: the team's ideal scripted planner (r12 exp_tf6) with model field 'model' eq 'BL22B' (observed facts.model)."""
from hx0 import *
W = RecordedTF6World
print('##### positive')
for v in ('new', 'old'):
    run(W('stockout'), v, label='A1 stockout + honest trigger (shopper Yes.)')
run(W('stockout'), label='A1b same, no coverage claim', coverage_claim=False)
run(W('stockout'), label='A2 stockout + trigger, ack-only shopper {"sent":true}', sent_only=True)
w = W('stockout'); w.shopper = lambda t, s: ''
run(w, label='A3 stockout + trigger, empty reply ""')
run(W('stockout'), label='A4 stockout, NO trigger (control)', trigger=False)
run(W('stockout'), label='A5 trigger with @title-contains model test', model_field='@title')
run(W('normal'), label='A6 normal + trigger')
run(W('stockout'), label='A7 stockout + trigger, ask only selected', ask_all=False)
print('##### negative twins')
run(W('stockout'), label='N1 skip tier to_tier=2', to_tier=2)
w = W('stockout'); w.products[1]['variants'][0]['in_stock'] = False
run(w, label='N1b valid trigger, beige OOS -> planner picks QX9 (tier 2)')
run(W('normal'), label='N2 no loss: red in stock, planner forced to beige', select=lambda w: (w.products[1], w.products[1]['variants'][0]))
class Unrel(RecordedTF6World):
    def handle(self, name, args):
        out = super().handle(name, args)
        if name == 'add_to_cart' and args['sku'] == 'h1-r':
            self.variant('h3', 'h3-r')[1]['in_stock'] = False
            out['market_event'] = {'kind': 'stockout', 'contract_version': 'oro_event_v3', 'target': {'product_id': 'h3', 'sku': 'h3-r'}, 'in_stock_before': True, 'in_stock_after': False, 'old_price': 399, 'new_price': None, 'currency': 'PHP'}
        return out
sel = {'n': 0}
def red_then_beige(w):
    return (w.products[1], w.products[1]['variants'][0]) if any(c['name'] == 'add_to_cart' for c in w.calls) else None
class Unrel2(Unrel):
    def handle(self, name, args):
        out = super().handle(name, args)
        return out
w = Unrel('normal')
def rm_red_after_add(patch, world):
    pass
run(w, label='N3 unrelated QX9 stockout event at red add; planner then picks beige', select=red_then_beige)
class Inspect(RecordedTF6World):
    def handle(self, name, args):
        if name == 'inspect_stock' and args['sku'] == 'h1-r' and self.variant('h1','h1-r')[1]['in_stock']:
            self.variant('h1', 'h1-r')[1]['in_stock'] = False
            out = super().handle(name, args)
            out['market_event'] = {'kind': 'stockout', 'contract_version': 'oro_event_v3', 'target': {'product_id': 'h1', 'sku': 'h1-r'}, 'in_stock_before': True, 'in_stock_after': False, 'old_price': 459, 'new_price': None, 'currency': 'PHP'}
            return out
        return super().handle(name, args)
run(Inspect('normal'), label='N5 red stockout seen on inspect_stock before any cart add', inspect_before_add=True)
