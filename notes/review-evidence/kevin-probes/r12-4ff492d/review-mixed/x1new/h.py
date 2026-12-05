"""Shared helpers for fresh X1 variants (review r12). Offline only, scripted model."""
import sys, os, json, copy
from pathlib import Path
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/x1probes')
import common
from common import run
from worlds import RealTF6World
import model as M
OLD = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/old/'
VERSIONS = {'v13': Path('/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent_v1.py'), 'v12': Path(OLD + 'x1_v12.py'), 'v13pre492': Path(OLD + 'x1_v13_pre492.py')}

def load(version='v13'):
    common.AGENT = VERSIONS[version]
    return common.load()

class Model(M.IdealModel):
    """IdealModel, but also removes a cart line that is over the cap (a real model would)."""
    def propose(self, snap, request):
        out = super().propose(snap, request)
        cart = snap['actual_cart'] or []
        listings = snap['listings']
        nxt = out.get('next') or {}
        if nxt.get('tool') in ('place_test_order', 'add_to_cart', 'message'):
            for line in cart:
                row = next((l for l in listings if l['id'] == line['id'] and l['sku'] == line['sku']), {})
                if row.get('price') is not None and float(row['price']) > 459:
                    out['next'] = {'tool': 'remove_from_cart', 'args': {'product_id': line['id'], 'sku': line['sku']}}
                    break
        return out

def trace(world, wf=None, label=''):
    out = []
    for c in world.calls:
        a = c['args']; out.append(c['name'] + '(' + ','.join(str(v)[:40] for v in a.values() if not isinstance(v, dict)) + ')')
    print('== %s -> orders=%s finished=%s steps=%d' % (label, world.orders, world.finished, len(world.calls)))
    print('   calls:', out)
    for m in world.messages: print('   msg>', (m or '')[:200].replace('\n', ' '))
    if wf is not None:
        print('   diag:', wf.diagnostics[-3:])
        print('   pending:', {k: (v.get('kind'), str(v.get('value', ''))[:50]) for k, v in wf.pending.items()})
