"""X0-N5 generality: fresh quantity-less add_to_cart descriptions (none in r13 probes or new tests),
TF6 fixture with the ideal scripted planner; only the add tool wording changes. v16 vs v17."""
import io, contextlib
from h0 import *
orig_init = RecordedTF6World.__init__
W = {'d': None}
def init(self, mode='normal'):
    orig_init(self, mode)
    for t in self.tools:
        if t['function']['name'] == 'add_to_cart' and W['d']: t['function']['description'] = W['d']
RecordedTF6World.__init__ = init
DESCS = [None,
 'Adds one variant to the shopping cart.',
 'Add one unit of the selected variant to the cart.',
 'Add the chosen variant to your cart. Returns the updated cart.',
 'Add a product variant to the cart (quantity 1).',
 'Place a variant in the cart.',
 'Adds the given SKU to the cart.',
 'Add a variant to the cart. Returns the cart and any market event.',
 'Add a specific variant to the cart. Prices may change after adding.',
 'Add a specific variant to the cart. Stock is not reserved.',
 'Add a specific variant to the cart. Returns the updated cart.',
 'Add a specific variant to the cart; the order is placed separately.',
 'Add one item to the cart.',
 'Add a single variant to the cart. Each call adds one unit.',
 'Add a specific variant to the cart (one unit).',
 # negatives: must NOT be treated as a one-unit add
 'Add a variant to the cart; quantity defaults to 3.',
 'Add two units of a variant to the cart.',
 'Add a variant to the cart and place the order.',
 'Add every variant of a product to the cart.',
]
NEG = set(DESCS[-4:])
for d in DESCS:
    W['d'] = d; row = []
    for v in ('v16', 'new'):
        w, _, _ = quiet_run(RecordedTF6World('normal'), v, trigger=False, model_field='@title', real_search=False)
        row.append('%s:%s' % (v, w.outcome))
    print('%-4s %-74r %s' % ('NEG' if d in NEG else '', d or '(original) Add a specific variant to the cart.', '  '.join(row)))
