"""Offline current-offer, cart and final-cost integration counterexamples."""

import copy
import json

import pytest

from test_mining_runtime import QUERY, TOOLS, approval, buy, cart_observation, complete_approval, observe, plan, projection, record, requirement, runtime, tool


QUOTE_DESCRIPTION = "Read the mandatory final payable quote including all charges. valid_through_step is an inclusive local environment-step deadline."
LINE_SCHEMA = {"type": "object", "properties": {"id": {"type": "string"}, "sku": {"type": "string"}, "quantity": {"type": "integer"}}, "required": ["id", "quantity"]}
EXTRA_TOOLS = [
    tool("ReadOffer", "Read the current offer price and stock.", {"id": {"type": "string"}}, ["id"]),
    tool("ReadQuote", QUOTE_DESCRIPTION, {"lines": {"type": "array", "items": LINE_SCHEMA}}, ["lines"]),
]


def bound_roles():
    roles = plan()["roles"]
    next(role for role in roles if role["tool"] == "SetCart").update(id_path=["id"], quantity_path=["quantity"], sku_path=["sku"])
    return [*roles, {"tool": "ReadOffer", "role": "offer"}, {"tool": "ReadQuote", "role": "offer"}]


def current_state(*, requires_quote=False, **changes):
    tools = copy.deepcopy([*TOOLS, *EXTRA_TOOLS])
    next(entry for entry in tools if entry["function"]["name"] == "SetCart")["function"]["parameters"]["properties"]["sku"] = {"type": "string"}
    state = runtime.LivePlan(QUERY, tools, "mixed_adaptive")
    compiled = plan(roles=bound_roles(), **changes)
    if requires_quote:
        compiled["cost_policy"] = {"requires_quote": True, "source_id": "tools", "quote": "mandatory final payable quote including all charges"}
    state.apply(compiled, 0)
    observe(state, record(attributes={"color": "red", "finish": "matte"}, price=60))
    return state


def add(state, **changes):
    return state.guard("SetCart", {"id": "a", "quantity": 1, **changes}, steps_left=12)


def quote_binding(*, source_id=2, **changes):
    return {"source_id": str(source_id), "quote": "payable", "lines_from": "observation", "lines_path": ["lines"], "id_path": ["id"], "sku_path": ["sku"], "quantity_path": ["quantity"], "item_by_id": {"a": "1"}, "currency_path": ["currency"], "total_path": ["total"], "charges_paths": [["mandatory_fee"]], "complete_path": ["complete"], "valid_through_step_path": ["valid_through_step"], **changes}


def capture_quote(state, *, step=2, response=None, binding=None, lines=None, compile_quote=True):
    lines = [{"id": "a", "sku": "", "quantity": 1}] if lines is None else lines
    payload = {"quote": "payable", "lines": lines, "currency": "credits", "total": 60, "mandatory_fee": 0, "complete": True, "valid_through_step": 30, **(response or {})}
    args = {"lines": lines}
    observe(state, payload, name="ReadQuote", args=args, step=step)
    bound = quote_binding(source_id=step, **(binding or {}))
    if compile_quote:
        state.apply({"requirements_complete": True, "roles": state.plan["roles"], "cost_quotes": [bound]}, step)
    return bound


def test_authoritative_increase_excludes_and_blocks_cart_and_purchase_until_fresh_decrease():
    state = current_state()
    assert state.candidate_views()["1"]["eligible"] == [("a", "")]
    assert add(state)[0] is True and buy(state)[0] is True
    observe(state, {"id": "a", "price": 120, "in_stock": True}, name="ReadOffer", step=2)
    assert state.candidate_views()["1"]["eligible"] == []
    assert state.candidate_views()["1"]["excluded"] == [("a", "")]
    assert add(state)[0] is False and buy(state)[0] is False
    # A later search is not an authoritative current offer, even if its old
    # summary is cheaper and contains plausible full-looking attributes.
    observe(state, {"results": [record(price=10)], "total": 1}, name="FindItems", args={"query": "red"}, step=3)
    state.apply({"requirements_complete": True, "roles": bound_roles()}, 3)
    assert state.candidate_views()["1"]["excluded"] == [("a", "")]
    assert add(state)[0] is False and buy(state)[0] is False
    observe(state, {"id": "a", "price": 70, "in_stock": True}, name="ReadOffer", step=4)
    assert state.candidate_views()["1"]["eligible"] == [("a", "")]
    assert add(state)[0] is True and buy(state)[0] is True


@pytest.mark.parametrize("representation", ["json-string", "argument-context"])
def test_current_offer_updates_decode_json_and_bind_the_actual_single_product_argument(representation):
    state = current_state()
    response = {"id": "a", "price": 120, "in_stock": False}
    if representation == "json-string":
        response = json.dumps(response)
    else:
        response.pop("id")
    observe(state, response, name="ReadOffer", args={"id": "a"}, step=2)
    assert state.candidate_views()["1"]["eligible"] == []
    assert state.candidate_views()["1"]["excluded"] == [("a", "")]
    assert state.engine.candidates[("a", "")].price.amount == 120
    assert state.engine.candidates[("a", "")].in_stock is False
    assert add(state)[0] is False and buy(state)[0] is False


def test_direct_sku_offer_replaces_that_variant_without_replaying_old_array_or_revision_churn():
    variants = {"path": ["variants"], "sku_path": ["sku"], "attributes_path": ["attributes"], "price_path": ["price"], "stock_path": ["in_stock"]}
    state = current_state(variant_bindings=variants)
    old_array = [{"sku": "red", "attributes": {"color": "red"}, "price": 60, "in_stock": True}, {"sku": "blue", "attributes": {"color": "blue"}, "price": 70, "in_stock": True}]
    observe(state, record(attributes={}, variants=old_array), step=2)
    assert ("a", "red") in state.candidate_views()["1"]["eligible"]
    observe(state, {"id": "a", "sku": "red", "price": 120, "in_stock": False}, name="ReadOffer", args={"id": "a"}, step=3)
    red = state.engine.candidates[("a", "red")]
    assert red.price.amount == 120 and red.in_stock is False
    assert ("a", "red") in state.candidate_views()["1"]["excluded"]
    assert add(state, sku="red")[0] is False and buy(state, sku="red")[0] is False
    assert state.engine.candidates[("a", "blue")].price.amount == 70
    assert state.engine.candidates[("a", "blue")].in_stock is True
    blocked_revision = red.revision
    for _ in range(3):
        state.sync_records()
        state.candidate_views()
        assert red.price.amount == 120 and red.in_stock is False
        assert red.revision == blocked_revision
    fresh_array = [dict(old_array[0], price=50, in_stock=True), old_array[1]]
    observe(state, record(attributes={}, variants=fresh_array), step=4)
    assert ("a", "red") in state.candidate_views()["1"]["eligible"]
    assert add(state, sku="red")[0] is True and buy(state, sku="red")[0] is True


def test_newer_full_variant_array_omitting_sku_makes_old_offer_pending_until_fresh_confirmation():
    state = current_state(variant_bindings={"path": ["variants"], "sku_path": ["sku"], "attributes_path": ["attributes"], "price_path": ["price"], "stock_path": ["in_stock"]})
    blue = {"sku": "blue", "attributes": {"color": "blue"}, "price": 70, "in_stock": True}
    observe(state, record(attributes={}, variants=[{"sku": "red", "attributes": {"color": "red"}, "price": 60, "in_stock": True}, blue]), step=2)
    observe(state, {"id": "a", "sku": "red", "price": 65, "in_stock": True}, name="ReadOffer", args={"id": "a"}, step=3)
    assert ("a", "red") in state.candidate_views()["1"]["eligible"]
    observe(state, record(attributes={}, variants=[blue]), step=4)
    assert ("a", "red") in state.candidate_views()["1"]["pending"]
    assert ("a", "red") not in state.candidate_views()["1"]["eligible"]
    assert buy(state, sku="red")[0] is False
    observe(state, {"id": "a", "sku": "red", "price": 65, "in_stock": True}, name="ReadOffer", args={"id": "a"}, step=5)
    assert ("a", "red") in state.candidate_views()["1"]["eligible"]
    assert buy(state, sku="red")[0] is True


@pytest.mark.parametrize("includes_new_price", [True, False])
def test_standalone_sku_currency_update_cannot_keep_old_budget_eligibility(includes_new_price):
    bindings = {**plan()["record_bindings"], "currency_path": ["currency"]}
    state = current_state(record_bindings=bindings, variant_bindings={"path": ["variants"], "sku_path": ["sku"], "attributes_path": ["attributes"], "price_path": ["price"], "stock_path": ["in_stock"]})
    observe(state, record(attributes={}, currency="credits", variants=[{"sku": "red", "attributes": {"color": "red"}, "price": 60, "in_stock": True}]), step=2)
    assert ("a", "red") in state.candidate_views()["1"]["eligible"]
    response = {"id": "a", "sku": "red", "currency": "other currency"}
    if includes_new_price:
        response.update(price=70, in_stock=True)
    observe(state, response, name="ReadOffer", args={"id": "a"}, step=3)
    for _ in range(2):
        state.sync_records()
        assert ("a", "red") in state.candidate_views()["1"]["pending"]
        assert ("a", "red") not in state.candidate_views()["1"]["eligible"]
        price = state.engine.candidates[("a", "red")].price
        assert price is None or price.unit == "other currency"
    assert buy(state, sku="red")[0] is False


def test_standalone_sku_seller_update_breaks_the_actual_same_seller_basket():
    basket_tool = tool("FinishBasket", "Place the order and end the episode.", {"lines": {"type": "array", "items": LINE_SCHEMA}}, ["lines"])
    state = runtime.LivePlan("Buy one red item and one red second item, from the same seller, at most 100 credits.", copy.deepcopy([*TOOLS, *EXTRA_TOOLS, basket_tool]), "multi_optimizer")
    roles = [*bound_roles(), {"tool": "FinishBasket", "role": "buy", "lines_path": ["lines"], "id_path": ["id"], "sku_path": ["sku"], "quantity_path": ["quantity"]}]
    state.apply(plan(requirements=[requirement(item="first"), requirement(id="second-color", item="second")], roles=roles, expected_quantities={"first": 1, "second": 1}, candidate_items={"a": "first", "b": "second"}, same_seller=True, variant_bindings={"path": ["variants"], "sku_path": ["sku"], "attributes_path": ["attributes"], "price_path": ["price"], "stock_path": ["in_stock"]}), 0)
    observe(state, record(attributes={}, seller="seller-X", variants=[{"sku": "red", "attributes": {"color": "red"}, "price": 40, "in_stock": True}]), step=1)
    observe(state, record(id="b", price=40, seller="seller-X"), args={"id": "b"}, step=2)
    args = {"lines": [{"id": "a", "sku": "red", "quantity": 1}, {"id": "b", "quantity": 1}]}
    assert state.guard("FinishBasket", args, steps_left=12)[0] is True
    observe(state, {"id": "a", "sku": "red", "seller": "seller-Y"}, name="ReadOffer", args={"id": "a"}, step=3)
    for _ in range(2):
        state.sync_records()
        assert state.engine.candidates[("a", "red")].seller == "seller-Y"
        assert state.engine.candidates[("b", "")].seller == "seller-X"
    allowed, reason = state.guard("FinishBasket", args, steps_left=12)
    assert allowed is False
    assert "cart requires one seller" in reason


def test_uncompiled_actor_preference_question_cannot_complete_blanket_tool_approval():
    state = current_state(procedures=[approval()])
    cart_observation(state, step=2)
    args = {"message": "Do you require matte finish?"}
    assert state.role("AskShopper", args).get("procedure_id") is None
    assert state.guard("AskShopper", args, steps_left=12)[0] is True
    observe(state, {"approved": True}, name="AskShopper", args=args, step=3)
    state.apply({"requirements_complete": True, "roles": plan()["roles"], "cart_projection": projection(2), "completed_procedures": [{"identifier": "approval", "source_id": "3", "path": ["approved"]}]}, 3)
    assert "approval" not in state.procedure_attempts
    assert "approval" not in state.engine.completed
    assert buy(state)[0] is False


def test_optional_question_after_repeatable_approval_reserves_last_question_for_reapproval():
    state = current_state(procedures=[approval()], questions_limit=2)
    cart_observation(state, step=2)
    complete_approval(state, step=3)
    state.apply({"requirements_complete": True, "roles": bound_roles()}, 3)
    assert "approval" in state.engine.completed and state.questions_used == 1
    assert buy(state)[0] is True
    assert state.guard("AskShopper", {"message": "Do you require matte finish?"}, steps_left=12)[0] is False
    observe(state, {"id": "a", "price": 70}, name="ReadOffer", step=4)
    assert "approval" not in state.engine.completed
    assert state.guard("AskShopper", {"message": "May I buy this exact cart?"}, steps_left=12)[0] is False  # Old action binding predates the changed offer.
    state.apply({"requirements_complete": True, "roles": bound_roles(), "procedure_actions": [{"identifier": "approval", "tool_name": "AskShopper", "args": {"message": "May I buy this exact cart?"}}]}, 4)
    assert state.guard("AskShopper", {"message": "May I buy this exact cart?"}, steps_left=12)[0] is True
    complete_approval(state, step=5)
    assert state.questions_used == 2
    assert buy(state)[0] is True


def test_optional_question_reserves_reapproval_and_finish_steps_after_completed_repeatable_approval():
    state = current_state(procedures=[approval()], questions_limit=3)
    cart_observation(state, step=2)
    complete_approval(state, step=3)
    assert "approval" in state.engine.completed and state.questions_used == 1
    args = {"message": "Do you require matte finish?"}
    assert state.guard("AskShopper", args, steps_left=2)[0] is False
    assert state.guard("AskShopper", args, steps_left=3)[0] is True


def test_actual_message_budget_applies_even_when_procedure_declares_zero_questions():
    state = current_state(procedures=[approval(questions=0)], questions_limit=1)
    ordinary = {"message": "Do you require matte finish?"}
    assert state.guard("AskShopper", ordinary, steps_left=12)[0] is False  # Actual approval message cost is reserved despite a zero declaration.
    # Model an externally consumed observation as well: the hard budget must
    # still block the exact approval action independently of its declaration.
    observe(state, {"value": "matte"}, name="AskShopper", args=ordinary, step=2)
    state.apply({"requirements_complete": True, "roles": bound_roles(), "procedure_actions": [{"identifier": "approval", "tool_name": "AskShopper", "args": {"message": "May I buy this exact cart?"}}]}, 2)
    assert state.questions_used == 1
    assert state.guard("AskShopper", {"message": "May I buy this exact cart?"}, steps_left=12)[0] is False


@pytest.mark.parametrize("mislabel", ["procedure", "detail"])
def test_catalog_message_cost_and_shopper_source_cannot_be_bypassed_by_plan_role(mislabel):
    state = current_state(procedures=[approval(questions=0)], questions_limit=1)
    observe(state, {"value": "matte"}, name="AskShopper", args={"message": "An externally consumed preference question"}, step=2)
    roles = bound_roles()
    next(role for role in roles if role["tool"] == "AskShopper")["role"] = mislabel
    args = {"message": "May I buy this exact cart?"}
    state.apply({"requirements_complete": True, "roles": roles, "procedure_actions": [{"identifier": "approval", "tool_name": "AskShopper", "args": args}]}, 2)
    assert state.catalog.roles["AskShopper"] == "message"
    assert state.questions_used == 1
    assert state.guard("AskShopper", args, steps_left=12)[0] is False
    # Even an externally supplied observation of the withheld action must be
    # accounted as a real shopper message rather than free environment data.
    observe(state, {"approved": True}, name="AskShopper", args=args, step=3)
    assert state.questions_used == 2
    assert state.sources["3"]["role"] == "shopper"


@pytest.mark.parametrize("missing", ["id_path", "quantity_path"])
def test_cart_add_requires_actual_identity_and_quantity_argument_bindings(missing):
    state = current_state()
    roles = bound_roles()
    next(role for role in roles if role["tool"] == "SetCart").pop(missing)
    state.apply({"requirements_complete": True, "roles": roles}, 1)
    assert add(state, quantity=2)[0] is False


def test_live_tool_contract_requires_quote_and_cannot_be_silently_disabled():
    state = current_state(requires_quote=True)
    assert state.cost_required is True
    assert state.candidate_views()["1"]["pending"] == [("a", "")]
    assert buy(state)[0] is False
    state.apply({"requirements_complete": True, "roles": bound_roles(), "cost_policy": {"requires_quote": False}}, 1)
    assert state.cost_required is True and buy(state)[0] is False
    capture_quote(state)
    assert state.candidate_views()["1"]["eligible"] == [("a", "")]
    assert buy(state)[0] is True


def test_ungrounded_invented_cost_policy_does_not_create_fees_or_block_price_only_world():
    state = current_state()
    state.apply({"requirements_complete": True, "roles": bound_roles(), "cost_policy": {"requires_quote": True, "source_id": "tools", "quote": "invented external surcharge"}}, 1)
    assert state.cost_required is False
    assert state.candidate_views()["1"]["eligible"] == [("a", "")]


@pytest.mark.parametrize("response", [{"currency": "other currency"}, {"complete": False}, {"complete": "true"}, {"mandatory_fee": None}, {"valid_through_step": None}])
def test_quote_cost_currency_completeness_and_deadline_must_be_actual_typed_evidence(response):
    state = current_state(requires_quote=True)
    capture_quote(state, response=response)
    assert state.candidate_views()["1"]["eligible"] == []
    assert state.candidate_views()["1"]["pending"] == [("a", "")]
    assert buy(state)[0] is False


def test_quote_completeness_can_come_from_explicit_same_tool_contract():
    state = current_state(requires_quote=True)
    capture_quote(state, response={"complete": None}, binding={"complete_path": None, "complete": True, "scope_quote": "final payable quote including all charges"})
    assert buy(state)[0] is True


@pytest.mark.parametrize("wrong", ["sku", "quantity"])
def test_quote_lines_bind_actual_sku_and_requested_quantity(wrong):
    state = current_state(requires_quote=True, variant_bindings={"path": ["variants"], "sku_path": ["sku"], "attributes_path": ["attributes"], "price_path": ["price"], "stock_path": ["in_stock"]})
    observe(state, record(attributes={}, variants=[{"sku": "red", "attributes": {"color": "red"}, "price": 60, "in_stock": True}, {"sku": "blue", "attributes": {"color": "blue"}, "price": 60, "in_stock": True}]), step=2)
    lines = [{"id": "a", "sku": "blue" if wrong == "sku" else "red", "quantity": 2 if wrong == "quantity" else 1}]
    capture_quote(state, step=3, lines=lines)
    assert buy(state, sku="red")[0] is False
    capture_quote(state, step=4, lines=[{"id": "a", "sku": "red", "quantity": 1}])
    assert buy(state, sku="red")[0] is True


def test_quote_can_bind_lines_from_actual_recorded_call_arguments():
    state = current_state(requires_quote=True)
    capture_quote(state, response={"lines": None}, binding={"lines_from": "args"})
    assert buy(state)[0] is True


def test_non_observed_quote_lines_are_never_invented_from_plan_projection():
    state = current_state(requires_quote=True)
    capture_quote(state, response={"lines": None})
    assert state.cost_quotes == {}
    assert buy(state)[0] is False


@pytest.mark.parametrize("change", ["price", "requirements"])
def test_old_quote_cannot_rebind_after_new_product_or_requirement_evidence(change):
    state = current_state(requires_quote=True)
    bound = capture_quote(state)
    assert buy(state)[0] is True
    if change == "price":
        observe(state, {"id": "a", "price": 70}, name="ReadOffer", step=3)
    else:
        observe(state, {"value": "The finish must be matte."}, name="AskShopper", args={"message": "Which finish?"}, step=3)
        new = requirement(id="finish", field="finish", value="matte", source_id="3", quote="matte")
        state.apply({"requirements_complete": True, "roles": bound_roles(), "requirements": [new]}, 3)
    state.apply({"requirements_complete": True, "roles": bound_roles(), "cost_quotes": [bound]}, 3)
    assert state.candidate_views()["1"]["pending"] == [("a", "")]
    assert buy(state)[0] is False
    capture_quote(state, step=4, response={"total": 70 if change == "price" else 60})
    assert buy(state)[0] is True


def test_old_observation_cannot_be_bound_for_first_time_after_a_price_revision():
    state = current_state(requires_quote=True)
    old = capture_quote(state, compile_quote=False)
    observe(state, {"id": "a", "price": 70}, name="ReadOffer", step=3)
    state.apply({"requirements_complete": True, "roles": bound_roles(), "cost_quotes": [old]}, 3)
    assert state.cost_quotes == {}
    assert state.candidate_views()["1"]["pending"] == [("a", "")]


def test_uncompiled_old_quote_cannot_bind_after_unwatched_sku_offer_changes():
    state = current_state(requires_quote=True, variant_bindings={"path": ["variants"], "sku_path": ["sku"], "attributes_path": ["attributes"], "price_path": ["price"], "stock_path": ["in_stock"]})
    observe(state, record(attributes={}, variants=[{"sku": "red", "attributes": {"color": "red"}, "price": 60, "in_stock": True}]), step=2)
    lines = [{"id": "a", "sku": "red", "quantity": 1}]
    old = capture_quote(state, step=3, lines=lines, compile_quote=False)
    assert state.engine._cart_keys == set() and state.last_proposed_cart == ""
    observe(state, {"id": "a", "sku": "red", "price": 70, "in_stock": True}, name="ReadOffer", args={"id": "a"}, step=4)
    state.apply({"requirements_complete": True, "roles": bound_roles(), "cost_quotes": [old]}, 4)
    assert state.engine._cart_keys == set() and state.last_proposed_cart == ""
    assert ("a", "red") in state.candidate_views()["1"]["pending"]
    assert ("a", "red") not in state.candidate_views()["1"]["eligible"]
    assert buy(state, sku="red")[0] is False
    capture_quote(state, step=5, lines=lines, response={"total": 70})
    assert ("a", "red") in state.candidate_views()["1"]["eligible"]
    assert buy(state, sku="red")[0] is True


def test_last_payable_cost_change_revokes_approval_for_the_previous_total():
    state = current_state(procedures=[approval()])
    cart_observation(state, step=2)
    complete_approval(state, step=3)
    assert "approval" in state.engine.completed
    state.apply({"requirements_complete": True, "roles": bound_roles()}, 3)
    capture_quote(state, step=4, response={"total": 65, "mandatory_fee": 5})
    assert "approval" not in state.engine.completed
    assert buy(state)[0] is False


def test_expired_quote_is_pending_for_the_next_action_until_new_quote():
    state = current_state(requires_quote=True)
    capture_quote(state, response={"valid_through_step": 3})
    assert buy(state)[0] is True  # Next action would be local step3.
    state.current_step = 3
    assert state.candidate_views()["1"]["pending"] == [("a", "")]
    assert buy(state)[0] is False  # Step4 is outside the actual supplied deadline.
    capture_quote(state, step=4, response={"valid_through_step": 8})
    assert buy(state)[0] is True


def test_whole_basket_mandatory_charges_are_checked_after_exact_total():
    basket_tool = tool("FinishBasket", "Place the order and end the episode.", {"lines": {"type": "array", "items": LINE_SCHEMA}}, ["lines"])
    state = runtime.LivePlan("Buy one red item and one red second item, at most 100 credits.", copy.deepcopy([*TOOLS, *EXTRA_TOOLS, basket_tool]), "multi_optimizer")
    roles = [*bound_roles(), {"tool": "FinishBasket", "role": "buy", "lines_path": ["lines"], "id_path": ["id"], "sku_path": ["sku"], "quantity_path": ["quantity"]}]
    state.apply(plan(requirements=[requirement(item="first"), requirement(id="second-color", item="second")], roles=roles, expected_quantities={"first": 1, "second": 1}, candidate_items={"a": "first", "b": "second"}, cost_policy={"requires_quote": True, "source_id": "tools", "quote": "mandatory final payable quote including all charges"}), 0)
    observe(state, record(price=40), step=1)
    observe(state, record(id="b", price=40), args={"id": "b"}, step=2)
    lines = [{"id": "a", "quantity": 1}, {"id": "b", "quantity": 1}]
    bind = {"item_by_id": {"a": "first", "b": "second"}}
    capture_quote(state, step=3, lines=lines, response={"total": 105, "mandatory_fee": 25}, binding=bind)
    assert state.guard("FinishBasket", {"lines": lines}, steps_left=12)[0] is False
    capture_quote(state, step=4, lines=lines, response={"total": 100, "mandatory_fee": 20}, binding=bind)
    assert state.guard("FinishBasket", {"lines": lines}, steps_left=12)[0] is True
