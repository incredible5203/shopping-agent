"""Ledger remediation regressions using invented local evidence only."""
import copy

import pytest

from test_mining_runtime import QUERY, TOOLS, approval, buy, cart_observation, complete_approval, fresh_state, observe, plan, record, requirement, runtime


@pytest.fixture(params=["single_precision", "multi_optimizer", "mixed_adaptive"])
def family(request):
    return request.param


def state_for(query, family, req):
    state = runtime.LivePlan(query, copy.deepcopy(TOOLS), family)
    state.apply(plan(requirements=[req]), 0)
    return state


def binding_authority(state, target, *, action="bind", source="binding-contract"):
    row = {**target, "action": action, "intent_quote": state.intent_records[target["id"]]["quote"]}
    state.sources[source] = {"role": "contract", "value": {"binding": row}}
    return {"source_id": source, "path": ["binding"]}


@pytest.mark.parametrize("patch,path", [
    ({"money_unit": None}, "money_unit"),
    ({"budget": "100"}, "budget"),
    ({"expected_quantities": None}, "expected_quantities"),
    ({"voucher": {}}, "voucher"),
    ({"requirements": [requirement(op="contains")]}, "requirements[0].op"),
    ({"criteria": [{"field": "@price", "direction": "asc"}]}, "criteria[0].direction"),
])
def test_critical_errors_identify_repair_path_and_keep_semantics(patch, path):
    state = fresh_state()
    before = copy.deepcopy((state.requirements, state.protected_rules, state.engine.requirements, state.approval_floor))
    with pytest.raises(runtime.PlanValidationError) as error:
        state.apply(patch, 1)
    assert error.value.path == path
    assert error.value.reason and error.value.expected
    assert (state.requirements, state.protected_rules, state.engine.requirements, state.approval_floor) == before


def test_bad_advisory_records_do_not_discard_valid_critical_patch(family):
    state = fresh_state(family=family)
    observe(state, record())
    state.apply({"requirements_complete": True, "work": [{"args": []}, "bad"], "labels": [{"id": "a", "label": None}]}, 1)
    assert len(state.advisory_diagnostics) == 3
    assert state.engine.requirements_known
    assert buy(state)[0]


def test_initial_fields_stay_unbound_until_actually_opened(family):
    state = fresh_state(family=family)
    assert state.unbound_requirements == {"requested-color"}
    assert not state.engine.requirements_known
    observe(state, record())
    assert not state.unbound_requirements
    assert state.engine.requirements_known


def test_coinciding_value_cannot_rebind_red_handle_to_body(family):
    req = requirement(field="colour", quote="red handle")
    state = state_for("Buy one item with a red handle.", family, req)
    observe(state, record(attributes={"bodyColor": "red", "handleColor": "blue"}))
    state.apply({"requirements_complete": True, "binding_corrections": [{"id": req["id"], "field": "bodyColor"}]}, 1)
    assert state.requirements[req["id"]]["field"] == "colour"
    assert not state.engine.requirements_known


def test_structured_binding_preserves_intent_and_changes_once(family):
    req = requirement(field="colour")
    state = fresh_state(family=family, requirements=[req])
    observe(state, record())
    target = {**req, "field": "color"}
    authority = binding_authority(state, target)
    state.apply({"requirements_complete": True, "binding_corrections": [{"id": req["id"], "field": "color", "authority": authority}]}, 1)
    assert state.requirements[req["id"]]["field"] == "color"
    assert state.engine.requirements_known
    assert state.intent_records[req["id"]]["field"] == "colour"
    assert len(state.binding_history) == 1
    state.apply({"requirements_complete": True, "binding_corrections": [{"id": req["id"], "field": "color", "authority": authority}]}, 2)
    assert len(state.binding_history) == 1


@pytest.mark.parametrize("op,value,actual", [("ge", 100, 120), ("ne", "red", "blue"), ("one_of", ["red", "blue"], "red")])
def test_binding_does_not_require_threshold_or_all_alternatives_in_inventory(family, op, value, actual):
    req = requirement(field="guessed", op=op, value=value, quote="red")
    state = fresh_state(family=family, requirements=[req])
    observe(state, record(attributes={"observed": actual}))
    target = {**req, "field": "observed"}
    authority = binding_authority(state, target)
    state.apply({"requirements_complete": True, "binding_corrections": [{"id": req["id"], "field": "observed", "authority": authority}]}, 1)
    assert state.requirements[req["id"]]["field"] == "observed"
    assert state.engine.requirements_known


def test_runtime_authored_binding_question_accepts_its_fresh_confirmation(family):
    req = requirement(field="colour")
    state = fresh_state(family=family, requirements=[req])
    observe(state, record())
    state.apply({"requirements_complete": True, "binding_questions": [{"id": req["id"], "field": "color", "tool_name": "AskShopper", "args": {"message": "ignored"}, "message_path": ["message"]}]}, 1)
    action = next(work for work in state.work if work["kind"] == "question")
    assert '"red"' in action["args"]["message"] and '"color"' in action["args"]["message"]
    assert "procedure_id" not in state.role(action["tool_name"], action["args"])
    assert state.guard(action["tool_name"], action["args"], steps_left=12)[0]
    observe(state, "Yes", name=action["tool_name"], args=action["args"], step=2)
    assert not state.guard(action["tool_name"], action["args"], steps_left=12)[0]
    state.apply({"requirements_complete": True, "binding_corrections": [{"id": req["id"], "field": "color", "confirmation_source_id": "2"}]}, 2)
    assert state.requirements[req["id"]]["field"] == "color"
    assert state.engine.requirements_known


def test_rejected_actual_revision_survives_omitted_patch(family):
    state = fresh_state(family=family)
    observe(state, record())
    observe(state, {"value": "Actually blue"}, name="AskShopper", args={"message": "Anything else?"}, step=2)
    state.apply({"requirements_complete": True, "requirements": [requirement(value="blue", source_id="2", quote="blue")]}, 2)
    assert "requested-color" in state.pending_revisions
    state.apply({"requirements_complete": True}, 3)
    assert state.pending_revisions and not state.engine.requirements_known
    assert not buy(state)[0]


def test_incidental_substring_cannot_withdraw_age(family):
    req = requirement(field="age", op="ge", value=18, quote="age 18")
    state = state_for("Buy one item for age 18.", family, req)
    observe(state, record(attributes={"age": 8}))
    observe(state, {"value": "Thanks for your message"}, name="AskShopper", args={"message": "Anything else?"}, step=2)
    permission = {"id": req["id"], "item": "1", "field": "age", "action": "withdraw", "source_id": "2", "quote": "message"}
    state.apply({"requirements_complete": True, "drops": [permission], "requirement_updates": [permission]}, 2)
    assert req["id"] in state.requirements
    assert req["id"] in state.pending_revisions
    assert not buy(state)[0]


def test_scoped_exact_field_answer_resolves_pending_without_weakening(family):
    state = fresh_state(family=family)
    observe(state, record(attributes={"color": "blue"}))
    observe(state, {"value": "Actually blue"}, name="AskShopper", args={"message": "Anything else?"}, step=2)
    state.apply({"requirements_complete": True, "requirements": [requirement(value="blue", source_id="2", quote="blue")], "clarification_candidates": [{"id": "confirm-color", "item": "1", "field": "color", "tool_name": "AskShopper", "args": {"message": "placeholder"}, "message_path": ["message"]}]}, 2)
    action = next(work for work in state.work if work["kind"] == "question")
    observe(state, {"value": "blue"}, name="AskShopper", args=action["args"], step=3)
    state.apply({"requirements_complete": True, "requirements": [requirement(value="blue", source_id="3", quote="blue")]}, 3)
    assert not state.pending_revisions
    assert state.requirements["requested-color"]["value"] == "blue"
    assert buy(state)[0]


@pytest.mark.parametrize("field,value", [("budget", 100.0), ("money_unit", "Credits"), ("criteria", [{"field": "@price", "direction": "min", "order": []}])])
def test_canonical_rule_restatement_does_not_invalidate(family, field, value):
    state = fresh_state(family=family, **({"criteria": [{"field": "@price"}]} if field == "criteria" else {}))
    observe(state, record())
    before = (state.approval_floor, state.engine.requirement_revision)
    state.apply({"requirements_complete": True, field: value}, 2)
    assert not state.constraint_diagnostics
    assert (state.approval_floor, state.engine.requirement_revision) == before


@pytest.mark.parametrize("change", ["requirement_quote", "procedure_quote", "new_same_value_source"])
def test_cosmetic_resend_preserves_same_patch_approval(family, change):
    state = fresh_state(family=family, procedures=[approval(applies_to="buy")])
    observe(state, record())
    cart_observation(state)
    state.apply({"requirements_complete": True, "procedure_actions": [{"identifier": "approval", "tool_name": "AskShopper", "args": {"message": "May I buy this exact cart?"}}]}, 2)
    observe(state, {"approved": True, "value": "Yes the red one"}, name="AskShopper", args={"message": "May I buy this exact cart?"}, step=3)
    patch = {"requirements_complete": True, "completed_procedures": [{"identifier": "approval", "source_id": "3", "path": ["approved"]}]}
    if change == "requirement_quote":
        patch["requirements"] = [requirement(quote="one red item")]
    elif change == "procedure_quote":
        patch["procedures"] = [approval(applies_to="buy", quote="approval before buying")]
    else:
        patch["requirements"] = [requirement(source_id="3", quote="red")]
    state.apply(patch, 3)
    assert "approval" in state.engine.completed
    assert buy(state)[0]


@pytest.mark.parametrize("fields", [None, "color", "@seller", ["color", None]])
def test_invalid_actual_change_quarantines_and_latches_until_repaired(family, fields):
    state = fresh_state(family=family, same_seller=True)
    observe(state, record())
    observe(state, {"notice": "color changed"}, name="FindItems", args={"query": "status"}, step=2)
    with pytest.raises(runtime.PlanValidationError, match="changes\\[0\\].fields"):
        state.apply({"requirements_complete": True, "changes": [{"source_id": "2", "quote": "changed", "keys": [["a", ""]], "fields": fields}]}, 2)
    assert "2" in state.pending_change_sources
    state.apply({"requirements_complete": True}, 3)
    assert not state.engine.requirements_known and not buy(state)[0]
    state.apply({"requirements_complete": True, "changes": [{"source_id": "2", "quote": "changed", "keys": [["a", ""]], "fields": ["color"]}]}, 3)
    assert not state.pending_change_sources
    assert not buy(state)[0]
    observe(state, record(), step=4)
    assert buy(state)[0]


def test_title_and_description_labels_use_profile_evidence_api(family):
    state = fresh_state(family=family)
    observe(state, record(description="Observed details"))
    state.apply({"requirements_complete": True, "labels": [{"id": "a", "label": "observed nature", "evidence_fields": ["@title", "@description"]}]}, 1)
    product = state.profile.products["a"]
    assert product.profile_label == "observed nature"
    assert product.profile_evidence_fields == ("@title", "@description")


def test_semantic_overlap_preserves_external_unknown_and_independent_failure(family):
    req = requirement(value="black", op="ne", quote="black")
    state = state_for("Buy one item, not black.", family, req)
    observe(state, record(attributes={"color": "Jet Black"}))
    base = runtime.Assessment("unknown", unknown=("stock: a", "cost evidence: a"))
    assessed = state.semantic_assessment(("a", ""), "1", base)
    assert assessed.status == "unknown"
    assert set(assessed.unknown) >= {"stock: a", "cost evidence: a", "color"}
    failed = state.semantic_assessment(("a", ""), "1", runtime.Assessment("fail", failures=("budget",)))
    assert failed.status == "fail" and "budget" in failed.failures


def test_exact_inventory_value_does_not_establish_natural_language_mode(family):
    req = requirement(value="black", op="ne", quote="black")
    state = state_for("Buy one item, not black.", family, req)
    observe(state, record(attributes={"color": "Jet Black"}))
    observe(state, record(id="b", attributes={"color": "black"}), args={"id": "b"}, step=2)
    assert state.compare_requirement(req, "Jet Black") is None


def test_absent_identifier_can_be_authoritatively_exact_and_case_sensitive(family):
    req = requirement(field="catalogCode", value="AB12", op="ne", quote="AB12")
    state = state_for("Buy one item except exact identifier AB12.", family, req)
    observe(state, record(attributes={"catalogCode": "AB12 Pro"}))
    literal = {**req, "matching": "exact", "normalization": "identity"}
    state.sources["code-contract"] = {"role": "contract", "value": literal}
    authorized = {**req, "authority": {"source_id": "code-contract", "path": []}}
    assert state.compare_requirement(authorized, "AB12 Pro") is True
    assert state.compare_requirement(authorized, "ab12") is True
    assert state.compare_requirement(authorized, "AB12") is False


def test_one_of_proven_match_overrides_another_unresolved_member(family):
    req = requirement(value=["red", "black"], op="one_of", quote="red")
    state = fresh_state(family=family, requirements=[req])
    observe(state, record())
    assert state.compare_requirement(req, "red") is True
    assert state.compare_requirement(req, "Jet Black") is None


@pytest.mark.parametrize("stock", [True, None])
def test_authoritative_semantic_relation_reaches_final_cart_but_preserves_stock(family, stock):
    req = requirement(value="black", quote="black")
    state = state_for("Buy one item in black.", family, req)
    observe(state, record(attributes={"color": "Jet Black"}, in_stock=stock))
    assert state.compare_requirement(req, "Jet Black") is None
    assert not buy(state)[0]
    relation = {**req, "actual_value": "Jet Black", "expected_value": "black", "relation": "equal"}
    state.sources["semantic-contract"] = {"role": "contract", "value": {"relation": relation}}
    resolution = {"id": req["id"], "actual_value": "Jet Black", "expected_value": "black", "authority": {"source_id": "semantic-contract", "path": ["relation"]}}
    state.apply({"requirements_complete": True, "value_resolutions": [resolution]}, 2)
    assert state.compare_requirement(req, "Jet Black") is True
    assert buy(state)[0] is (stock is True)
    before = (state.approval_floor, state.engine.requirement_revision)
    state.apply({"requirements_complete": True, "value_resolutions": [resolution]}, 3)
    assert (state.approval_floor, state.engine.requirement_revision) == before


def test_stale_resolution_cannot_disable_overlap_protection_after_intent_change(family):
    req = requirement(value="black", quote="black", op="one_of")
    req["value"] = ["black", "white"]
    state = state_for("Buy one item in black or white.", family, req)
    observe(state, record(attributes={"color": "Jet Black"}))
    stale = {**req, "value": ["black"]}
    key = runtime._stable((req["id"], "Jet Black", "black"))
    state.value_resolutions[key] = {"decision": state.requirement_decision(stale), "relation": "different", "source_id": "old"}
    assert state.compare_requirement(req, "Jet Black") is None


def test_old_authority_cannot_authorize_an_unrelated_fresh_reply(family):
    state = fresh_state(family=family)
    observe(state, record())
    authorized = {**requirement(value="blue"), "action": "replace", "intent_quote": "red"}
    observe(state, {"revision": authorized}, name="AskShopper", args={"message": "Any changes?"}, step=2)
    observe(state, {"value": "The seller mentioned blue; keep the request."}, name="AskShopper", args={"message": "Any other news?"}, step=3)
    permission = {"id": "requested-color", "source_id": "3", "quote": "blue", "authority": {"source_id": "2", "path": ["revision"]}}
    state.apply({"requirements_complete": True, "requirements": [requirement(value="blue", source_id="3", quote="blue")], "requirement_updates": [permission]}, 3)
    assert state.requirements["requested-color"]["value"] == "red"
    assert state.pending_revisions


def test_a_negated_field_answer_does_not_authorize_the_mentioned_value(family):
    state = fresh_state(family=family)
    observe(state, record())
    state.apply({"requirements_complete": True, "clarification_candidates": [{"id": "color-check", "item": "1", "field": "color", "tool_name": "AskShopper", "args": {"message": "placeholder"}, "message_path": ["message"]}]}, 1)
    action = next(work for work in state.work if work["kind"] == "question")
    observe(state, {"value": "not blue"}, name="AskShopper", args=action["args"], step=2)
    state.apply({"requirements_complete": True, "requirements": [requirement(value="blue", source_id="2", quote="blue")]}, 2)
    assert state.requirements["requested-color"]["value"] == "red"
    assert state.pending_revisions


def test_quoted_number_does_not_authorize_budget_change_and_omission_cannot_revive(family):
    state = fresh_state(family=family)
    observe(state, record())
    observe(state, {"value": "The catalog model is 300, keep the request."}, name="AskShopper", args={"message": "Any news?"}, step=2)
    state.apply({"requirements_complete": True, "budget": 300, "rule_updates": [{"field": "budget", "source_id": "2", "quote": "300"}]}, 2)
    assert state.plan["budget"] == 100
    assert state.pending_rule_revisions["budget"]["source_id"] == "2"
    state.apply({"requirements_complete": True}, 3)
    assert state.pending_rule_revisions and not state.engine.requirements_known
    assert not buy(state)[0]


def test_rule_replace_requires_same_source_typed_action(family):
    state = fresh_state(family=family)
    observe(state, {"rule": {"field": "budget", "value": 150, "action": "correct"}}, name="AskShopper", args={"message": "Change budget?"}, step=1)
    authority = {"source_id": "1", "path": ["rule"]}
    state.apply({"requirements_complete": True, "budget": 150, "rule_updates": [{"field": "budget", "source_id": "1", "quote": "150", "authority": authority}]}, 1)
    assert state.plan["budget"] == 100
    assert state.pending_rule_revisions


def test_initial_rule_correction_keeps_contract_provenance(family):
    state = fresh_state(family=family, money_unit="")
    state.sources["request-contract"] = {"role": "contract", "value": {"field": "money_unit", "value": "credits", "action": "correct"}}
    proof = {"field": "money_unit", "source_id": "request-contract", "quote": "credits", "authority": {"source_id": "request-contract", "path": []}}
    state.apply({"requirements_complete": True, "money_unit": "credits", "rule_corrections": [proof]}, 1)
    assert state.plan["money_unit"] == "credits"
    assert state.protected_rule_evidence["money_unit"] == proof


def test_query_correction_cannot_restore_an_old_rule_after_actual_replacement(family):
    import json
    query = json.dumps({"request": QUERY, "original_budget": {"field": "budget", "value": 100, "action": "correct"}})
    state = runtime.LivePlan(query, copy.deepcopy(TOOLS), family)
    state.apply(plan(), 0)
    observe(state, {"rule": {"field": "budget", "value": 150, "action": "replace"}}, name="AskShopper", args={"message": "Change budget?"}, step=1)
    proof = {"field": "budget", "source_id": "1", "quote": "150", "authority": {"source_id": "1", "path": ["rule"]}}
    state.apply({"requirements_complete": True, "budget": 150, "rule_updates": [proof]}, 1)
    assert state.plan["budget"] == 150
    old = {"field": "budget", "source_id": "query", "quote": "100", "authority": {"source_id": "query", "path": ["original_budget"]}}
    state.apply({"requirements_complete": True, "budget": 100, "rule_corrections": [old]}, 2)
    assert state.plan["budget"] == 150


def test_fresh_explicit_same_value_rule_confirmation_resolves_pending(family):
    state = fresh_state(family=family)
    observe(state, record())
    observe(state, {"value": "Perhaps 50"}, name="AskShopper", args={"message": "Any changes?"}, step=2)
    state.apply({"requirements_complete": True, "budget": 50, "rule_updates": [{"field": "budget", "source_id": "2", "quote": "50"}]}, 2)
    assert state.pending_rule_revisions
    observe(state, {"rule": {"field": "budget", "value": 100, "action": "replace"}}, name="AskShopper", args={"message": "Confirm budget?"}, step=3)
    proof = {"field": "budget", "source_id": "3", "quote": "100", "authority": {"source_id": "3", "path": ["rule"]}}
    state.apply({"requirements_complete": True, "budget": 100, "rule_updates": [proof]}, 3)
    assert not state.pending_rule_revisions
    assert state.engine.requirements_known
    assert buy(state)[0]
