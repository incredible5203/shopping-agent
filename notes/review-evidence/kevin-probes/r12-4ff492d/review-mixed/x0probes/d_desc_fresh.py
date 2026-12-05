"""Team's own live TF6 fixture (complete-flag catalog, ideal planner), changing ONLY the
wording of the quantity-less add_to_cart tool description."""
import io, contextlib
import exp_tf6
from r3_tf6_world import RecordedTF6World
orig_init = RecordedTF6World.__init__
WORDING = None
def init(self, mode='normal'):
    orig_init(self, mode)
    for t in self.tools:
        if t['function']['name'] == 'add_to_cart' and WORDING:
            t['function']['description'] = WORDING
RecordedTF6World.__init__ = init
for w in [None, 'Add an item to the cart.', 'Adds the chosen SKU to the shopping cart.', 'Add product variant to cart.', 'Put a variant in the cart.', 'Add one SKU to the cart.', 'Adds a variant to your basket.', 'Add this variant to the cart.']:
    WORDING = w
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        world = exp_tf6.run('normal')
    print('%-52r -> %s (env steps %d)' % (w or 'Add a specific variant to the cart. (original)', world.outcome, len(world.calls)))
