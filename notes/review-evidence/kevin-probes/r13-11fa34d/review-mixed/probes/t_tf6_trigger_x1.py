"""X1: TF6 recorded-shape stockout WITH the optional selected_offer_loss trigger honestly encoded, plus negative twins.
World: r12 RealTF6World (recorded TF6 tool schemas; search {action,results}; add_to_cart {added,cart,market_event};
inspect_cart price_at_add only). Model: IdealModel (asks membership, adds, orders) with the trigger encoding."""
import sys, copy
from hx1 import *

def RED(l): return l['id'] == 'h1'
class World(RealTF6World):
    def __init__(self, mode='normal', beige_oos=False, restock=False, event_target=None, inspect_event=False, **kw):
        super().__init__(mode, **kw)
        self.restock, self.event_target, self.inspect_event = restock, event_target, inspect_event
        if beige_oos: self.products[1]['variants'][0]['in_stock'] = False
    def handle(self, name, args):
        if self.inspect_event and name == 'inspect_stock' and args.get('sku') == 'h1-r':
            v = self.variant('h1', 'h1-r')[1]
            if v['in_stock']:
                v['in_stock'] = False
                out = super().handle(name, args)
                out['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': False, 'in_stock_before': True, 'kind': 'stockout', 'new_price': None, 'old_price': 459.0, 'target': {'product_id': 'h1', 'sku': 'h1-r'}}
                return out
        out = super().handle(name, args)
        if name == 'add_to_cart' and self.event_target and args.get('sku') == 'h1-r':
            # unrelated event on another SKU; red unaffected
            out['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': False, 'in_stock_before': True, 'kind': 'stockout', 'new_price': None, 'old_price': 399.0, 'target': {'product_id': self.event_target[0], 'sku': self.event_target[1]}}
            p, v = self.variant(*self.event_target); v['in_stock'] = False
        if name == 'remove_from_cart' and self.restock and args.get('sku') == 'h1-r':
            self.variant('h1', 'h1-r')[1]['in_stock'] = True
        return out

def go(label, version='new', mode='stockout', goals_kw={}, force=None, shopper=None, world_kw={}, max_steps=None):
    m = load(version); w = World(mode, shopper=shopper, max_steps=max_steps, **world_kw)
    run(m, w, TModel(w, lambda q: trigger_goals(q, **goals_kw), force=force))
    wf = m._captured[-1]
    print('%-62s %-4s %s' % (label, version, summary(w, wf)))
    return w, wf

print('##### positive: recorded stockout, honest trigger (model field=model eq bl22b, red soft, tiers [model+red]>[model]>[])')
for v in ('new', 'old'):
    go('A1 stockout, trigger, shopper Yes.', v)
go('A2 stockout, trigger, shopper empty ""', shopper=lambda t: '')
go('A3 stockout, trigger, shopper ack {"sent":true}', shopper=lambda t: {'sent': True})
go('A4 stockout, NO trigger (control)', goals_kw={'trigger': False})
go('A5 stockout, trigger but model test @title contains', goals_kw={'model_field': '@title'})
go('A6 normal (no loss), trigger', mode='normal')
print('##### negative twins')
go('N1 skip tier (to_tier=2), beige OOS, model targets QX9', goals_kw={'to_tier': 2}, world_kw={'beige_oos': True})
go('N1b valid trigger, beige OOS -> model targets QX9 (tier 2)', world_kw={'beige_oos': True})
go('N2 no loss: red in stock, model forced to beige', mode='normal', force=lambda ls: next((l for l in ls if l['id'] == 'h2' and l.get('opened')), None) if all(l.get('opened') for l in ls if l['id'] in ('h1','h2','h3')) else False)
go('N3 unrelated event (QX9 stockout) at red add; model forced beige', mode='normal', world_kw={'event_target': ('h3', 'h3-r')},
   force=lambda ls: next((l for l in ls if l['id'] == 'h2' and l.get('opened')), None) if any(l['id']=='h1' and l.get('opened') for l in ls) else False)
go('N4 red lost then restocked on removal; model picks by tiers', world_kw={'restock': True})
go('N5 stockout seen on inspect_stock BEFORE cart add (no cart line)', mode='normal', world_kw={'inspect_event': True},
   force=None)
