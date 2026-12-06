"""X0: fresh quantity-less add_to_cart descriptions (team TF6 fixture, ideal planner); only the add-tool wording changes."""
from hx0 import *
import io, contextlib
orig_init = RecordedTF6World.__init__
W = {'d': None}
def init(self, mode='normal'):
    orig_init(self, mode)
    for t in self.tools:
        if t['function']['name'] == 'add_to_cart' and W['d']: t['function']['description'] = W['d']
RecordedTF6World.__init__ = init
DESCS = [None,
 'Add the specified product variant to the cart. Returns all items currently in the cart.',
 'Adds one unit of a variant to the cart (quantity is always 1).',
 'Add a variant to the cart; quantity defaults to 1.',
 'Add a variant to the cart (one unit per call).',
 'Adds the variant to your cart and returns the cart contents.',
 'Add a specific variant to the cart. Use inspect_cart to verify.',
 "Adds an item to the user's cart.",
 'Add a variant to cart.',
 'Puts the selected variant into the shopping basket.',
 'Add the given variant to the cart. Each call adds one unit.',
 'Add to cart.',
 'Add a specific variant to the cart. Ends nothing; the order is placed separately.',
]
for d in DESCS:
    W['d'] = d; row = []
    for v in ('old', 'new'):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            w, _ = run(RecordedTF6World('normal'), v, trigger=False, model_field='@title', real_search=False, label='')
        row.append('%s:%s' % (v, w.outcome))
    print('%-92r %s' % (d or '(original) Add a specific variant to the cart.', '  '.join(row)))
