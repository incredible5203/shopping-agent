"""Counterexamples from the three candidate reviews, with offline stores only."""
import copy
import json

import pytest

from test_mining_runtime import approval, buy, cart_observation, complete_approval, certified_coverage, fresh_state, observe, plan, projection, record, requirement, runtime
from test_live_candidate_updates import capture_quote, current_state, quote_binding


@pytest.mark.parametrize("field", ["requirements", "roles", "drops", "changes", "clarification_results", "cost_quotes", "procedure_actions"])
def test_invalid_plan_is_atomic_and_does_not_remove_previous_requirements(field):
    state = fresh_state()
    before = copy.deepcopy(state.requirements)
    revision = state.engine.requirement_revision
    with pytest.raises(ValueError):
        state.apply({"requirements_complete": True, "drops": [{"id": "requested-color"}], field: None}, 2)
    assert state.requirements == before
    assert state.engine.requirement_revision == revision


def test_bad_advisory_work_does_not_discard_valid_critical_state():
    state = fresh_state()
    before = copy.deepcopy(state.requirements)
    state.apply({"requirements_complete": True, "work": [{"tool_name": "ReadItem", "args": {"id": "a"}, "benefit": None}]}, 1)
    assert state.last_plan_step == 1 and state.requirements == before
    assert state.work == [] and state.advisory_diagnostics
    assert state.plan["requirements_complete"] is True


@pytest.mark.parametrize("invalid", [{"criteria": [{"field": "@price", "direction": "sideways"}]}, {"voucher": {"kind": "invented", "discount": 10}}, {"expected_quantities": None}])
def test_invalid_protected_rule_is_rejected_before_it_can_be_frozen(invalid):
    state = fresh_state()
    before = copy.deepcopy(state.protected_rules)
    with pytest.raises(ValueError):
        state.apply({"requirements_complete": True, **invalid}, 1)
    assert state.protected_rules == before


def test_invalid_procedure_is_not_committed_and_can_be_repaired_next_turn():
    state = fresh_state()
    with pytest.raises(ValueError):
        state.apply({"requirements_complete": True, "procedures": [approval(steps=None)]}, 1)
    assert state.procedure_specs == {}
    state.apply({"requirements_complete": True, "procedures": [approval()]}, 2)
    assert "approval" in state.engine.procedures


def test_unrelated_answer_cannot_soften_original_hard_color_requirement():
    state = fresh_state()
    observe(state, record(attributes={"color": "blue", "finish": "matte"}))
    observe(state, {"answer": "Matte."}, name="AskShopper", args={"message": "What finish do you need?"}, step=2)
    state.apply({"requirements_complete": True, "requirements": [requirement(hard=False, source_id="2", quote="Matte.")]}, 2)
    assert state.requirements["requested-color"]["hard"] is True
    assert buy(state)[0] is False


def test_same_field_scalar_answer_cannot_reverse_the_constraint_operator():
    state = fresh_state()
    observe(state, record(attributes={"color": "blue"}))
    observe(state, {"answer": "red"}, name="AskShopper", args={"message": "What color do you require?"}, step=2)
    state.apply({"requirements_complete": True, "requirements": [requirement(op="ne", source_id="2", quote="red")]}, 2)
    assert state.requirements["requested-color"]["op"] == "eq"
    assert buy(state)[0] is False


def test_unrelated_answer_cannot_drop_or_weaken_purchase_procedure():
    state = fresh_state(procedures=[approval()])
    observe(state, {"answer": "Matte."}, name="AskShopper", args={"message": "What finish?"}, step=1)
    state.apply({"requirements_complete": True, "procedure_drops": [{"id": "approval", "source_id": "1", "quote": "Matte."}], "procedures": [approval(required=False, source_id="1", quote="Matte.")]}, 1)
    assert state.engine.procedures["approval"].required is True
    assert state.constraint_diagnostics


def test_explicit_same_field_value_revision_is_allowed_without_staling_store_facts():
    state = fresh_state()
    observe(state, record(attributes={"color": "blue"}))
    update = {"item": "1", "field": "color", "op": "eq", "value": "blue", "hard": True, "action": "replace", "intent_quote": "red"}
    observe(state, {"revision": update}, name="AskShopper", args={"message": "Has the color changed?"}, step=2)
    authority = {"source_id": "2", "path": ["revision"]}
    revised = requirement(value="blue", source_id="2", quote="blue")
    permission = {"id": "requested-color", "source_id": "2", "quote": "blue", "authority": authority}
    state.apply({"requirements_complete": True, "requirements": [revised], "requirement_updates": [permission], "changes": [{"source_id": "2", "quote": "blue"}]}, 2)
    assert state.requirements["requested-color"]["value"] == "blue"
    assert not state.engine.candidates[("a", "")].stale
    assert buy(state)[0] is True


def test_explicit_named_field_withdrawal_is_distinct_from_an_approval_yes():
    state = fresh_state()
    withdrawal = {"item": "1", "field": "color", "op": "eq", "value": "red", "hard": True, "action": "withdraw", "intent_quote": "red"}
    observe(state, {"revision": withdrawal}, name="AskShopper", args={"message": "Any requirement changes?"}, step=1)
    permission = {"id": "requested-color", "source_id": "1", "quote": "withdraw", "authority": {"source_id": "1", "path": ["revision"]}}
    state.apply({"requirements_complete": True, "drops": [{"id": "requested-color", "source_id": "1", "quote": "withdraw"}], "requirement_updates": [permission]}, 1)
    assert state.requirements == {}


def test_approval_completion_reuses_verified_cart_without_resending_projection():
    state = fresh_state(procedures=[approval()])
    observe(state, record(price=60))
    cart_observation(state)
    state.apply({"requirements_complete": True, "procedure_actions": [{"identifier": "approval", "tool_name": "AskShopper", "args": {"message": "May I buy this exact cart?"}}]}, 2)
    observe(state, {"approved": True}, name="AskShopper", args={"message": "May I buy this exact cart?"}, step=3)
    state.apply({"requirements_complete": True, "completed_procedures": [{"identifier": "approval", "source_id": "3", "path": ["approved"]}]}, 3)
    assert "approval" in state.engine.completed
    assert buy(state)[0] is True


def test_direct_buy_approval_uses_verified_proposed_lines_without_a_physical_cart():
    state = fresh_state(procedures=[approval()])
    observe(state, record(price=60))
    args = {"message": "May I buy one Example item for 60 credits?"}
    state.apply({"requirements_complete": True, "procedure_actions": [{"identifier": "approval", "tool_name": "AskShopper", "args": args, "lines": [{"id": "a", "sku": "", "quantity": 1, "item": "1"}]}]}, 1)
    observe(state, {"approved": True}, name="AskShopper", args=args, step=2)
    state.apply({"requirements_complete": True, "completed_procedures": [{"identifier": "approval", "source_id": "2", "path": ["approved"]}]}, 2)
    assert not state.cart
    assert "approval" in state.engine.completed
    assert buy(state)[0] is True
    assert buy(state, quantity=2)[0] is False


@pytest.mark.parametrize("field", ["color", "@seller"])
def test_scoped_fact_event_cannot_be_cleared_by_replaying_old_detail(field):
    state = fresh_state(same_seller=field == "@seller")
    observe(state, record())
    observe(state, {"notice": "an offer field changed"}, name="FindItems", args={"query": "red"}, step=2)
    state.apply({"requirements_complete": True, "changes": [{"source_id": "2", "quote": "field changed", "keys": [["a", ""]], "fields": [field]}]}, 2)
    state.sync_records()
    assert buy(state)[0] is False
    assert state.candidate_views()["1"]["eligible"] == []
    observe(state, record(), step=3)
    state.apply({"requirements_complete": True}, 3)
    assert buy(state)[0] is True


def test_rejected_overbudget_buy_is_a_pure_preview_of_another_cart():
    state = fresh_state(procedures=[approval()], candidate_items={"a": "1", "b": "1"})
    observe(state, record(price=60))
    observe(state, record(id="b", price=120), args={"id": "b"}, step=2)
    cart_observation(state, step=3)
    complete_approval(state, step=4)
    before = (dict(state.engine.completed), state.approval_floor, state.engine._cart_signature, set(state.engine._cart_keys))
    assert buy(state, id="b")[0] is False
    assert before == (dict(state.engine.completed), state.approval_floor, state.engine._cart_signature, set(state.engine._cart_keys))
    assert buy(state)[0] is True


def test_independent_candidate_quotes_remain_valid_together():
    state = current_state(requires_quote=True, candidate_items={"a": "1", "b": "1"})
    observe(state, record(id="b", price=65), args={"id": "b"}, step=2)
    capture_quote(state, step=3)
    binding = capture_quote(state, step=4, lines=[{"id": "b", "sku": "", "quantity": 1}], response={"total": 65}, binding={"item_by_id": {"b": "1"}})
    assert set(state.candidate_views()["1"]["eligible"]) == {("a", ""), ("b", "")}
    assert state.engine.requirement_revision == state.cost_quotes[state.engine._line_scope([runtime.CartLine("a", "", 1, "1")])]["evidence"].requirement_revision


def coverage(state, ids, *, source=5):
    certified_coverage(state, ids, source=source)


@pytest.mark.parametrize("unavailable", ["stock", "budget"])
def test_rank_excludes_known_unpurchasable_offers_before_optimization(unavailable):
    state = fresh_state(candidate_items={"a": "1", "b": "1"}, criteria=[{"field": "strength", "direction": "max"}])
    observe(state, record(price=120 if unavailable == "budget" else 10, in_stock=unavailable != "stock", attributes={"color": "red", "strength": 10}))
    observe(state, record(id="b", price=20, attributes={"color": "red", "strength": 5}), args={"id": "b"}, step=2)
    coverage(state, ["a", "b"])
    assert buy(state, id="b")[0] is True


def test_equal_optimum_does_not_require_smallest_product_id():
    state = fresh_state(candidate_items={"a": "1", "b": "1"}, criteria=[{"field": "@price"}])
    observe(state, record(price=50))
    observe(state, record(id="b", price=50), args={"id": "b"}, step=2)
    coverage(state, ["a", "b"])
    assert buy(state, id="a")[0] is True
    assert buy(state, id="b")[0] is True


def test_variant_parent_is_not_a_comparison_alternative():
    state = fresh_state(criteria=[{"field": "@price"}], variant_bindings={"path": ["variants"], "sku_path": ["sku"], "attributes_path": ["attributes"], "price_path": ["price"], "stock_path": ["in_stock"]})
    observe(state, record(attributes={}, variants=[{"sku": "s1", "attributes": {"color": "red"}, "price": 50, "in_stock": True}]))
    coverage(state, ["a"])
    assert state.active_keys("1") == [("a", "s1")]
    assert buy(state, sku="s1")[0] is True


@pytest.mark.parametrize("reason", ["empty", "stock", "budget"])
def test_exhausted_infeasible_catalog_can_decline_without_purchase_only_approval(reason):
    state = fresh_state(procedures=[approval(applies_to="buy")])
    if reason != "empty":
        observe(state, record(price=120 if reason == "budget" else 60, in_stock=reason != "stock"))
    coverage(state, [] if reason == "empty" else ["a"])
    assert state.guard("Finish", {"mode": "decline"}, steps_left=12)[0] is True


def test_empty_new_search_does_not_override_an_already_verified_feasible_item():
    state = fresh_state()
    observe(state, record())
    coverage(state, [])
    assert state.guard("Finish", {"mode": "decline"}, steps_left=12)[0] is False


def test_cart_tool_mentioning_checkout_is_not_automatically_terminal():
    state = current_state()
    state.tools["SetCart"]["function"]["description"] = "Items in the cart are paid at checkout."
    assert state.guard("SetCart", {"id": "a", "quantity": 1}, steps_left=12)[0] is True


def test_initial_unresolved_rule_can_be_resolved_from_original_request():
    from test_mining_runtime import QUERY, TOOLS
    query = json.dumps({"request": QUERY, "rules": {"unit": {"field": "money_unit", "value": "credits", "action": "correct"}}})
    state = runtime.LivePlan(query, copy.deepcopy(TOOLS), "mixed_adaptive")
    state.apply(plan(money_unit=""), 0)
    state.apply({"requirements_complete": True, "money_unit": "credits", "rule_corrections": [{"field": "money_unit", "source_id": "query", "quote": "credits", "authority": {"source_id": "query", "path": ["rules", "unit"]}}]}, 1)
    assert state.plan["money_unit"] == "credits"
    assert not state.constraint_diagnostics


def test_grouped_price_requires_actual_record_format_and_literal_currency():
    state = fresh_state(budget=2000)
    state.apply({"requirements_complete": True, "record_bindings": {**plan()["record_bindings"], "number_format_path": ["format"]}}, 0)
    observe(state, record(price="1,299.00", format={"decimal_separator": ".", "group_separator": ","}))
    assert state.engine.candidates[("a", "")].price.amount == 1299
    assert buy(state)[0] is True


def test_reference_requirement_is_bound_to_observed_exact_product_field():
    state = fresh_state(candidate_items={"a": "1", "b": "reference"}, requirements=[requirement(value=None, reference=["b", ""], reference_field="color")])
    observe(state, record())
    observe(state, record(id="b"), args={"id": "b"}, step=2)
    state.apply({"requirements_complete": True, "requirements": [requirement(value=None, reference=["b", ""], reference_field="color")]}, 2)
    assert state.engine.requirements[0].reference == ("b", "")
    assert buy(state)[0] is True


def test_live_unit_conversion_only_uses_actual_observed_relations():
    state = fresh_state(requirements=[requirement(field="length", value=4, op="ge", unit="unit-b")])
    state.apply({"requirements_complete": True, "record_bindings": {**plan()["record_bindings"], "units_path": ["units"]}}, 0)
    observe(state, record(attributes={"length": 2}, units={"length": "unit-a"}, conversions=[{"unit": "unit-a", "dimension": "distance", "factor": 2}, {"unit": "unit-b", "dimension": "distance", "factor": 1}]))
    assert buy(state)[0] is False
    relations = [{"source_id": "1", "quote": "distance", "unit_path": ["conversions", index, "unit"], "dimension_path": ["conversions", index, "dimension"], "factor_path": ["conversions", index, "factor"]} for index in (0, 1)]
    state.apply({"requirements_complete": True, "unit_relations": relations}, 1)
    assert buy(state)[0] is True


def test_aged_observed_question_can_precede_repeated_optional_verification():
    state = fresh_state(family="single_precision")
    observe(state, record(attributes={"color": "red", "finish": "matte"}))
    candidate = {"id": "finish-question", "item": "1", "field": "finish", "tool_name": "AskShopper", "args": {"message": "placeholder"}, "message_path": ["message"]}
    state.apply({"requirements_complete": True, "clarification_candidates": [candidate]}, 1)
    state.apply({"requirements_complete": True, "clarification_candidates": [candidate], "work": [{"kind": "verify", "tool_name": "ReadItem", "args": {"id": "a"}}, {"kind": "refresh", "required": True, "tool_name": "ReadItem", "args": {"id": "a"}}]}, 4)
    ordered = state.engine.prioritize_work(state.work)
    assert [row["kind"] for row in ordered] == ["refresh", "question", "verify"]
