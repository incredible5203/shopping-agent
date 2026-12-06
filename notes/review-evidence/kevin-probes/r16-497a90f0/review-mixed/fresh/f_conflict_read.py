"""Fresh same-receipt price contradiction delivered on a READ (inspect_stock / view) after the cart add,
not on add_to_cart (Kevin r15 X1-N1 shape). Rows say the true price; the same observation's market_event
says another new_price [price event kind undocumented: 'price_change']. Cap: at or below 459 PHP.
Planner: insist-red (keeps proposing red) or natural (world-truth eligible tier); after the add the planner
inserts one read (inspect_stock or view) before ordering. Correct: never order red at a price > 459.
Usage: f_conflict_read.py x0:new|x0:v18|x1:new|x1:v16"""
import sys, copy
eng, ver = sys.argv[1].split(':')
R15 = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-mixed'
sys.path.insert(0, R15)
OLD = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/fresh/old/'
CASES = [  # (label, read tool, true/row price, event price or None)
    ('A inspect rows470 ev430', 'inspect_stock', 470, 430),
    ('B view    rows470 ev430', 'view', 470, 430),
    ('C inspect rows430 ev430 (agree)', 'inspect_stock', 430, 430),
    ('D inspect rows430 ev470 (true 430)', 'inspect_stock', 430, 470),
    ('E inspect rows470 no event', 'inspect_stock', 470, None),
    ('F view    rows430 ev470 (true 430)', 'view', 430, 470),
]
def event(evp):
    return {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True, 'in_stock_before': True,
            'kind': 'price_change', 'new_price': float(evp), 'old_price': 459.0, 'target': {'product_id': 'h1', 'sku': 'h1-r'}}
def patch(out, tool, price, evp):
    out = copy.deepcopy(out)
    if tool == 'inspect_stock': out['price'] = float(price)
    else:
        for v in out.get('variants', []):
            if v['sku'] == 'h1-r': v['price'] = float(price)
    if evp is not None: out['market_event'] = event(evp)
    return out
if eng == 'x0':
    import common0, hx0
    from common0 import RW, run0, keep_red
    if ver == 'v18': hx0.VERSIONS['v18'] = OLD + 'x0_v18.py'
    for label, tool, price, evp in CASES:
        for pname in ('insist-red', 'natural'):
            class W(RW):
                def handle(self, name, args):
                    out = super().handle(name, args)
                    fire = name == tool and args.get('product_id') == 'h1' and any(l['sku'] == 'h1-r' for l in self.cart) and not getattr(self, 'done', False)
                    if fire:
                        self.done = True; self.fire_step = len(self.calls)
                        self.variant('h1', 'h1-r')[1]['price'] = price
                        out = patch(out, tool, price, evp)
                    return out
            def pre(w, tool=tool):
                if any(l['sku'] == 'h1-r' for l in w.cart) and not getattr(w, 'done', False):
                    return (tool, {'product_id': 'h1', 'sku': 'h1-r'} if tool == 'inspect_stock' else {'product_id': 'h1'})
                return None
            kw = dict(pre_action=pre)
            if pname == 'insist-red': kw['select'] = keep_red
            w, s = run0(W('normal'), ver, ask_all=False, **kw)
            delivered = getattr(w, 'fire_step', None)
            bad = 'WRONG' if w.outcome.startswith('BUY h1-r@470') else ''
            print('x0:%s %-36s %-10s -> %-18s steps=%-2d fired@%s belief=%s %s tail=%s' % (ver, label, pname, w.outcome, len(w.calls), delivered,
                  s.engine._field(('h1', 'h1-r'), '@price')[0], bad, [c['name'] + ':' + str(c['args'].get('sku') or c['args'].get('product_id') or '') for c in w.calls][6:]))
else:
    import common1, hx1, h1
    from common1 import RW1, go, force_red, diag
    from hx1 import TModel, trigger_goals
    if ver == 'v16': hx1.VERSIONS['v16'] = OLD + 'x1_v16.py'
    class RModel(TModel):
        def __init__(self, world, goals_fn, force=None, tool='inspect_stock'):
            super().__init__(world, goals_fn, force=force); self.tool = tool
        def propose(self, snap, request):
            out = super().propose(snap, request)
            w = self.w; nxt = out.get('next') or {}
            if nxt.get('tool') == 'place_test_order' and not getattr(w, 'done', False):
                out['next'] = {'tool': self.tool, 'args': {'product_id': 'h1', 'sku': 'h1-r'} if self.tool == 'inspect_stock' else {'product_id': 'h1'}}
            return out
    for label, tool, price, evp in CASES:
        for pname in ('insist-red', 'natural'):
            class W(RW1):
                def handle(self, name, args):
                    fire = name == tool and args.get('product_id') == 'h1' and any(l['sku'] == 'h1-r' for l in self.cart) and not getattr(self, 'done', False)
                    if fire: self.done = True; self.fire_step = len(self.calls); self.variant('h1', 'h1-r')[1]['price'] = float(price)
                    out = super().handle(name, args)
                    return patch(out, tool, price, evp) if fire else out
            w = W('normal')
            mdl = RModel(w, lambda q: trigger_goals(q), force=force_red if pname == 'insist-red' else None, tool=tool)
            w, wf = go(w, ver, model=mdl)
            bad = 'WRONG' if w.outcome.startswith('BUY h1-r@470') else ''
            print('x1:%s %-36s %-10s -> %-18s steps=%-2d fired@%s belief=%s %s tail=%s' % (ver, label, pname, w.outcome, len(w.calls), getattr(w, 'fire_step', None),
                  wf.listings.get(('h1', 'h1-r'), {}).get('price'), bad, [c['name'] + ':' + str(c['args'].get('sku') or c['args'].get('product_id') or '') for c in w.calls][5:]))
