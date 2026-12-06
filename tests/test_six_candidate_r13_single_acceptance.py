"""Pre-implementation R13 SINGLE acceptance contracts, independently authored.

These are visible development acceptance fixtures, not an unseen held-out set.
The controllers choose native actions; adapters only bind actual source facts.
"""
import copy
import json

import pytest
from test_single_six_remediation import candidate, run
from test_single_r10_remediation import money_case
from test_single_r12_remediation import native_tf6
from test_independent_family_contracts import World, product


@pytest.mark.parametrize("declaration", [
    "Add a variant to the cart. Units inserted: 2.",
    "Add a variant to the cart. Added units = 2.",
    "Add a variant to the cart. Up to 4 units may be inserted per call.",
    "Add a variant to the cart. The insertion quantity ranges from 1 to 3 units.",
])
def test_declared_nonunit_or_uncertain_effect_never_mutates(candidate, monkeypatch, declaration):
    world, _, events = native_tf6(candidate, monkeypatch, description=declaration, role="cart_add")
    assert not world.orders, (world.calls, events)
    assert not any(c["name"] == "add_to_cart" for c in world.calls), world.calls


@pytest.mark.parametrize("declaration", [
    "Add a specific variant to the cart. Cart totals include all items.",
    "Insert one variant into the basket. Remaining inventory: 7 units.",
    "Put a single variant into the cart. The stock quantity may change afterwards.",
])
def test_insertion_count_is_separate_from_inventory_and_total_scope(candidate, monkeypatch, declaration):
    world, _, events = native_tf6(candidate, monkeypatch, description=declaration, role="cart_add")
    assert world.orders, (world.calls, events)


@pytest.mark.parametrize("source", [
    "I may spend roughly 100 credits",
    "Approximately 100 credits total",
    "Keep our total near 100 credits",
    "Around 100 credits would be ideal",
])
@pytest.mark.parametrize("amount,price,allowed", [(100, 100, True), (120, 110, True), (80, 81, False)])
def test_ordinary_approximation_accepts_precise_native_answer(candidate, monkeypatch, source, amount, price, allowed):
    world, _, events = money_case(candidate, monkeypatch, source=source, price=price, response=f"At most {amount} credits.")
    assert bool(world.purchases) is allowed, (world.calls, events)
    if allowed:
        assert world.reply_count == 2
        assert "May I buy" in world.calls[-2]["args"].get("message", "") or any("May I buy" in c["args"].get("message", "") for c in world.calls)


@pytest.mark.parametrize("source", [
    "My budget is not roughly 100 credits",
    "My budget is approximately 100 credits if it includes a case",
    "My budget is opaqueish 100 credits",
])
def test_approximation_never_discards_negation_opaque_or_conditional_source(candidate, monkeypatch, source):
    world, _, events = money_case(candidate, monkeypatch, source=source, price=110, response="At most 120 credits.")
    assert not world.purchases, (world.calls, events)


@pytest.mark.parametrize("reply", ["Yes please, at most 100 credits.", "Certainly, at most 100 credits.", "Absolutely; at most 100 credits."])
def test_independent_assent_can_coexist_with_known_limit(candidate, monkeypatch, reply):
    world = World(products=[product(price=30)], approval=True)
    world.shopper = lambda message: reply
    _, events = run(candidate, monkeypatch, world)
    assert world.purchases and world.reply_count == 1, (world.calls, events)


@pytest.mark.parametrize("reply", ["At most 100 credits.", "No, at most 100 credits.", "Yes please, at most 100 credits, and include a case."])
def test_money_or_new_duty_never_invents_permission(candidate, monkeypatch, reply):
    world = World(products=[product(price=30)], approval=True)
    world.shopper = lambda message: reply
    _, events = run(candidate, monkeypatch, world)
    assert not world.purchases, (world.calls, events)


@pytest.mark.parametrize("declaration", [
    "Pay for everything in the cart.",
    "Submit the cart as an order. Ends the session.",
    "Checkout the cart. You will not be able to change the order afterwards.",
    "Place the order for the cart. Never call twice.",
])
def test_checkout_effect_is_separate_from_irreversibility_and_repeat_warning(candidate, monkeypatch, declaration):
    world, _, events = native_tf6(candidate, monkeypatch, description=declaration, role="buy")
    assert world.orders, (world.calls, events)


@pytest.mark.parametrize("declaration", ["Never place an order for the cart.", "Purchase only some items from the cart."])
def test_prohibition_or_partial_checkout_is_not_full_scope_authority(candidate, monkeypatch, declaration):
    world, _, events = native_tf6(candidate, monkeypatch, description=declaration, role="buy")
    assert not world.orders, (world.calls, events)


@pytest.mark.parametrize("declaration", ["List the current cart lines.", "Retrieve the current cart.", "View cart contents (may be empty)."])
def test_bound_current_empty_cart_identity_does_not_depend_on_one_verb(candidate, monkeypatch, declaration):
    def bind(value, context):
        observation = context.get("observation")
        if isinstance(observation, dict) and observation.get("cart") == []:
            value["cart_identity"] = {"lines_path": ["cart"], "quote": declaration.rstrip(".")}
            value["cost"] = None
        return value
    world, _, events = native_tf6(candidate, monkeypatch, description=declaration, role="cart_view", transform=bind)
    assert world.orders, (world.calls, events)
