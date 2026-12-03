"""Actual-source membership/opening confirmations and terminal semantics."""
import copy

import pytest

from test_mining_runtime import TOOLS, approval, buy, observe, plan, record, requirement, runtime
from test_wesley_ledger import binding_authority, state_for


FAMILIES = ["single_precision", "multi_optimizer", "mixed_adaptive"]


def evidence_state(*, family="mixed_adaptive", procedures=False, limit=3):
    query = "Buy one red widget, spend at most 100 credits."
    if procedures:
        query += " Ask for approval before buying."
    query += f" Use at most {limit} questions."
    state = runtime.LivePlan(query, copy.deepcopy(TOOLS), family)
    state.apply(plan(item_intents=[{"item": "1", "kind": "widget", "source_id": "query", "quote": "widget"}], procedures=[approval()] if procedures else [], questions_limit=limit), 0)
    observe(state, record(title="Red widget", attributes={"color": "red", "finish": "matte"}))
    return state


def question(state, *, kind="membership", step=1, **changes):
    entry = {"kind": kind, "id": "a", "sku": "", "item": "1", "tool_name": "AskShopper", "args": {"message": "untrusted planner wording"}, "message_path": ["message"], **changes}
    state.apply({"requirements_complete": True, "evidence_questions": [entry]}, step)
    return next(task for task in state.work if task["kind"] == "question")


def answer(state, task, value="yes", *, step=2, args=None):
    observe(state, {"value": value}, name=task["tool_name"], args=task["args"] if args is None else args, step=step)


@pytest.mark.parametrize("family", FAMILIES)
def test_actual_yes_resolves_membership_without_a_product_kind_contract(family):
    state = evidence_state(family=family)
    evidence = state.decision_evidence()
    assert evidence.member(state, ("a", ""), "1") == "unresolved"
    assert buy(state)[0] is False
    task = question(state)
    text = task["args"]["message"]
    assert "widget" in text and "Red widget" in text
    assert "untrusted planner wording" not in text
    assert state.guard(task["tool_name"], task["args"], steps_left=12)[0] is True
    answer(state, task)
    state.apply({"requirements_complete": True}, 2)
    evidence = state.decision_evidence()
    assert evidence.member(state, ("a", ""), "1") == "member"
    assert evidence.confirmations[("a", "", "1")]["source_id"] == "2"
    assert state.sources["2"]["role"] == "shopper"
    assert state.questions_used == 1
    assert buy(state)[0] is True


def test_actual_no_excludes_only_the_answered_membership_and_cannot_repeat():
    state = evidence_state()
    task = question(state)
    answer(state, task, "no")
    state.apply({"requirements_complete": True, "evidence_questions": [{"kind": "membership", "id": "a", "item": "1", "tool_name": "AskShopper", "args": {"message": "again"}, "message_path": ["message"]}]}, 2)
    assert state.decision_evidence().member(state, ("a", ""), "1") == "nonmember"
    assert state.work == []
    assert buy(state)[0] is False
    assert state.guard(task["tool_name"], task["args"], steps_left=12)[0] is False


@pytest.mark.parametrize("value", ["yes", "no", "maybe"])
def test_actual_response_prevents_blind_identical_question_repeat(value):
    state = evidence_state()
    task = question(state)
    answer(state, task, value)
    state.apply({"requirements_complete": True}, 2)
    assert state.guard(task["tool_name"], task["args"], steps_left=12)[0] is False
    assert state.questions_used == 1


@pytest.mark.parametrize("value", ["maybe", "yes, probably", "not yes", "yes or no", 1, None, {"approved": True}])
def test_ambiguous_or_unrelated_reply_is_not_membership_confirmation(value):
    state = evidence_state()
    task = question(state)
    answer(state, task, value)
    state.apply({"requirements_complete": True}, 2)
    assert state.decision_evidence().member(state, ("a", ""), "1") == "unresolved"
    assert not state.decision_evidence().confirmations
    assert buy(state)[0] is False


def test_yes_to_a_different_actual_message_cannot_answer_the_question():
    state = evidence_state()
    task = question(state)
    answer(state, task, args={"message": "An unrelated question"})
    assert state.decision_evidence().member(state, ("a", ""), "1") == "unresolved"


def test_product_changed_before_answer_keeps_old_question_unresolved():
    state = evidence_state()
    task = question(state)
    observe(state, record(title="Widget carrying case", attributes={"color": "red", "finish": "matte"}), step=2)
    assert state.guard(task["tool_name"], task["args"], steps_left=12)[0] is False
    answer(state, task, step=3)
    state.apply({"requirements_complete": True}, 3)
    assert state.decision_evidence().member(state, ("a", ""), "1") == "unresolved"
    assert buy(state)[0] is False


def test_intent_changed_before_answer_keeps_old_question_unresolved():
    state = evidence_state()
    task = question(state)
    observe(state, {"value": "gadget", "replacement": {"item": "1", "kind": "gadget", "action": "replace"}}, name="AskShopper", args={"message": "Which requested kind replaces widget?"}, step=2)
    state.apply({"requirements_complete": True, "item_intents": [{"item": "1", "kind": "gadget", "source_id": "2", "quote": "gadget", "authority": {"source_id": "2", "path": ["replacement"]}}]}, 2)
    assert state.guard(task["tool_name"], task["args"], steps_left=12)[0] is False
    answer(state, task, step=3)
    state.apply({"requirements_complete": True}, 3)
    assert state.decision_evidence().intents["1"]["kind"] == "gadget"
    assert state.decision_evidence().member(state, ("a", ""), "1") == "unresolved"


@pytest.mark.parametrize("answer_before_change", [False, True])
def test_exact_sku_attribute_change_invalidates_membership_without_parent_change(answer_before_change):
    state = evidence_state()
    bindings = {"path": ["variants"], "sku_path": ["sku"], "attributes_path": ["attributes"], "price_path": ["price"], "stock_path": ["in_stock"]}
    state.apply({"requirements_complete": True, "variant_bindings": bindings}, 1)
    original = {"sku": "v1", "attributes": {"color": "red", "bundle": "full set"}, "price": 60, "in_stock": True}
    parent = record(title="Red widget", attributes={"color": "red", "finish": "matte"}, variants=[original])
    observe(state, parent, step=2)
    parent_attributes = copy.deepcopy(state.profile.products["a"].attributes)
    task = question(state, sku="v1", step=2)
    assert "SKU v1" in task["args"]["message"] and "full set" in task["args"]["message"]
    if answer_before_change:
        answer(state, task, step=3)
        assert state.decision_evidence().member(state, ("a", "v1"), "1") == "member"
    changed = copy.deepcopy(parent)
    changed["variants"][0]["attributes"]["bundle"] = "case only"
    observe(state, changed, step=4 if answer_before_change else 3)
    assert state.profile.products["a"].attributes == parent_attributes
    assert state.guard(task["tool_name"], task["args"], steps_left=12)[0] is False
    if not answer_before_change:
        answer(state, task, step=4)  # External stale-answer fixture bypasses guard.
    state.apply({"requirements_complete": True}, 4)
    assert state.decision_evidence().member(state, ("a", "v1"), "1") == "unresolved"
    assert buy(state, sku="v1")[0] is False


def test_membership_question_cannot_complete_a_purchase_approval():
    state = evidence_state(procedures=True)
    task = question(state)
    assert "procedure_id" not in state.role(task["tool_name"], task["args"])
    answer(state, task)
    state.apply({"requirements_complete": True, "completed_procedures": [{"identifier": "approval", "source_id": "2", "passed": True, "quote": "yes"}]}, 2)
    assert "approval" not in state.procedure_attempts
    assert "approval" not in state.engine.completed
    assert buy(state)[0] is False


def opening_question(state):
    statement = "The requested finish must be matte."
    state.sources["opening"] = {"role": "environment", "kind": "opening", "value": {"request": statement}}
    state.apply({"requirements_complete": True, "opening_claims": [{"id": "finish-claim", "item": "1", "source_id": "opening", "quote": statement, "status": "pending"}]}, 1)
    return question(state, kind="opening", claim_id="finish-claim"), statement


def test_actual_opening_confirmation_preserves_quote_and_creates_scoped_shopper_source():
    state = evidence_state(procedures=True)
    task, statement = opening_question(state)
    assert statement in task["args"]["message"]
    assert not state.grounded({"source_id": "opening", "quote": "matte"})
    answer(state, task)
    alias = "confirmed_opening:finish-claim"
    assert state.sources["opening"]["role"] == "environment"
    assert state.sources[alias]["role"] == "shopper"
    assert state.sources[alias]["value"]["confirmed_statement"] == statement
    assert state.sources[alias]["value"]["response_source_id"] == "2"
    assert state.grounded({"source_id": alias, "quote": "matte"}) is True
    assert state.decision_evidence().opening_claims == {}
    finish = requirement(id="finish-from-opening", field="finish", value="matte", source_id=alias, quote="matte")
    state.apply({"requirements_complete": True, "requirements": [finish], "completed_procedures": [{"identifier": "approval", "source_id": alias, "passed": True, "quote": "matte"}]}, 2)
    assert state.requirements["finish-from-opening"] == finish
    assert "approval" not in state.engine.completed
    assert "approval" not in state.procedure_attempts


def test_no_opening_confirmation_does_not_promote_environment_statement():
    state = evidence_state()
    task, _ = opening_question(state)
    answer(state, task, "no")
    assert state.decision_evidence().opening_claims == {}
    assert "confirmed_opening:finish-claim" not in state.sources
    assert "finish-from-opening" not in state.requirements


@pytest.mark.parametrize("value", ["yes", "no"])
def test_resolved_opening_question_cannot_be_sent_again(value):
    state = evidence_state()
    task, _ = opening_question(state)
    answer(state, task, value)
    state.apply({"requirements_complete": True}, 2)
    assert state.guard(task["tool_name"], task["args"], steps_left=12)[0] is False


@pytest.mark.parametrize("kind", ["membership", "opening"])
def test_last_reserved_approval_slot_cannot_be_consumed_by_evidence_question(kind):
    state = evidence_state(procedures=True, limit=1)
    task = question(state) if kind == "membership" else opening_question(state)[0]
    assert state.guard(task["tool_name"], task["args"], steps_left=12)[0] is False
    assert state.questions_used == 0
    assert not state.engine.completed


def semantic_state(family="mixed_adaptive", *, second=False, **product_changes):
    req = requirement(value="black", quote="black")
    state = state_for("Buy one item in black, spend at most 100 credits.", family, req)
    attrs = {"color": "Jet Black", **({"trimColor": "Jet Black"} if second else {})}
    if second:
        state.apply({"requirements_complete": True, "requirements": [requirement(id="trim", field="trimColor", value="black", quote="black")]}, 0)
    observe(state, record(attributes=attrs, **product_changes))
    return state, req


def resolve_equal(state, req):
    target = {**req, "actual_value": "Jet Black", "expected_value": "black", "relation": "equal"}
    authority = binding_authority(state, target, action="resolve")
    state.apply({"requirements_complete": True, "value_resolutions": [{"id": req["id"], "actual_value": "Jet Black", "expected_value": "black", "authority": authority}]}, 1)


@pytest.mark.parametrize("family", FAMILIES)
def test_sourced_equal_relation_reaches_terminal_only_for_the_correct_requirement(family):
    state, req = semantic_state(family)
    assert buy(state)[0] is False
    resolve_equal(state, req)
    assert state.compare_requirement(req, "Jet Black") is True
    assert buy(state)[0] is True


def test_equal_relation_does_not_transfer_to_another_observed_field():
    state, req = semantic_state(second=True)
    resolve_equal(state, req)
    assert state.compare_requirement(req, "Jet Black") is True
    assert state.compare_requirement(state.requirements["trim"], "Jet Black") is None
    assert buy(state)[0] is False


@pytest.mark.parametrize("changes", [{"in_stock": None}, {"in_stock": False}, {"price": None}, {"price": 120}])
def test_equal_relation_never_overrides_independent_stock_or_budget(changes):
    state, req = semantic_state(**changes)
    resolve_equal(state, req)
    assert state.compare_requirement(req, "Jet Black") is True
    assert buy(state)[0] is False
