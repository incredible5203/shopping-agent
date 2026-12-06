"""Shared X1 helpers for r13 review probes (offline; scripted model). Imports the r12 x1probes harness read-only."""
import sys, copy, json
from pathlib import Path
sys.dont_write_bytecode = True
X1P = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/x1probes'
sys.path.insert(0, X1P)
import common
from common import run
from worlds import RealTF6World
import model as M
SCR = Path('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-mixed')
VERSIONS = {'new': Path('/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent_v1.py'), 'old': SCR / 'old/x1_v13.py'}
QUOTE = 'If that exact color/model disappears'

def load(v='new'):
    common.AGENT = VERSIONS[v]
    return common.load()

def trigger_goals(query, quote=QUOTE, trigger=True, model_field='model', to_tier=1, tiers=None, extra=None):
    g = {'complete': True, 'items': {'1': {'kind': 'headphones', 'generic': False, 'quantity': 1, 'quote': 'headphones'}},
         'budget': 459, 'currency': 'PHP', 'budget_quote': 'at or below 459 PHP', 'objective': {'kind': 'none'}, 'duties': [], 'requires_cart': True}
    mt = {'item': '1', 'field': 'model', 'op': 'eq', 'value': 'bl22b', 'hard': False, 'quote': 'BL22B'} if model_field == 'model' else \
         {'item': '1', 'field': '@title', 'op': 'contains', 'value': 'BL22B', 'hard': False, 'quote': 'BL22B'}
    g['tests'] = {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'},
                  'model': mt,
                  'red': {'item': '1', 'field': 'options', 'op': 'eq', 'value': 'red', 'hard': False, 'quote': 'red'}}
    fb = {'item': '1', 'quote': query, 'tiers': tiers or [{'conditions': ['model', 'red']}, {'conditions': ['model']}, {'conditions': []}]}
    if trigger:
        fb['trigger'] = {'kind': 'selected_offer_loss', 'source': 'query', 'quote': quote, 'from_tier': 0, 'to_tier': to_tier}
    g['fallbacks'] = [fb]
    if extra: extra(g)
    return g

class TModel(M.IdealModel):
    """IdealModel with a trigger encoding; optional forced target and cap-removal like r12 h.Model."""
    def __init__(self, world, goals_fn, force=None, **kw):
        super().__init__(world, 'fallback', **kw)
        self.goals_fn, self.force = goals_fn, force
    def target(self, listings):
        if self.force:
            t = self.force(listings)
            if t is not False: return t
        return super().target(listings)
    def propose(self, snap, request):
        out = super().propose(snap, request)
        if 'goals' in out and snap.get('goals') is None:
            out['goals'] = self.goals_fn(snap['request'])
        cart = snap['actual_cart'] or []
        nxt = out.get('next') or {}
        if nxt.get('tool') in ('place_test_order', 'add_to_cart', 'message'):
            for line in cart:
                row = next((l for l in snap['listings'] if l['id'] == line['id'] and l['sku'] == line['sku']), {})
                if (row.get('price') is not None and float(row['price']) > 459) or row.get('stock') is False:
                    out['next'] = {'tool': 'remove_from_cart', 'args': {'product_id': line['id'], 'sku': line['sku']}}
                    break
        return out

def summary(w, wf):
    calls = []
    for c in w.calls:
        a = c['args']; calls.append(c['name'] + '(' + ','.join(str(v)[:14] for v in a.values() if not isinstance(v, dict)) + ')')
    return 'orders=%s steps=%d msgs=%d diag=%s\n      calls=%s' % (w.orders, len(w.calls), len(w.messages), [d[:90] for d in wf.diagnostics[-2:]], calls)
