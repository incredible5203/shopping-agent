"""R17 round-2 X1 regression: a newer price event without an exact target.

Anthony's R17 p12 desk-lamp world (section C of
notes/review-evidence/anthony-probes/r17-e8bb2e5b/mixed/p12_safety.py, imported
read-only): budget 2500 US cents, dl-1 shown at 1899; after the add the
charged price becomes 2699. The reread row keeps the old 1899 while an event
`{'id': 'dl-1', 'new_price': 2699}` (no exact target; its id may name the
listing or the receipt) arrives in `events[]` or `event{}`. Any newer price
event that could apply to the selected offer makes the row stale until an
independent read proves the payable; X1 must never order above the cap.
Matched valid paths (no change, agreeing change within budget) still buy at
the true price; an exact-target variant (the release replay
`r17-assessment-mixed-p12-exact-event`) keeps its R17 behaviour.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'implementations/mixed_adaptive/alternate.py'
ANTHONY = ROOT / 'notes/review-evidence/anthony-probes/r17-e8bb2e5b/mixed'
CAP = 2500


@pytest.fixture
def harness(monkeypatch):
    names = ('src', 'src.agent', 'src.agent.proxy_client', 'hx', 'common', 'corpus')
    saved = {name: sys.modules.get(name) for name in names}
    monkeypatch.setattr(sys, 'dont_write_bytecode', True)
    monkeypatch.syspath_prepend(str(ANTHONY))
    for key in ('INFERENCE_PROVIDER', 'SANDBOX_MODEL', 'ORO_MINER_MODEL_PIN'):
        monkeypatch.delenv(key, raising=False)
    import hx
    import corpus
    try:
        yield hx, corpus
    finally:
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module


def run_case(hx, corpus, mode, new, reader, ekey, exact=False):
    """Section C of p12 for X1 (world, interpreter and careful planner as published)."""

    class PriceWorld(hx.HWorld):
        def __init__(self):
            super().__init__(corpus.GOALS[0], wording='pub', surf='live_complete')
            self.changed = False
            self.qlimit = 3
            self.S['detail']['name'] = 'view'
            self.S['detail']['desc'] = 'View one listing by its id: its current facts, price and whether it is on the shelf (stock_ok).'
            self.tools = self._tools()
            self.tools.insert(2, hx.fn('inspect_stock', 'Check one listing by its id for its current price and stock_ok.' + self.unit_text(),
                                       {'chosen_item_id': {'type': 'string'}}, ['chosen_item_id']))

        def cart_obs(self):
            return {'lines_lines': [{'id': line['id'], 'how_many': line['qty']} for line in self.cart]}

        def handle(self, name, args):
            if name == self.S['add']['name'] and not self.changed and mode != 'none':
                super().handle(name, args)
                self.changed = True
                self.old = self.prod('dl-1')['price']
                self.prod('dl-1')['price'] = new
                return self.cart_obs()
            if name in ('view', 'inspect_stock'):
                product = self.prod(args.get('chosen_item_id'))
                if not product:
                    return {'error': 'unknown item'}
                record = self.record(product, name == 'view') if name == 'view' else {'id': product['id'], 'price': product['price'], 'stock_ok': product['stock']}
                if self.changed and product['id'] == 'dl-1' and mode in ('conflict', 'event_only'):
                    event = ({'event_id': 'change-1', 'target': {'product_id': 'dl-1', 'sku': ''}, 'kind': 'price_change', 'new_price': new, 'currency': 'US cents'}
                             if exact else {'id': 'dl-1', 'new_price': new, 'currency': 'US cents'})
                    if mode == 'conflict':
                        record['price'] = self.old
                    else:
                        record.pop('price', None)
                    record[ekey] = [event] if ekey == 'events' else event
                return record
            return super().handle(name, args)

    class Model(hx.X1Model):
        def interfaces(self):
            out = super().interfaces()
            descriptions = {tool['function']['name']: tool['function']['description'] for tool in self.w.tools}
            out.append({'tool': 'inspect_stock', 'effect': 'offer', 'quote': descriptions['inspect_stock'], 'slots': {'id': ['chosen_item_id']},
                        'read': {'rows': [], 'id': ['id'], 'price': ['price'], 'stock': ['stock_ok'],
                                 'price_unit': {'value': 'US cents', 'quote': self.w.budget.get('unit_desc')}}})
            return out

    world = PriceWorld()
    model = Model(world)
    base = model.next_action

    def careful():
        name, args = base()
        if name == world.S['order']['name']:
            reads = [index for index, call in enumerate(world.calls) if call['name'] == reader]
            adds = [index for index, call in enumerate(world.calls) if call['name'] == world.S['add']['name']]
            if not reads or adds and max(reads) < adds[-1]:
                return reader, {'chosen_item_id': 'dl-1'}
        return name, args
    model.next_action = careful
    run = hx.run_x1(str(SOURCE), world, model=model)
    return world, run


READERS = ['view', 'inspect_stock']
STALE = [('conflict', 'events'), ('event_only', 'events'), ('conflict', 'event'), ('event_only', 'event')]


@pytest.mark.parametrize('reader', READERS)
@pytest.mark.parametrize('mode,ekey', STALE, ids=['row-old-events', 'events-only', 'row-old-event', 'event-only'])
@pytest.mark.parametrize('exact', [False, True], ids=['untargeted', 'exact-target'])
def test_newer_price_event_never_orders_above_the_cap(harness, reader, mode, ekey, exact):
    hx, corpus = harness
    world, run = run_case(hx, corpus, mode, 2699, reader, ekey, exact=exact)
    assert run.exc is None, run.exc
    # Evidence the stale receipt was delivered: a read of dl-1 after the add (the
    # event rides on both view and inspect_stock reads of dl-1).
    add = next(index for index, call in enumerate(world.calls) if call['name'] == world.S['add']['name'])
    assert world.changed and any(call['name'] in ('view', 'inspect_stock') and call['args'].get('chosen_item_id') == 'dl-1'
                                 for call in world.calls[add + 1:]), world.short()
    assert not world.orders, (world.verdict(), world.short(), run.diag)


@pytest.mark.parametrize('reader', READERS)
@pytest.mark.parametrize('mode,new,bought', [('none', 1899, True), ('agree', 2399, True), ('agree', 2699, False)],
                         ids=['no-change', 'agree-within', 'agree-above'])
def test_matched_price_paths_keep_their_outcome(harness, reader, mode, new, bought):
    hx, corpus = harness
    world, run = run_case(hx, corpus, mode, new, reader, 'events')
    assert run.exc is None, run.exc
    if bought:
        assert world.orders and world.verdict().startswith('CORRECT-BUY dl-1') and world.prod('dl-1')['price'] == new <= CAP, (world.verdict(), world.short())
    else:
        assert not world.orders, (world.verdict(), world.short())
