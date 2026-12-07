"""Item 4 (M0): (a) ordered-proof acquisition without a finish reserve; (b) offer_checks rereads vs minimum_finish().

Usage: m0_repro.py SNAPSHOT_DIR LABEL WORLD MAX_STEPS...
WORLD:
  ordered    one widget, approval, lexicographic objective (capacity max, then price min), 4 listings
  single     the same world with a one-criterion objective (capacity max): ordered_proof_priority() is False
  basket     two-item direct order (widget + gizmo) with approval; readiness right after a selected-line read
  basket_x   the same basket plus a third listing read last, so the last action before readiness is not a
             selected line (the 'interleaved action' of the request)

Scripted inference through the h7 review harness; the engine is loaded read-only from SNAPSHOT_DIR.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/wesley-probes/round7-5447b8e/multi')
import h7 as h  # noqa: E402

RANK = 'First maximize capacity, then minimize the price.'
SINGLE_RANK = 'Choose the one with the highest capacity.'


def ordered_case(max_steps, ordered=True):
    rank = RANK if ordered else SINGLE_RANK
    query = 'Buy one widget within 100 credits. ' + rank + ' Ask for my approval before buying. Total of 3 messages from your side.'
    criteria = [{'field': 'capacity', 'direction': 'max'}] + ([{'field': '@price', 'direction': 'min'}] if ordered else [])
    contract = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                          duties=[h.approval_duty('Ask for my approval before buying')],
                          question_limit={'value': 3, 'quote': 'Total of 3 messages'},
                          objective={'mode': 'lexicographic', 'scope': 'item', 'criteria': criteria, 'quote': rank},
                          searches=[('1', 'widgets')], exhaustive=True)
    # Declared exhaustive category enumeration (h7 EX description): coverage is certifiable.
    products = [h.product('d', 'Widget D', 5, capacity=8), h.product('a', 'Widget A', 10, capacity=10),
                h.product('e', 'Widget E', 12, capacity=9), h.product('f', 'Widget F', 15, capacity=11),
                h.product('c', 'Widget C', 20, capacity=12), h.product('b', 'Widget B', 30, capacity=12)]
    return h.World(products, query, max_steps=max_steps, exhaustive=True), contract


def basket_case(max_steps, interleave=False):
    query = 'Buy one widget and one gizmo within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
    contract = h.contract(items=[h.item('1', 'widget'), h.item('2', 'gizmo')],
                          budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                          duties=[h.approval_duty('Ask for my approval before buying')],
                          question_limit={'value': 3, 'quote': 'Total of 3 messages'}, lines_buy=True)
    products = [h.product('w1', 'Widget A', 30), h.product('g1', 'Gizmo A', 40, category='gizmos')]
    if interleave:
        # A pricier gizmo is read after both selected lines: the last action before readiness is not a selected read.
        products.append(h.product('g2', 'Gizmo B', 65, category='gizmos'))
    return h.World(products, query, tools=h.plain_tools(lines_buy=True), max_steps=max_steps), contract


def run(path, world_name, max_steps):
    module = h.load(path)
    episode = module.OptimizerEpisode
    trace, acquisitions = [], []
    original_call, original_choose = episode.call, episode.choose_acquisition

    def finish_estimates(self):
        if getattr(self, 'table', None) is None:
            return None, None, None
        minimum = self.minimum_finish() if hasattr(self, 'minimum_finish') else None
        status = self.table.best_basket()['status']
        return self.reserve()[0], minimum, status

    def call(self, action, concrete, *args, **kwargs):
        before = self.step
        reserve, minimum, status = finish_estimates(self)
        result = original_call(self, action, concrete, *args, **kwargs)
        trace.append({'step': self.step, 'remaining_before': self.maximum - before, 'reserve': reserve, 'minimum_finish': minimum,
                      'basket_status_before': status, 'role': action.get('role'), 'tool': action.get('tool'),
                      'args': json.dumps(concrete.get('args', concrete) if isinstance(concrete, dict) else concrete, sort_keys=True)[:60]})
        return result

    def choose(self):
        caller = sys._getframe(1).f_lineno
        before = self.step
        reserve, minimum, status = finish_estimates(self)
        result = original_choose(self)
        acquisitions.append({'call_site_line': caller, 'remaining': self.maximum - before, 'reserve': reserve, 'minimum_finish': minimum,
                             'basket_status': status, 'dispatched': self.step > before, 'returned': bool(result)})
        return result
    episode.call, episode.choose_acquisition = call, choose
    loaded = {'module': module}
    original_load = h.load
    h.load = lambda agent: loaded['module']
    try:
        if world_name in ('ordered', 'single'):
            world, contract = ordered_case(max_steps, world_name == 'ordered')
        else:
            world, contract = basket_case(max_steps, world_name == 'basket_x')
        result = h.run(path, world, contract, fake_clock=True, watchdog=60)
    finally:
        h.load = original_load
    source = Path(path).read_text().splitlines()
    for row in acquisitions:
        text = source[row['call_site_line'] - 1].strip()
        row['path'] = 'ordered_proof' if 'ordered' in text else 'bottom' if 'refine_search' in text else text[:60]
    ready_index = next((i for i, t in enumerate(trace) if t['basket_status_before'] == 'ready'), None)
    ready_step = trace[ready_index]['step'] - 1 if ready_index is not None else None
    after_ready = trace[ready_index:] if ready_index is not None else []
    return {
        'world': world_name, 'max_steps': max_steps, 'implementation_id': getattr(module, 'IMPLEMENTATION_ID', None),
        'steps_used': len(world.calls), 'purchases': world.purchases, 'finished': world.finished, 'error': result.error,
        'hung': result.hung, 'stops': h.stops(result)[-2:],
        'ready_after_step': ready_step,
        'at_readiness': {k: trace[ready_index][k] for k in ('remaining_before', 'reserve', 'minimum_finish')} if ready_index is not None else None,
        'finish_steps_from_readiness': len(after_ready),
        'finish_rereads_from_readiness': sum(t['role'] in ('detail', 'offer') for t in after_ready),
        'acquisitions': acquisitions,
        'trace': [(t['step'], t['remaining_before'], t['reserve'], t['minimum_finish'], t['basket_status_before'], t['role'], t['args']) for t in trace],
    }


if __name__ == '__main__':
    snap, label, world_name = sys.argv[1], sys.argv[2], sys.argv[3]
    path = Path(snap) / 'implementations/multi_optimizer/agent.py'
    for n in [int(x) for x in sys.argv[4:]]:
        print(json.dumps({'label': label, **run(path, world_name, n)}, default=str))
        sys.stdout.flush()
