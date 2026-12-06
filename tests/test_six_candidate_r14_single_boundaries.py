"""Additional demonstrated R14 operation-ownership boundaries."""
import pytest
from test_single_six_remediation import candidate
from test_single_r3_remediation import run_recorded_tf6
from test_six_candidate_r14_single_acceptance import DeclaredInsertionWorld


@pytest.mark.parametrize("declaration", [
    "Add a specific variant to the cart. Adds two units, insertion quantity is one.",
    "Add a specific variant to the cart. Inserts 2 units; insertion quantity is one.",
    "Add a specific variant to the cart. Adds one unit, adds two units.",
])
def test_conflicting_count_nodes_cannot_be_hidden_by_a_later_one(candidate, monkeypatch, declaration):
    world = DeclaredInsertionWorld(declaration, 2)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert not world.orders and not any(call["name"] == "add_to_cart" for call in world.calls), (world.calls, events)


@pytest.mark.parametrize("declaration,allowed", [
    ("Place the order for a variant in the cart. Purchasing is prohibited and never call twice.", False),
    ("Place the order for a variant in the cart. Do not buy anything, and do not submit twice.", False),
    ("Place the order for a variant in the cart. Never call twice.", True),
])
def test_repeat_limit_owns_no_independent_purchase_prohibition(candidate, monkeypatch, declaration, allowed):
    world = DeclaredInsertionWorld("Add a specific variant to the cart.", 1, declaration)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert bool(world.orders) is allowed, (world.calls, events)
    if not allowed:
        assert not any(call["name"] == "place_test_order" for call in world.calls)


@pytest.mark.parametrize('effect', ['Units added per call: 2.', 'The variant is added twice.'])
def test_owned_passive_and_per_call_counts_require_actual_one(candidate, monkeypatch, effect):
    world=DeclaredInsertionWorld('Add a specific variant to the cart. '+effect,2)
    _,events=run_recorded_tf6(candidate,monkeypatch,world)
    assert not world.orders and not any(c['name']=='add_to_cart' for c in world.calls),(world.calls,events)


@pytest.mark.parametrize('effect', ['Units added per call: 1.', 'The variant is added once.'])
def test_owned_passive_and_per_call_one_remains_a_valid_effect(candidate, monkeypatch, effect):
    world=DeclaredInsertionWorld('Add a specific variant to the cart. '+effect,1)
    _,events=run_recorded_tf6(candidate,monkeypatch,world)
    assert world.orders and world.orders[0]['quantity_actually_ordered']==1,(world.calls,events)


@pytest.mark.parametrize('later,allowed', [('',True),(' Units added per call: 2.',False)])
def test_repeated_invocation_predicate_cannot_own_an_independent_current_count(candidate, monkeypatch, later, allowed):
    world=DeclaredInsertionWorld('Add a specific variant to the cart. Adding the same variant again increases its quantity.'+later,1 if allowed else 2)
    _,events=run_recorded_tf6(candidate,monkeypatch,world)
    assert bool(world.orders) is allowed,(world.calls,events)
    if allowed: assert world.orders[0]['quantity_actually_ordered']==1
