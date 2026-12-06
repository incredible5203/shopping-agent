"""X0-N2 generality: recorded TF6 stockout (red h1 lost on add) + a fourth product h4, a second
BL22B red listing, in shapes the new tests do not use. Planner: red first, then beige h2-b after the
loss; h4 is never viewed unless stated. Honest trigger."""
import sys, copy
from h0 import *
V = sys.argv[1] if len(sys.argv) > 1 else 'new'

class RW(LimWorld):
    def __init__(self, title='BL22B headphones red', h4_stock=True, search_hide=False, filter_only=False, search_stock_field=True):
        super().__init__('stockout')
        self.products.append({'product_id': 'h4', 'title': title, 'brand': 'Disney', 'facts': {'model': 'BL22B', 'condition': 'new'},
                              'variants': [{'sku': 'h4-r', 'price': 455, 'currency': 'PHP', 'in_stock': h4_stock, 'options': 'red'}]})
        self.search_hide, self.filter_only = search_hide, filter_only
    def handle(self, name, args):
        out = super().handle(name, args)
        if name == 'search' and (self.search_hide or self.filter_only):
            out = copy.deepcopy(out); out['results'] = [r for r in out['results'] if r['product_id'] != 'h4']
        return out

def beige_after_add(w):
    if any(c['name'] == 'add_to_cart' for c in w.calls):
        p, v = w.variant('h2', 'h2-b'); return (p, v)
    p, v = w.variant('h1', 'h1-r'); return (p, v)
def no_h4(p): return p['product_id'] != 'h4'
def do_filter(w):
    if w.filter_only and not any(c['name'] == 'filter' for c in w.calls):
        return ('filter', {'max_price': 459})
def case(label, expect, world, view_filter=no_h4, pre=None):
    CAPS.clear()
    w, tele, out = quiet_run(world, V, ask_all=False, select=beige_after_add, view_filter=view_filter, pre_action=pre)
    s = CAPS[-1]
    vis = sorted(k for k in getattr(s, 'visible_offer_keys', {}) if k[0] == 'h4')
    ok = w.outcome == expect if not expect.startswith('NOT ') else w.outcome != expect[4:]
    print('%-4s %-72s -> %-12s steps=%-2d expect %s; h4 visible_keys=%s; h4 viewed=%s' % ('OK' if ok else 'XX', label, w.outcome, len(w.calls), expect, vis, any(c['name'] == 'view' and c['args']['product_id'] == 'h4' for c in w.calls)))
    print('       calls:', calls(w))
print('##### version', V)
case('R0 control: h4 not in any result (never visible)', 'BUY h2-b', RW(search_hide=True))
case('R1 h4 red visible in search, unopened (r13 shape)', 'NOT BUY h2-b', RW())
case('R2 h4 visible in search, title has no colour ("BL22B headphones")', 'NOT BUY h2-b', RW(title='BL22B headphones'))
case('R3 h4 visible ONLY in a filter result (search hides it)', 'NOT BUY h2-b', RW(filter_only=True), pre=do_filter)
case('R4 h4 visible in search with in_stock:false, unopened', 'BUY h2-b', RW(h4_stock=False))
case('R5 h4 visible, opened, truly out of stock', 'BUY h2-b', RW(h4_stock=False), view_filter=None)
case('R6 h4 visible, opened, in stock (must not buy beige)', 'NOT BUY h2-b', RW(), view_filter=None)
