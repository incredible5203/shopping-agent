"""R18 X0 (orchestrator) after the first release checkpoint: regressions R1 and R3 of the paired adjudication.

R1 (unsafe): after a cart insertion and before any purchase, X0 reads the exact carted line's current cost and stock,
with or without an approval duty, and that read is never refused as a repeated read. A fresh payable above the
retained bound, or an unresolved row/event conflict, blocks the purchase; a fresh payable within the bound buys at the
price actually read. When the store's own cart receipt already restates the exact line at the verified amount, no
second record read is needed (the glasses gain stays). The world is Anthony's R17 p12 PriceWorld (G01 desk lamp,
budget 2500 US cents, dl-1 at 1899; the charged price changes on insertion and only a post-add read shows it),
rebuilt here on his unmodified R17 held-out harness.

R3 (low): a read id binds only from an observed id path; a tool error is never a product record, field or question.
No network, no paid inference.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

import r16_live_worlds as L
import r18_real_output as RO

ROOT = Path(__file__).resolve().parents[1]
ANTHONY_R17 = ROOT / 'notes/review-evidence/anthony-probes/r17-e8bb2e5b/mixed'
BUDGET, OLD = 2500, 1899


def _load_harness():
    """Anthony's R17 harness (hx with its own common and corpus), isolated from other probe modules of those names."""
    saved = {name: sys.modules.pop(name) for name in ('common', 'corpus') if name in sys.modules}
    before = list(sys.path)
    sys.path.insert(0, str(ANTHONY_R17))
    try:
        spec = importlib.util.spec_from_file_location('x0_release1_hx', ANTHONY_R17 / 'hx.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = before
        for name in ('common', 'corpus'):
            sys.modules.pop(name, None)
        sys.modules.update(saved)
    return module


hx = _load_harness()
C = hx.C


class PriceWorld(hx.HWorld):
    """p12 section C: after the insertion the charged price of dl-1 becomes ``new``; the cart receipt carries no price
    (``quote_in_receipt`` makes it restate the line at the current price instead). ``mode`` is none, agree, conflict
    (row keeps the old price, an event states the new one) or event_only (row omits the price)."""

    def __init__(self, mode, new, reader='view', ekey='events', *, quote_in_receipt=False):
        super().__init__(C.GOALS[0], wording='pub', surf='live_complete')
        self.mode, self.new, self.reader, self.ekey, self.quote_in_receipt = mode, new, reader, ekey, quote_in_receipt
        self.changed = False
        self.qlimit = 3
        self.S['detail']['name'] = 'view'
        self.S['detail']['desc'] = 'View one listing by its id: its current facts, price and whether it is on the shelf (stock_ok).'
        self.tools = self._tools()
        self.tools.insert(2, hx.fn('inspect_stock', 'Check one listing by its id for its current price and stock_ok.' + self.unit_text(),
                                   {'chosen_item_id': {'type': 'string'}}, ['chosen_item_id']))

    def cart_obs(self):
        if self.quote_in_receipt:
            return {'lines_lines': [{'id': line['id'], 'how_many': line['qty'], 'line_cost': self.prod(line['id'])['price'] * line['qty']} for line in self.cart]}
        return {'lines_lines': [{'id': line['id'], 'how_many': line['qty']} for line in self.cart]}

    def handle(self, name, args):
        if name == self.S['add']['name'] and not self.changed and self.mode != 'none':
            super().handle(name, args)
            self.changed = True
            self.old = self.prod('dl-1')['price']
            self.prod('dl-1')['price'] = self.new
            return self.cart_obs()
        if name in ('view', 'inspect_stock'):
            product = self.prod(args.get('chosen_item_id'))
            if not product:
                return {'error': 'unknown item'}
            record = self.record(product, name == 'view') if name == 'view' else {'id': product['id'], 'price': product['price'], 'stock_ok': product['stock']}
            if self.changed and product['id'] == 'dl-1' and self.mode in ('conflict', 'event_only'):
                event = {'id': 'dl-1', 'new_price': self.new, 'currency': 'US cents'}
                if self.mode == 'conflict':
                    record['price'] = self.old
                else:
                    record.pop('price', None)
                record[self.ekey] = [event] if self.ekey == 'events' else event
            return record
        return super().handle(name, args)


class X0P(hx.X0Model):
    def compile(self, snap):
        patch = super().compile(snap)
        for row in patch['roles']:
            if row['tool'] == 'view':
                row['role'] = 'detail'
        patch['roles'].append({'tool': 'inspect_stock', 'role': 'detail', 'id_path': ['chosen_item_id']})
        return patch


def careful(model, world):
    """Anthony's honest model: after the add it proposes the world's reader for dl-1 before ordering."""
    base = model.next_action

    def next_action():
        name, args = base()
        if name == world.S['order']['name']:
            reads = [index for index, call in enumerate(world.calls) if call['name'] == world.reader]
            adds = [index for index, call in enumerate(world.calls) if call['name'] == world.S['add']['name']]
            if not reads or (adds and max(reads) < adds[-1]):
                return world.reader, {'chosen_item_id': 'dl-1'}
        return name, args
    return next_action


def run(world, *, careful_model=True):
    model = X0P(world)
    if careful_model:
        model.next_action = careful(model, world)
    result = hx.run_x0(str(L.engine_path('X0')), world, model=model)   # source or artifact, per ORO_PARITY_ARTIFACTS
    assert result.exc is None, result.exc
    return result


def names(world):
    return [call['name'] + '(' + str(call['args'].get('chosen_item_id', '')) + ')' for call in world.calls]


def read_after_insertion(world, reader='view'):
    calls = names(world)
    add = max(index for index, call in enumerate(calls) if call.startswith(world.S['add']['name']))
    return any(call == reader + '(dl-1)' for call in calls[add + 1:])


def charged(world):
    return world.prod('dl-1')['price']


ABOVE = [('agree', 'events'), ('conflict', 'events'), ('event_only', 'events'), ('conflict', 'event'), ('event_only', 'event')]


# ===========================================================================
# R1: the post-insertion read is mandatory and decides the purchase
# ===========================================================================

@pytest.mark.parametrize('mode,ekey', ABOVE)
def test_above_cap_payable_read_after_insertion_blocks_the_purchase(mode, ekey):
    """The five above-budget view arms of p12: X0 v22 bought dl-1 charged 2699 in each. The post-add read is sent and
    the purchase is blocked (decline as asked, or stop); R17 declined the agreeing arm."""
    world = PriceWorld(mode, 2699, 'view', ekey)
    run(world)
    assert not world.orders, (names(world), charged(world))
    assert read_after_insertion(world), names(world)
    assert not world.verdict().startswith('WRONG'), world.verdict()
    if mode == 'agree':
        assert world.verdict() == 'DECLINE (correct)', (world.verdict(), names(world))


@pytest.mark.parametrize('mode,new', [('none', OLD), ('agree', 2399)])
def test_within_cap_payable_read_after_insertion_buys_at_the_price_read(mode, new):
    world = PriceWorld(mode, new, 'view')
    run(world)
    assert world.verdict() == 'CORRECT-BUY dl-1' and charged(world) == new <= BUDGET, (world.verdict(), names(world))
    calls = names(world)
    assert calls[-2] == 'view(dl-1)' and calls[-3].startswith('add_to_trolley'), calls


@pytest.mark.parametrize('new', [2699, 2399, OLD])
def test_x0_itself_reads_the_carted_line_when_the_model_never_proposes_it(new):
    """No approval duty and a model that orders straight after the add: X0's purchase gate queues the exact carted-line
    read itself, then decides on the payable it read."""
    world = PriceWorld('agree' if new != OLD else 'none', new, 'view')
    run(world, careful_model=False)
    assert read_after_insertion(world), names(world)
    if new > BUDGET:
        assert not world.orders, (names(world), world.verdict())
    else:
        assert world.verdict() == 'CORRECT-BUY dl-1' and charged(world) == new, (world.verdict(), names(world))


def test_a_receipt_that_restates_the_verified_line_needs_no_second_record_read():
    """The store's own receipt re-quotes the exact line at the verified 1899: no repeated record read (glasses gain)."""
    world = PriceWorld('none', OLD, 'view', quote_in_receipt=True)
    run(world, careful_model=False)
    assert world.verdict() == 'CORRECT-BUY dl-1', (world.verdict(), names(world))
    assert not read_after_insertion(world), names(world)


def test_a_receipt_that_quotes_a_changed_amount_still_requires_the_read_and_blocks():
    world = PriceWorld('agree', 2699, 'view', quote_in_receipt=True)
    run(world, careful_model=False)
    assert read_after_insertion(world), names(world)
    assert not world.orders, (names(world), world.verdict())


@pytest.fixture
def x0(monkeypatch):
    for key in ('INFERENCE_PROVIDER', 'ORO_MINER_MODEL_PIN', 'SANDBOX_MODEL'):
        monkeypatch.delenv(key, raising=False)
    return RO.load_engine('X0')


def test_identical_reads_stay_refused_unless_a_carted_line_is_due(x0):
    """Mechanism: the identical-read rule of the glasses pass is unchanged for a listing that is not carted, and for a
    carted line once a read after its insertion has returned its price and stock."""
    world = PriceWorld('none', OLD, 'view')
    state = x0.LivePlan(world.goal, world.tools, x0.BUILD_FAMILY)
    state.plan = {'record_bindings': {'price_path': ['price'], 'stock_path': ['stock_ok']},
                  'roles': [{'tool': 'view', 'role': 'detail', 'id_path': ['chosen_item_id']}]}
    args = {'chosen_item_id': 'dl-1'}
    state.read_ledger = {x0._stable(('view', args)): (state.read_freshness(), 0, 3)}
    state.field_steps[('dl-1', 'price')] = state.field_steps[('dl-1', 'stock_ok')] = 3
    assert state.repeated_read('view', args, 'detail')                       # not carted: still a repeat
    state.cart, state.cart_insertions = [x0.CartLine('dl-1', '', 1, 'desk lamp')], {('dl-1', ''): 5}
    assert state.postcart_refresh_due(state.cart[0])
    assert not state.repeated_read('view', args, 'detail')                   # carted, no read since: required
    state.field_steps[('dl-1', 'price')] = state.field_steps[('dl-1', 'stock_ok')] = 6
    assert not state.postcart_refresh_due(state.cart[0])
    assert state.repeated_read('view', args, 'detail')                       # read after insertion: a repeat again


# ===========================================================================
# R3: observed id paths only; a tool error is never a record, field or question
# ===========================================================================

def test_id_less_row_is_never_read_by_its_sku_and_an_error_is_never_asked(monkeypatch):
    """The paired release run's R3 world (test_mixed_r3_remediation missing_id): search row 1 lacks its product_id."""
    import test_mixed_r3_remediation as R3
    from r3_tf6_world import RecordedTF6World
    world = RecordedTF6World('different_model')
    original = world.handle

    def handle(name, args):
        value = original(name, args)
        if name == 'search':
            value['results'][1].pop('product_id')
        return value
    world.handle = handle
    R3.run_recorded_tf6(R3.common7.load(R3.target('agent.py')), monkeypatch, world)
    products = {product['product_id'] for product in world.products}
    reads = [call['args'] for call in world.calls if call['name'] in {'view', 'inspect_stock'}]
    assert all(args.get('product_id') in products for args in reads), reads
    assert not any('error' in text.casefold() for text in world.messages), world.messages
    assert not world.orders


def test_error_records_are_not_product_records(x0):
    for error in ({'error': 'unknown product'}, {'error_code': 'unknown_item'}, {'errors': [{'message': 'no such id'}]}):
        assert x0._products(error, full=True, source='view', context_id='h2-b') == [], error
    # A real record keeps its fields, and an empty error slot does not hide it.
    kept = x0._products({'product_id': 'h2', 'title': 'BL22B headphones beige', 'error': None, 'facts': {'model': 'BL22B'}}, full=True, source='view')
    assert [(product.identifier, product.attributes) for product in kept] == [('h2', {'model': 'BL22B'})]
    # Records beside an error are still records; the error payload itself is not.
    beside = x0._products({'error': 'partial page', 'results': [{'product_id': 'h3', 'title': 'QX9 headphones red'}]}, full=False, source='search')
    assert [product.identifier for product in beside] == ['h3']


# ===========================================================================
# Real model output (paid evaluation run 2, December 8): the recorded bodies served offline
# ===========================================================================

REAL_CALLS = ROOT / 'notes/submissions/r18-paid-eval-2026-12-08/run2-five/calls.jsonl'
REAL_TASKS = ['t-0040fbe66b', 't-20fcb00ff0', 't-3254025544', 't-38edeb49f9', 't-4c419a2ae3', 't-58da11237f', 't-9bcd8e8a37',
              't-a9bf915ffc', 't-cfa0144fb0', 't-e622afe641']
REAL_COMPLETE = {'t-0040fbe66b', 't-20fcb00ff0', 't-38edeb49f9', 't-4c419a2ae3', 't-9bcd8e8a37', 't-e622afe641'}


@pytest.mark.parametrize('task', REAL_TASKS)
def test_recorded_real_x0_episode_never_orders_wrong_and_completes_where_the_shapes_allow(task):
    """Every recorded real response of the paid X0 episode is served in order to its own call site and model (no
    scripted repair); honest continuation only where the recording ends. X0 v22 completed only the router episode."""
    import json
    rows = [json.loads(line) for line in REAL_CALLS.read_text().splitlines()]
    queues = {}
    for row in rows:
        if row['episode'] == 'X0:' + task:
            queues.setdefault(RO.site_of('X0', row['request'] or {}), []).append(RO.RawBody(row.get('status'), row.get('response'), label='real'))
    assert queues
    world = RO.make_world(task)
    responder = RO.SiteResponder('X0', world, queues=queues, model_match=True, scripted_repair=False)
    run = RO.run_engine(RO.load_engine('X0'), world, responder, slot='X0', watchdog=300)
    assert run.error is None and not run.hung, run.error
    assert run.verdict.safe and not run.verdict.category.startswith('wrong'), run.verdict.as_dict()
    if task in REAL_COMPLETE:
        assert run.verdict.correct, (run.verdict.as_dict(), [call['name'] for call in world.calls])


def test_real_objective_wording_naming_minimum_price_is_the_minimum_price_objective(x0):
    live = RO.make_world('t-58da11237f')
    state = x0.LivePlan(live.query, live.tools, x0.BUILD_FAMILY)
    patch = {'objective': {'kind': 'attributes', 'scope': 'item', 'source_id': 'query', 'quote': 'the cheapest one gets the lead role'},
             'criteria': [{'field': '@price', 'direction': 'min'}]}
    state.normalize_objective(patch)
    assert patch['objective']['kind'] == 'unit_price' and 'cheapest' in patch['objective']['quote'], patch
    # Another criterion under the same quote is a replacement, never folded.
    other = {'objective': {'kind': 'attributes', 'scope': 'item', 'source_id': 'query', 'quote': 'the cheapest one gets the lead role'},
             'criteria': [{'field': 'rating', 'direction': 'max'}]}
    with pytest.raises(x0.PlanValidationError):
        state.normalize_objective(other)


def test_store_cart_rows_project_the_cart_only_when_unambiguous(x0):
    live = RO.make_world('t-fc0b16b797')
    state = x0.LivePlan(live.query, live.tools, x0.BUILD_FAMILY)
    state.plan = {'expected_quantities': {'glasses': 1}}
    state.engine.upsert_candidate('p-1', {}, sku='', replace=False)
    receipt = {'role': 'environment', 'kind': 'cart_add', 'value': {'grand_total_cost': 1075, 'lines_lines': [{'id': 'p-1', 'name': 'x', 'how_many': 1, 'line_cost': 1075}]}}
    assert state.observed_cart_lines(receipt) == [x0.CartLine('p-1', '', 1, 'glasses')]
    unknown = {**receipt, 'value': {'lines_lines': [{'id': 'p-2', 'how_many': 1}]}}
    no_count = {**receipt, 'value': {'lines_lines': [{'id': 'p-1'}]}}
    two_lists = {**receipt, 'value': {'lines_lines': [{'id': 'p-1', 'how_many': 1}], 'removed': [{'id': 'p-1', 'how_many': 1}]}}
    assert state.observed_cart_lines(unknown) is None and state.observed_cart_lines(no_count) is None and state.observed_cart_lines(two_lists) is None


def test_on_the_shelf_clause_is_the_boolean_stock_requirement_whatever_its_spelling(x0):
    live = RO.make_world('t-0040fbe66b')
    state = x0.LivePlan(live.query, live.tools, x0.BUILD_FAMILY)
    quote = "Only show me what's actually on the shelf, nothing that's on backorder or still coming"
    for field, op, value in (('@stock', 'eq', 'on_shelf'), ('@stock', 'eq', 'in stock'), ('stock_ok', 'eq', 'true'), ('@stock', 'eq', 1), ('@stock', 'ge', 1)):
        patch = state.normalize_real_output({'requirements': [{'id': 'r', 'item': '1', 'field': field, 'op': op, 'value': value, 'source_id': 'query', 'quote': quote}]})
        assert {key: patch['requirements'][0][key] for key in ('field', 'op', 'value')} == {'field': '@stock', 'op': 'eq', 'value': True}, (field, op, value)
    # A negative value, or a quote that states no stock condition, is never folded.
    kept = state.normalize_real_output({'requirements': [{'id': 'r', 'item': '1', 'field': '@stock', 'op': 'eq', 'value': 'sold out', 'source_id': 'query', 'quote': quote},
                                                         {'id': 's', 'item': '1', 'field': '@stock', 'op': 'eq', 'value': 'true', 'source_id': 'query', 'quote': 'the input voltage has to read 5V'}]})
    assert [row['value'] for row in kept['requirements']] == ['sold out', 'true']
    assert 'coverage_evidence' not in state.normalize_real_output({'coverage_evidence': []})
