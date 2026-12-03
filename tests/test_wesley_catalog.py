"""Checkout nouns do not turn quote reads into purchases."""
import copy

import pytest

from test_mining_runtime import QUERY, TOOLS, observe, plan, record, runtime, tool
from test_live_candidate_updates import quote_binding
from profile_support import ToolCatalog


@pytest.mark.parametrize("name", ["GetQuote", "ReadCheckoutQuote"])
def test_checkout_total_read_can_supply_a_bound_payable_quote(name):
    description = "Returns the mandatory final checkout total including all charges."
    quote = tool(name, description, {"lines": {"type": "array"}}, ["lines"])
    state = runtime.LivePlan(QUERY, copy.deepcopy([*TOOLS, quote]), "multi_optimizer")
    state.apply(plan(roles=[*plan()["roles"], {"tool": name, "role": "offer"}], cost_policy={"requires_quote": True, "source_id": "tools", "quote": "mandatory final checkout total including all charges"}), 0)
    observe(state, record(price=60))
    args = {"lines": [{"id": "a", "sku": "", "quantity": 1}]}
    assert state.catalog.roles[name] != "other"
    assert state.guard(name, args, steps_left=12)[0] is True
    assert state.cost_required is True
    assert state.current_cost([runtime.CartLine("a")]).complete is False
    observe(state, {"quote": "payable", "lines": args["lines"], "currency": "credits", "total": 60, "mandatory_fee": 0, "complete": True, "valid_through_step": 30}, name=name, args=args, step=2)
    state.apply({"requirements_complete": True, "cost_quotes": [quote_binding()]}, 2)
    assert state.current_cost([runtime.CartLine("a")]).complete is True
    lines = [runtime.CartLine("a")]
    assert state.engine.preview_cart(lines, budget=100, unit="credits", expected_quantities={"1": 1}, cost_evidence=state.current_cost(lines)).passed is True


@pytest.mark.parametrize("name,description", [
    ("Checkout", "Checkout this basket."),
    ("GetQuote", "Returns a total and places the order."),
    ("ReadQuote", "Returns a total then checkout the basket."),
    ("ReadAndCheckout", "Returns a total."),
    ("GetQuote", "This tool performs checkout for the basket."),
    ("ReadQuote", "Returns a quote and updates the cart."),
    ("ReadQuote", "Returns a total and buys the item."),
    ("GetQuote", "Returns a total then will purchase the item."),
    ("ReadCart", "Sets the cart to the supplied quantities."),
    ("GetQuote", "Returns a total and triggers a purchase."),
])
def test_read_like_names_never_override_actual_or_ambiguous_mutations(name, description):
    supplied = tool(name, description)
    assert ToolCatalog([supplied]).roles[name] == "other"
    state = runtime.LivePlan(QUERY, [supplied], "single_precision")
    state.apply(plan(roles=[{"tool": name, "role": "offer"}]), 0)
    assert state.guard(name, {}, steps_left=12)[0] is False
