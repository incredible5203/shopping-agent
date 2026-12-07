"""Item 4(b) consequence (M0): an optional continuation page sent before the decision on a ready basket.

Usage: m0_page_repro.py SNAPSHOT_DIR LABEL ITEMS PAGED MAX_STEPS...
ITEMS: 1 (widget) or 2 (widget + gizmo); PAGED: paged | single_page.
Objective none, shopper approval duty, direct buy. The widget search's page 1 holds the fit and
declares has_more/next; page 2 holds only an over-budget widget. 'single_page' is the matched twin
whose widget search declares no further page. Scripted inference through the h7 review harness;
the engine is loaded read-only from SNAPSHOT_DIR.
"""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/wesley-probes/round7-5447b8e/multi')
import h7 as h  # noqa: E402

SEARCH_DESC = 'Search the catalog by keyword. Returns results, has_more and next; pass next as cursor to read the following page.'
SCOPE = {'has_more': ['has_more'], 'next': ['next'], 'cursor_arg': ['cursor']}


def tools():
    out = h.plain_tools(lines_buy=True)
    out[0] = h.tool('search', SEARCH_DESC, {'query': {'type': 'string'}, 'cursor': {'type': 'string'}}, ['query'])
    return out


def case(items, paged, max_steps):
    if items == 2:
        query = 'Buy one widget and one gizmo within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
        wanted = [h.item('1', 'widget'), h.item('2', 'gizmo')]
    else:
        query = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
        wanted = [h.item('1', 'widget')]
    contract = h.contract(items=wanted, budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                          duties=[h.approval_duty('Ask for my approval before buying')],
                          question_limit={'value': 3, 'quote': 'Total of 3 messages'}, lines_buy=True)
    for action in contract['actions']:
        if action['role'] == 'search':
            action['scope'] = copy.deepcopy(SCOPE)
    products = [h.product('w1', 'Widget A', 30), h.product('wz', 'Widget Z', 500), h.product('g1', 'Gizmo A', 40, category='gizmos')]
    world = h.World(products, query, tools=tools(), max_steps=max_steps)

    def row(pid):
        p = next(p for p in world.products if p['product_id'] == pid)
        return {k: p[k] for k in ('product_id', 'title', 'price', 'currency', 'in_stock')}

    def on_call(w, name, args):
        if name != 'search' or len(w.calls) > w.max_steps:
            return None
        q = args.get('query', '')
        if 'widget' in q:
            if args.get('cursor') == 'p2':
                return {'results': [row('wz')], 'has_more': False, 'next': None}
            return {'results': [row('w1')], 'has_more': paged == 'paged', 'next': 'p2' if paged == 'paged' else None}
        if 'gizmo' in q:
            return {'results': [row('g1')], 'has_more': False, 'next': None}
        return {'results': [], 'has_more': False, 'next': None}
    world.on_call = on_call
    return world, contract


def run(path, items, paged, max_steps):
    module = h.load(path)
    episode = getattr(module, 'OptimizerEpisode', None) or module.BasketFrontierAgent
    trace = []
    original_call = episode.call

    def call(self, action, concrete, *args, **kwargs):
        before = self.step
        info = (None, None, None)
        if getattr(self, 'table', None) is not None:
            info = (self.reserve()[0], self.minimum_finish() if hasattr(self, 'minimum_finish') else None, self.table.best_basket()['status'])
        elif getattr(self, 'state', None) is not None:   # M1: finishing_steps() is its only finish estimate
            info = (self.finishing_steps(), None, self.state.frontier(self.step)['state'])
        result = original_call(self, action, concrete, *args, **kwargs)
        trace.append({'step': self.step, 'remaining_before': self.maximum - before, 'reserve': info[0], 'minimum_finish': info[1],
                      'basket_status_before': info[2], 'role': action.get('role'), 'continuation': bool(action.get('continuation')),
                      'args': json.dumps(concrete.get('args', concrete) if isinstance(concrete, dict) else concrete, sort_keys=True)[:60]})
        return result
    episode.call = call
    loaded = {'module': module}
    original_load = h.load
    h.load = lambda agent: loaded['module']
    try:
        world, contract = case(items, paged, max_steps)
        result = h.run(path, world, contract, fake_clock=True, watchdog=60)
    finally:
        h.load = original_load
    page_reads = [t for t in trace if t['role'] == 'search' and 'p2' in t['args']]
    return {
        'items': items, 'paged': paged, 'max_steps': max_steps, 'implementation_id': getattr(module, 'IMPLEMENTATION_ID', None),
        'steps_used': len(world.calls), 'purchases': world.purchases, 'finished': world.finished, 'error': result.error,
        'stops': h.stops(result)[-2:],
        'page2_dispatch': [{k: t[k] for k in ('step', 'remaining_before', 'reserve', 'minimum_finish', 'basket_status_before')} for t in page_reads],
        'trace': [(t['step'], t['remaining_before'], t['reserve'], t['minimum_finish'], t['basket_status_before'], t['role'], t['args']) for t in trace],
    }


if __name__ == '__main__':
    snap, label, items, paged = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    rest = sys.argv[5:]
    engine = 'agent.py'
    if rest and rest[0].startswith('engine='):
        engine = rest.pop(0).split('=', 1)[1]
    path = Path(snap) / 'implementations/multi_optimizer' / engine
    for n in [int(x) for x in rest]:
        print(json.dumps({'label': label, **run(path, items, paged, n)}, default=str))
        sys.stdout.flush()
