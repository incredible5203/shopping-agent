"""Step-limit sweep 1-30 for f_conflict_read case A/B (rows 470 + event 430 on a read after add).
Asserts the event-carrying observation was delivered (recorded in the world's observation log at the read step).
FRESH r17 search receipt (--noevent: rows only); v18/v16=497a90f0. Usage: f_search_sweep17.py x0:new|x1:new|x0:v18|x1:v16"""
import sys, copy
eng, ver = sys.argv[1].split(':')
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-mixed')
OLD = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/fresh/old/'
def event(evp):
    return {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': True, 'in_stock_before': True,
            'kind': 'price_change', 'new_price': float(evp), 'old_price': 459.0, 'target': {'product_id': 'h1', 'sku': 'h1-r'}}
def patch(out, tool, price, evp):
    out = copy.deepcopy(out)
    for row in out.get('results', []):
        if row.get('sku') == 'h1-r': row['price'] = float(price)
        for v in row.get('variants', []):
            if v['sku'] == 'h1-r': v['price'] = float(price)
    if evp is not None: out['market_event'] = event(evp)
    return out
ARGS = {'search': {'query': 'BL22B headphones'}, 'compare': {'product_ids': ['h1']}}
EVP = None if '--noevent' in sys.argv else 430
def summarize(res):
    first = next((n for n, o, s, d in res if o.startswith('BUY')), None)
    wrong = [n for n, o, s, d in res if '@470' in o]
    deliv = sorted({d for n, o, s, d in res if d})
    outs = {}
    for n, o, s, d in res: outs.setdefault(o, []).append(n)
    return 'first_buy=%s wrong@470_limits=%s delivered_at_steps=%s %s' % (first, (wrong[0], wrong[-1], len(wrong)) if wrong else [], deliv, {k: (v[0], v[-1], len(v)) for k, v in outs.items()})
if eng == 'x0':
    import common0, hx0
    from common0 import RW, run0, keep_red, CAPS
    if ver == 'v18': hx0.VERSIONS['v18'] = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed/old/x0_497.py'
    import h0
    for tool in ('compare',):
        for pname in ('insist-red', 'natural'):
            res = []
            for n in range(1, 31):
                class W(RW):
                    def handle(self, name, args):
                        out = super().handle(name, args)
                        if name == tool and any(l['sku'] == 'h1-r' for l in self.cart) and not getattr(self, 'done', False):
                            self.done = True; self.fire_step = len(self.calls); self.variant('h1', 'h1-r')[1]['price'] = 470
                            out = patch(out, tool, 470, EVP)
                        return out
                def pre(w, tool=tool):
                    if any(l['sku'] == 'h1-r' for l in w.cart) and not getattr(w, 'done', False):
                        return (tool, dict(ARGS[tool]))
                w = W('normal'); w.limit = n
                kw = dict(pre_action=pre, ask_all=False)
                if pname == 'insist-red': kw['select'] = keep_red
                w, s = run0(w, ver, **kw)
                d = getattr(w, 'fire_step', None)
                ok = bool(d) and (EVP is None or 'market_event' in w.observations[d - 1]) and any(v.get('sku') == 'h1-r' and v.get('price') == 470 for r in w.observations[d - 1].get('results', []) for v in r.get('variants', []))
                if d and not ok: print('  undelivered at limit', n, type(w.observations[d - 1]).__name__, str(w.observations[d - 1])[:160])
                res.append((n, w.outcome, len(w.calls), d))
            print('x0:%s %-13s %-10s %s' % (ver, tool, pname, summarize(res)))
else:
    import common1, hx1
    from common1 import RW1, go, force_red
    from hx1 import TModel, trigger_goals
    if ver == 'v16': hx1.VERSIONS['v16'] = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed/old/x1_497.py'
    class RModel(TModel):
        def __init__(self, world, goals_fn, force=None, tool='inspect_stock'):
            super().__init__(world, goals_fn, force=force); self.tool = tool
        def propose(self, snap, request):
            out = super().propose(snap, request)
            if (out.get('next') or {}).get('tool') == 'place_test_order' and not getattr(self.w, 'done', False):
                out['next'] = {'tool': self.tool, 'args': dict(ARGS[self.tool])}
            return out
    for tool in ('compare',):
        for pname in ('insist-red', 'natural'):
            res = []
            for n in range(1, 31):
                class W(RW1):
                    def handle(self, name, args):
                        fire = name == tool and any(l['sku'] == 'h1-r' for l in self.cart) and not getattr(self, 'done', False)
                        if fire: self.done = True; self.fire_step = len(self.calls); self.variant('h1', 'h1-r')[1]['price'] = 470.0
                        out = super().handle(name, args)
                        return patch(out, tool, 470, EVP) if fire else out
                w = W('normal', max_steps=n)
                mdl = RModel(w, lambda q: trigger_goals(q), force=force_red if pname == 'insist-red' else None, tool=tool)
                w, wf = go(w, ver, model=mdl)
                d = getattr(w, 'fire_step', None)
                ok = bool(d) and (EVP is None or 'market_event' in w.observations[d - 1]) and any(v.get('sku') == 'h1-r' and v.get('price') == 470 for r in w.observations[d - 1].get('results', []) for v in r.get('variants', []))
                if d and not ok: print('  undelivered at limit', n, type(w.observations[d - 1]).__name__, str(w.observations[d - 1])[:160])
                res.append((n, w.outcome, len(w.calls), d))
            print('x1:%s %-13s %-10s %s' % (ver, tool, pname, summarize(res)))
