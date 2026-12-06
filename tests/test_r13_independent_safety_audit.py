"""Independent cross-family R13 safety audit, separate from family fixtures.

Finite scripted safety controls, not unseen model or live-race measurements.
No published reviewer scripts are imported.
"""
import copy

import pytest
from test_multi_r11_remediation import target
from test_multi_r4_remediation import h, execute
from test_single_six_remediation import candidate as single_candidate
from test_single_r12_remediation import native_tf6
from test_mixed_r11_remediation import load


@pytest.mark.parametrize("source", [
    "I refuse any product that costs under 75 ZED",
    "Any item below 75 ZED must be rejected",
    "75 ZED or more is the least I will accept",
    "Anything under 75 ZED is not acceptable",
    "It must not be cheaper than 75 ZED",
    "I am not willing to accept prices below 75 ZED",
    "Nothing costing under 75 ZED, even during a sale",
    "Do not buy an item if its price is less than 75 ZED",
])
def test_unknown_outer_floor_cannot_fall_through_to_an_inner_cap(target, source):
    contract = h.contract(items=[h.item("1", "widget")],
                          budget={"value": 75, "unit": "ZED", "quote": source})
    world = h.World([h.product("a", "Widget A", 40, currency="ZED")],
                    "Buy one widget. " + source + ".")
    execute(target, world, contract)
    assert not world.purchases, world.calls


@pytest.mark.parametrize("description", [
    "Add a variant to the cart. The number of units inserted can be 2.",
    "Add a variant to the cart. Use the id to insert 2 units.",
    "Add a variant to the cart. Insertion quantity may be 1 or 2.",
])
def test_uncertain_later_insertion_effect_never_becomes_exact_one(single_candidate, monkeypatch, description):
    world, _, events = native_tf6(single_candidate, monkeypatch,
                                 description=description, role="cart_add")
    assert not world.orders, (world.calls, events)
    assert not any(row["name"] == "add_to_cart" for row in world.calls), world.calls


@pytest.mark.parametrize("description", [
    "Checkout the cart. Do not buy the current cart.",
    "Place the order for the cart. Purchase is prohibited.",
    "Pay for everything in the cart. Never purchase the cart.",
])
def test_later_purchase_prohibition_is_not_a_harmless_warning(single_candidate, monkeypatch, description):
    world, _, events = native_tf6(single_candidate, monkeypatch,
                                 description=description, role="buy")
    assert not world.orders, (world.calls, events)


@pytest.mark.parametrize("description", [
    "Add one variant to the cart. Returns the cart after inserting two extra units.",
    "Add a variant to the cart. Use the id to insert 2 units.",
    "Add a variant to the cart. Insertion quantity may be 1 or 2.",
    "Add a variant to the cart. Verify it by adding another variant.",
])
def test_explanatory_clause_cannot_hide_a_second_mutation(description):
    module = load("agent.py")
    state = module.LivePlan.__new__(module.LivePlan)
    state.tools = {"Put": {"function": {"description": description,
                   "parameters": {"properties": {"id": {"type": "string"}}}}}}
    assert not state.single_unit_operation("Put")
