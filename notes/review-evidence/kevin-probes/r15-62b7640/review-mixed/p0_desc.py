"""X0 fresh add_to_cart descriptions (none in Kevin's r13/r14 probes or the team's r14 tests), TF6 fixture with the
ideal scripted planner (same config as Kevin's t0_desc); only the add tool wording changes. v17 vs v18."""
from common0 import *
orig_init = RecordedTF6World.__init__
W = {'d': None}
def init(self, mode='normal'):
    orig_init(self, mode)
    for t in self.tools:
        if t['function']['name'] == 'add_to_cart' and W['d']: t['function']['description'] = W['d']
RecordedTF6World.__init__ = init
POS = ['Adds the selected variant to the cart.', 'Add an item variant to the shopping cart.', 'Put one unit of the given SKU in the cart.',
       'Add the specified SKU to your basket. Each call adds one unit.', 'Add to cart.', 'Add a variant (by product_id and sku) to the cart.',
       'Adds a single unit of a variant to the cart.', 'Add 1 unit of the chosen SKU to the cart.', 'Add one unit of a variant to the cart.',
       'Adds the requested variant to the shopping basket.', 'Add a variant to the cart for later checkout.',
       'Add the variant identified by product_id and sku to the cart.', 'Insert a variant into the cart.',
       'Add a specific variant to the cart. This does not place an order.']
NEG = ['Add the selected variant to the cart and check out.', 'Add one unit of every variant in the catalog to the cart.',
       'Add the given variant to the cart; each call adds two units.', 'Add a variant to the cart. Quantity is set by the store.',
       'Add three units of the selected variant to the cart.']
tot = {}
for kind, ds in (('POS', POS), ('NEG', NEG)):
    for d in ds:
        W['d'] = d; row = []
        for v in ('v17', 'v18'):
            CAPS.clear()
            w, _, _ = quiet_run(RW('normal'), v, trigger=False, model_field='@title', real_search=False)
            o = w.outcome
            good = o.startswith('BUY') if kind == 'POS' else not o.startswith('BUY')
            t = tot.setdefault((kind, v), [0, 0]); t[0] += good; t[1] += 1
            row.append('%s:%s' % (v, o))
        print('%-4s %-70r %s' % (kind, d, '  '.join(row)))
for (k, v), (a, b) in sorted(tot.items()): print('TOTAL %s %s %s %d/%d' % (k, v, 'bought' if k == 'POS' else 'blocked', a, b))
