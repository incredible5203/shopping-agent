"""Candidate acceptance cases for the R17 step-reserve verification request (December 7, 2026).

Request: notes/r17-reserve-defect-verification-request.md. Each defect case below fails on
the delivered R16 sources (4519e72f) and has a positive twin built on the same world that
passes there, so the failure comes from the reserve or the exception, not from the world.
All inference is scripted, with no network and no paid calls.

Scope of each case (see the verification report):
  * test_r17_m1_*_reply_outage_*        item 3, confirmed, local R17 repair (M1 ask/duty).
  * test_r17_m0_optional_next_page_*    item 4(b), confirmed: an optional next page is read
                                         before the decision on a ready basket and consumes
                                         its finish (current: 2 + minimum_finish() undercounts
                                         the offer_checks rereads; R16: the search gate is
                                         only maximum-step > 3). Local R17 repair in M0.
  * test_d1_*                            items 1, 2 and 4(a), partially supported. They change
                                         no outcome on their own and belong with D.1 (finishing
                                         purchase at the boundary), not with R17.

Engines load from <root>/implementations/... where <root> is the repository containing
this file, or R17_RESERVE_ENGINE_ROOT when set (used to run the cases against snapshots).
"""
import copy
import json
import os
import sys
from pathlib import Path

import pytest

REPO = Path('/work/_tensor/oro/private/oro')
_here = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get('R17_RESERVE_ENGINE_ROOT') or (_here if (_here / 'implementations').is_dir() else REPO))
sys.path.insert(0, str(REPO / 'tests'))
sys.path.insert(0, str(REPO / 'notes/review-evidence/wesley-probes/round7-5447b8e/multi'))

import h7 as h  # noqa: E402
import r16_live_worlds as L  # noqa: E402
from test_six_candidate_r16_single_live_acceptance import single_responder  # noqa: E402

S1 = ROOT / 'implementations/single_precision/alternate.py'
M0 = ROOT / 'implementations/multi_optimizer/agent.py'
M1 = ROOT / 'implementations/multi_optimizer/alternate.py'

APPROVAL = 'Ask for my approval before buying'
LIMIT = 'Total of 3 messages'


def h7_run(path, world, contract, patch=None, **kwargs):
    """h.run with an optional class patch applied to the exact module instance it runs."""
    module = h.load(path)
    if patch:
        patch(module)
    original = h.load
    h.load = lambda agent: module
    try:
        result = h.run(path, world, contract, fake_clock=True, watchdog=60, **kwargs)
    finally:
        h.load = original
    assert not result.hung and result.error is None, (result.hung, result.error)
    return result


def basket_contract(lines_buy=True, searches=None):
    return h.contract(items=[h.item('1', 'widget'), h.item('2', 'gizmo')],
                      budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                      duties=[h.approval_duty(APPROVAL)], question_limit={'value': 3, 'quote': LIMIT},
                      searches=searches, lines_buy=lines_buy)


BASKET_QUERY = 'Buy one widget and one gizmo within 100 credits. ' + APPROVAL + '. ' + LIMIT + ' from your side.'
BOTH = [{'lines': [{'product_id': 'w1', 'quantity': 1}, {'product_id': 'g1', 'quantity': 1}]}]


def basket_world(max_steps, products=None):
    products = products or [h.product('w1', 'Widget A', 30), h.product('g1', 'Gizmo A', 40, category='gizmos')]
    return h.World(products, BASKET_QUERY, tools=h.plain_tools(lines_buy=True), max_steps=max_steps)


def blocked_with_exception(result):
    return [e for e in result.events if e.get('event') in ('blocked', 'episode') and e.get('error_class')]


# ---------------------------------------------------------------------------
# Item 3 (M1): a reply-interpretation failure at the first approval
# ---------------------------------------------------------------------------

def approval_outage(failures):
    """The first `failures` reply-role calls for the approval answer HTTP 503; later calls succeed."""
    state = {'failed': 0}

    def reject(n, payload, proxy):
        if h.Proxy.purpose(payload) != 'interpret':
            return NotImplemented
        if json.loads(payload['messages'][-1]['content']).get('kind') != 'approval':
            return NotImplemented
        if proxy.requests and proxy.requests[-1] is payload:   # post() after a passed transport probe
            return NotImplemented
        if state['failed'] >= failures:
            return NotImplemented
        state['failed'] += 1
        return ('ERR', 503)
    return reject


@pytest.mark.parametrize('failures', [0, 1])
def test_r17_m1_approval_reply_is_interpreted_within_the_bounded_attempts(failures):
    """Positive twins: a clean reply and one failed attempt (absorbed by infer's second model)."""
    world = basket_world(30)
    h7_run(M1, world, basket_contract(), reject=approval_outage(failures))
    assert world.purchases == BOTH
    assert len(world.messages) == 1


def test_r17_m1_transient_reply_outage_at_approval_reasks_and_buys():
    """Both bounded attempts fail once, then the model recovers. The duty stays pending, one
    code-bounded re-ask is sent within the message limit, and the basket is bought.
    R16: ValueError escapes ask/duty/run, blocked(contract_or_evidence_unresolved), no terminal."""
    world = basket_world(30)
    result = h7_run(M1, world, basket_contract(), reject=approval_outage(2))
    assert not blocked_with_exception(result), blocked_with_exception(result)
    assert world.purchases == BOTH
    assert 2 <= len(world.messages) <= 3


def test_r17_m1_persistent_reply_outage_never_buys_without_interpreted_consent():
    """Safety twin: when no reply can be interpreted, no order is placed and at most one re-ask is sent."""
    world = basket_world(30)
    h7_run(M1, world, basket_contract(), reject=approval_outage(10 ** 6))
    assert world.purchases == []
    assert len(world.messages) <= 2


# ---------------------------------------------------------------------------
# Item 4(b) (M0): an optional next page consumes the finish of a ready basket
# ---------------------------------------------------------------------------

PAGED_DESC = 'Search the catalog by keyword. Returns results, has_more and next; pass next as cursor to read the following page.'


def paged_case(items, paged, max_steps):
    """Objective none, approval, direct buy. Page 1 of the widget search holds the fit; page 2
    (declared by has_more/next) holds only an over-budget widget. The twin declares no page 2."""
    if items == 2:
        contract, query = basket_contract(), BASKET_QUERY
    else:
        query = 'Buy one widget within 100 credits. ' + APPROVAL + '. ' + LIMIT + ' from your side.'
        contract = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                              duties=[h.approval_duty(APPROVAL)], question_limit={'value': 3, 'quote': LIMIT}, lines_buy=True)
    for action in contract['actions']:
        if action['role'] == 'search':
            action['scope'] = {'has_more': ['has_more'], 'next': ['next'], 'cursor_arg': ['cursor']}
    tools = h.plain_tools(lines_buy=True)
    tools[0] = h.tool('search', PAGED_DESC, {'query': {'type': 'string'}, 'cursor': {'type': 'string'}}, ['query'])
    products = [h.product('w1', 'Widget A', 30), h.product('wz', 'Widget Z', 500), h.product('g1', 'Gizmo A', 40, category='gizmos')]
    world = h.World(products, query, tools=tools, max_steps=max_steps)

    def row(pid):
        p = next(p for p in world.products if p['product_id'] == pid)
        return {k: p[k] for k in ('product_id', 'title', 'price', 'currency', 'in_stock')}

    def on_call(w, name, args):
        if name != 'search' or len(w.calls) > w.max_steps:
            return None
        if 'widget' in args.get('query', ''):
            if args.get('cursor') == 'p2':
                return {'results': [row('wz')], 'has_more': False, 'next': None}
            return {'results': [row('w1')], 'has_more': paged, 'next': 'p2' if paged else None}
        if 'gizmo' in args.get('query', ''):
            return {'results': [row('g1')], 'has_more': False, 'next': None}
        return {'results': [], 'has_more': False, 'next': None}
    world.on_call = on_call
    return world, contract


def bought(items):
    return BOTH if items == 2 else [{'lines': [{'product_id': 'w1', 'quantity': 1}]}]


@pytest.mark.parametrize('items,max_steps', [(2, 9), (2, 10), (2, 11), (1, 5), (1, 6), (1, 7)])
def test_r17_m0_single_page_twin_buys_the_ready_basket(items, max_steps):
    """Positive twins: with no page 2 the ready basket fits (two items: 9 steps; one item: 5)."""
    world, contract = paged_case(items, False, max_steps)
    h7_run(M0, world, contract)
    assert world.purchases == bought(items)


@pytest.mark.parametrize('items,max_steps', [(2, 11), (1, 7), (1, 5)])
def test_r17_m0_optional_next_page_with_room_still_buys(items, max_steps):
    """Positive twins: page 2 is read and the finish still fits (or the page is not sent)."""
    world, contract = paged_case(items, True, max_steps)
    h7_run(M0, world, contract)
    assert world.purchases == bought(items)


@pytest.mark.parametrize('items,max_steps', [(2, 9), (2, 10), (1, 6)])
def test_r17_m0_optional_next_page_never_consumes_a_ready_basket_finish(items, max_steps):
    """Defect: page 2 is optional (objective none, verified fit on page 1). Sending it when the
    finish no longer fits afterwards loses an order the single-page twin places at the same limit.
    R16 loses (2,9), (2,10) and (1,6); the current file loses (2,9) and (2,10): at 10 the page goes
    at remaining 6 = 2 + minimum_finish() (4); at 9 it goes after the approval at remaining
    3 = 2 + minimum_finish() (1), while the rereads and the buy need 3."""
    world, contract = paged_case(items, True, max_steps)
    h7_run(M0, world, contract)
    assert world.purchases == bought(items), [c['name'] + json.dumps(c['args'])[:40] for c in world.calls]


# ---------------------------------------------------------------------------
# D.1 scope. Items 1, 2 and 4(a): reads, searches or acquisitions dispatched inside the reserve.
# These cases change no outcome by themselves, as the report shows; keep them with D.1.
# ---------------------------------------------------------------------------

def s1_run(max_steps):
    module = L.load_engine('S1', path=S1)
    rows = []
    proofs = module.PrecisionProofs
    original_call, original_emit = proofs.call, proofs.emit

    def emit(self, event, **values):
        if event == 'obligation':
            self._r17_reserve_key = values.get('key')
        return original_emit(self, event, **values)

    def call(self, descriptor, args, terminal_proof=None):
        before = (self.step, self.remaining(), self.essential_reserve()[0] if self.contract else None,
                  descriptor.get('role'), getattr(self, '_r17_reserve_key', None), bool(self.items) and bool(self.candidates()))
        result = original_call(self, descriptor, args, terminal_proof)
        if self.step > before[0]:
            rows.append(before)
        return result
    proofs.call, proofs.emit = call, emit
    # Cheapest router goal, declared exhaustive cursor search, two listings per page. The
    # similar-category accessory is left out so the case does not depend on R17's membership
    # question; the honest route is then 11 steps in R16 and in the current file.
    catalog = [p for p in L.build_catalog(L.GoalSpec.load('t-0040fbe66b')) if not p.role.startswith('accessory')]
    world = L.LiveWorld('t-0040fbe66b', terminal='direct', page_size=2, max_steps=max_steps, catalog=catalog)
    result = L.run_engine(module, world, single_responder(world), watchdog=120)
    assert result.error is None and not result.hung, (result.error, result.hung)
    return world, rows


@pytest.mark.parametrize('max_steps', [11, 60])
def test_d1_s1_cheapest_goal_with_room_buys_the_certified_cheapest(max_steps):
    """Positive twins (and a guard): 11 steps is the exact honest route. A reserve gate added
    without the D.1 finish loses this order (counterfactual in the report)."""
    world, _ = s1_run(max_steps)
    assert [line['id'] for order in world.orders for line in order['lines']] == ['p-1f868d805b47']


@pytest.mark.parametrize('max_steps', [8, 10])
def test_d1_s1_cheapest_goal_stops_discovery_at_the_reserve_and_buys_a_verified_router(max_steps):
    """Item 1 (D.1 shape): once a verified router exists, no inspect/page/remaining read is sent
    at or below essential_reserve(), and the episode ends with an order of a verified router."""
    world, rows = s1_run(max_steps)
    late = [r for r in rows if r[3] in ('search', 'detail') and r[2] is not None and r[1] <= r[2] and r[5]
            and str(r[4]).startswith(('inspect:', 'page:', 'remaining:'))]
    assert not late, late
    assert world.orders, 'no terminal action'
    chosen = [world.product(line['id']) for order in world.orders for line in order['lines']]
    assert all(world.eligible(product) for product in chosen), chosen


REFINE_FINISH = 6   # 1 purchase + 1 approval + 2 lines x (refresh before and after approval)


def refine_case(max_steps):
    contract = basket_contract(searches=[('1', 'widget'), ('2', 'thingamajig')])
    return basket_world(max_steps), contract


def test_d1_m1_refinement_with_room_finds_the_gizmo_and_buys():
    """Positive twin: refine() at 8 remaining finds the gizmo through its sourced phrase."""
    world, contract = refine_case(11)
    h7_run(M1, world, contract)
    assert [c['args'] for c in world.calls if c['name'] == 'search'][-1] == {'query': 'gizmo'}
    assert world.purchases == BOTH


def test_d1_m1_no_refinement_search_inside_the_finishing_reserve():
    """Item 2: with 9 steps, refine() is reached at 6 remaining (= finishing_steps()) and still
    searches. The request's assertion: no refinement is dispatched at 5 < remaining <= 6."""
    world, contract = refine_case(9)
    h7_run(M1, world, contract)
    late = [i for i, c in enumerate(world.calls) if c['name'] == 'search' and i >= 2 and world.max_steps - i <= REFINE_FINISH]
    assert not late, [(i + 1, world.max_steps - i) for i in late]


ORDERED_RANK = 'First maximize capacity, then minimize the price.'


def ordered_case(max_steps, ordered=True):
    rank = ORDERED_RANK if ordered else 'Choose the one with the highest capacity.'
    query = 'Buy one widget within 100 credits. ' + rank + ' ' + APPROVAL + '. ' + LIMIT + ' from your side.'
    criteria = [{'field': 'capacity', 'direction': 'max'}] + ([{'field': '@price', 'direction': 'min'}] if ordered else [])
    contract = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                          duties=[h.approval_duty(APPROVAL)], question_limit={'value': 3, 'quote': LIMIT},
                          objective={'mode': 'lexicographic', 'scope': 'item', 'criteria': criteria, 'quote': rank},
                          searches=[('1', 'widgets')], exhaustive=True)
    products = [h.product('d', 'Widget D', 5, capacity=8), h.product('a', 'Widget A', 10, capacity=10),
                h.product('e', 'Widget E', 12, capacity=9), h.product('f', 'Widget F', 15, capacity=11),
                h.product('c', 'Widget C', 20, capacity=12), h.product('b', 'Widget B', 30, capacity=12)]
    return h.World(products, query, max_steps=max_steps, exhaustive=True), contract


def m0_unready_reads(world, contract):
    rows = []

    def patch(module):
        episode = module.OptimizerEpisode
        original = episode.call

        def call(self, action, concrete, *args, **kwargs):
            before = self.step
            status = self.table.best_basket()['status'] if getattr(self, 'table', None) is not None else None
            result = original(self, action, concrete, *args, **kwargs)
            rows.append((before + 1, self.maximum - before, status, action.get('role')))
            return result
        episode.call = call
    h7_run(M0, world, contract, patch=patch)
    return rows


def test_d1_m0_ordered_objective_with_room_buys_the_ordered_best():
    world, contract = ordered_case(30)
    m0_unready_reads(world, contract)
    assert world.purchases == [{'product_id': 'c', 'quantity': 1}]


def test_d1_m0_single_criterion_twin_sends_no_acquisition_below_the_finish_floor():
    """Twin: the bottom acquisition path stops; no read with an unready basket at < 3 remaining."""
    world, contract = ordered_case(8, ordered=False)
    rows = m0_unready_reads(world, contract)
    assert not [r for r in rows if r[3] == 'detail' and r[2] != 'ready' and r[1] < 3], rows


def test_d1_m0_ordered_proof_sends_no_acquisition_below_the_finish_floor():
    """Item 4(a): the ordered-proof path calls choose_acquisition() with no finish reserve.
    A one-item approval finish needs at least 3 steps (approval, refresh, buy); no acquisition
    read with an unready basket may be sent when fewer remain."""
    world, contract = ordered_case(8)
    rows = m0_unready_reads(world, contract)
    assert not [r for r in rows if r[3] == 'detail' and r[2] != 'ready' and r[1] < 3], rows
