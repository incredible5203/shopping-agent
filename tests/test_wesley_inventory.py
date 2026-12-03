"""Synthetic, contract-scoped inventory and objective integration regressions."""

import copy
import sys
from pathlib import Path

import pytest


WORKSPACE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(WORKSPACE / "public" / "oro"))
sys.path.insert(0, str(WORKSPACE / "private" / "oro"))

import mining_runtime as runtime


def tool(name, description, properties=None):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {"type": "object", "properties": properties or {}}, "evidence_contract": {"certificate_paths": [["scope"], ["membership"]]}}}


TOOLS = [
    tool("ReadItem", "Read a product's complete attributes.", {"id": {"type": "string"}}),
    tool("FindItems", "Search products.", {"query": {"type": "string"}}),
    tool("Finish", "Finish the episode by buying or declining.", {"mode": {"type": "string"}, "id": {"type": "string"}, "quantity": {"type": "integer"}}),
]
ROLES = [
    {"tool": "ReadItem", "role": "detail"},
    {"tool": "FindItems", "role": "search"},
    {"tool": "Finish", "role": "buy", "when_args": {"mode": "buy"}, "id_path": ["id"], "quantity_path": ["quantity"]},
    {"tool": "Finish", "role": "decline", "when_args": {"mode": "decline"}},
]
QUERY = "Buy the cheapest red widget, spend at most 200 credits."


def fresh(*, query=QUERY, intent=True, objective="unit_price", **changes):
    state = runtime.LivePlan(query, copy.deepcopy(TOOLS), "multi_optimizer")
    patch = {"requirements_complete": True, "requirements": [{"id": "color", "item": "1", "field": "color", "op": "eq", "value": "red", "source_id": "query", "quote": "red"}], "expected_quantities": {"1": 1}, "budget": 200, "money_unit": "credits", "criteria": [{"field": "@price", "direction": "min"}], "pareto": False, "same_seller": False, "candidate_items": {}, "roles": copy.deepcopy(ROLES), "record_bindings": {"price_path": ["price"], "stock_path": ["in_stock"], "seller_path": ["seller"], "price_unit": "credits"}}
    if intent:
        patch["item_intents"] = [{"item": "1", "kind": "widget", "source_id": "query", "quote": "widget"}]
    if objective:
        patch["objective"] = {"kind": objective, "scope": "item", "source_id": "query", "quote": "cheapest"}
    patch.update(changes)
    state.apply(patch, 0)
    return state


def observe(state, value, *, name="ReadItem", args=None, step=1):
    args = {"id": value["id"]} if args is None else args
    state.observe(value, name, args, step, state.role(name, args), state.catalog)


def record(identifier="a", price=90, *, category="Widgets", color="red", seller="one", role=None):
    return {"id": identifier, "title": "Red widget" if category == "Widgets" else "Red widget carrying case", "category": category, "attributes": {"color": color, **({"role": role} if role is not None else {})}, "price": price, "in_stock": True, "seller": seller, "membership": {"kind": "widget", "field": "@category", "member_values": ["Widgets"], "nonmember_values": ["Cases"]}}


def membership(identifier, step, *, item="1"):
    return {"id": identifier, "item": item, "source_id": str(step), "quote": "membership", "authority": {"source_id": str(step), "path": ["membership"]}}


def search(state, rows, *, step=1, kind="widget", query="widgets", guarantee=True, **scope):
    args = {"query": query}
    value = {"items": rows, "total": len(rows), "has_more": False}
    if guarantee:
        value["scope"] = {"kind": kind, "complete_scope": True, "tool": "FindItems", "args": args, **scope}
    observe(state, value, name="FindItems", args=args, step=step)
    return {"item": "1", "source_id": str(step), "quote": "total", "authority": {"source_id": str(step), "path": ["scope"]}, "total_path": ["total"], "has_more_path": ["has_more"], "seen_ids": [row["id"] for row in rows]}


def compile_observations(state, proof, members=(), *, step=3):
    state.apply({"requirements_complete": True, "roles": copy.deepcopy(ROLES), "coverage_complete": True, "coverage_evidence": proof, "decline_evidence": proof, "membership_evidence": list(members)}, step)


def buy(state, identifier="a"):
    return state.guard("Finish", {"mode": "buy", "id": identifier, "quantity": 1}, steps_left=12)


def test_missing_item_intent_cannot_authorize_a_purchase():
    state = fresh(intent=False, objective=None, criteria=[])
    observe(state, record())
    compile_observations(state, None)
    assert not buy(state)[0]


def test_invented_routing_cannot_hide_a_disputed_case_then_supported_exclusion_works():
    state = fresh()
    proof = search(state, [{"id": "a", "title": "Widget"}, {"id": "c", "title": "Carrying case"}])
    observe(state, record(), step=2)
    observe(state, record("c", 5, category="Cases"), step=3)
    compile_observations(state, proof, [membership("a", 2)])
    state.apply({"requirements_complete": True, "roles": ROLES, "candidate_items": {"a": "1", "c": "invented"}}, 3)
    assert not buy(state)[0]
    assert not buy(state, "c")[0]
    compile_observations(state, proof, [membership("c", 3)])
    assert state.decision_evidence().member(state, ("c", ""), "1") == "nonmember"
    assert buy(state)[0]
    assert not buy(state, "c")[0]


def test_arbitrary_product_json_is_not_an_authority_certificate():
    state = fresh(objective=None, criteria=[])
    state.tools["ReadItem"]["function"].pop("evidence_contract")
    observe(state, record())
    compile_observations(state, None, [membership("a", 1)])
    assert state.decision_evidence().member(state, ("a", ""), "1") == "unresolved"
    assert not buy(state)[0]


def test_unopened_hits_survive_a_narrower_empty_decline_proof():
    state = fresh()
    search(state, [{"id": "a", "title": "Widget"}], step=1)
    proof = search(state, [], step=2, query="widget with unrequested trim")
    compile_observations(state, proof, step=2)
    assert not state.guard("Finish", {"mode": "decline"}, steps_left=12)[0]
    assert state.decision_evidence().pending_ids(state, "1") == ["a"]


def test_unopened_competitor_prevents_unsupported_optimum():
    state = fresh()
    proof = search(state, [{"id": "a", "title": "Widget"}, {"id": "b", "title": "Widget"}])
    observe(state, record(), step=2)
    compile_observations(state, proof, [membership("a", 2)], step=2)
    assert not buy(state)[0]


def test_closed_scope_fully_opened_hard_failures_can_decline():
    state = fresh()
    proof = search(state, [{"id": "a", "title": "Widget"}, {"id": "b", "title": "Widget"}])
    observe(state, record(color="blue"), step=2)
    observe(state, record("b", color="blue"), step=3)
    compile_observations(state, proof, [membership("a", 2), membership("b", 3)])
    assert state.guard("Finish", {"mode": "decline"}, steps_left=17)[0]


def test_count_flags_without_a_contract_scope_cannot_prove_coverage():
    state = fresh()
    proof = search(state, [{"id": "a", "title": "Widget"}], guarantee=False)
    observe(state, record(), step=2)
    compile_observations(state, proof, [membership("a", 2)], step=2)
    assert not state.coverage_proven(proof)
    assert not buy(state)[0]


def excluded_rows(state, rows, *, all_variants=True):
    proof = search(state, rows, authoritative_exclusions=True, all_variants_excluded=all_variants, fields=["color"])
    entries = [{"id": row["id"], "item": "1", "source_id": "1", "quote": str(row["attributes"]["color"]), "authority": {"source_id": "1", "path": ["scope"]}, "path": ["items", index], "id_path": ["id"], "field": "color", "field_path": ["attributes", "color"]} for index, row in enumerate(rows)]
    state.apply({"requirements_complete": True, "roles": ROLES, "coverage_complete": True, "decline_evidence": proof, "search_exclusions": entries}, 1)
    return proof


def test_authoritative_current_row_negatives_allow_decline_without_opening():
    state = fresh()
    excluded_rows(state, [record("a", color="blue"), record("b", color="blue")])
    assert not state.profile.opened
    assert not state.decision_evidence().pending_ids(state, "1")
    assert state.guard("Finish", {"mode": "decline"}, steps_left=19)[0]


def test_parent_negative_without_all_variant_guarantee_does_not_exclude_inventory():
    state = fresh()
    excluded_rows(state, [record("a", color="blue")], all_variants=False)
    assert state.decision_evidence().pending_ids(state, "1") == ["a"]
    assert not state.guard("Finish", {"mode": "decline"}, steps_left=19)[0]


def test_fresh_opened_evidence_supersedes_an_old_row_exclusion():
    state = fresh()
    proof = excluded_rows(state, [record("a", color="blue")])
    observe(state, record("a", color="red"), step=2)
    compile_observations(state, proof, [membership("a", 2)], step=2)
    assert not state.decision_evidence().hard_excluded(state, ("a", ""), "1")
    assert not state.guard("Finish", {"mode": "decline"}, steps_left=18)[0]


def test_search_row_cannot_turn_unresolved_category_meaning_into_hard_failure():
    requirement = {"id": "color", "item": "1", "field": "color", "op": "eq", "value": "black", "source_id": "query", "quote": "black"}
    state = fresh(query="Buy the cheapest black widget within 200 credits.", requirements=[requirement])
    excluded_rows(state, [record("a", color="Jet Black")])
    assert not state.decision_evidence().hard_excluded(state, ("a", ""), "1")
    assert not state.guard("Finish", {"mode": "decline"}, steps_left=19)[0]


def payable_exclusions(*, lower=201, certificate=None, voucher=None):
    state = fresh(**({"voucher": voucher} if voucher is not None else {}))
    scope = {"authoritative_exclusions": True, "all_variants_excluded": True, "fields": ["@payable_total"], "payable_lower_bounds": True, "discounts_included": True, "basket_coupling_included": True, "quantity": 1, "unit": "credits"}
    scope.update(certificate or {})
    rows = [{"id": "a", "title": "Widget A", "minimum_payable": lower}, {"id": "b", "title": "Widget B", "minimum_payable": 250}]
    proof = search(state, rows, **scope)
    entries = [{"id": row["id"], "item": "1", "source_id": "1", "quote": "minimum_payable", "authority": {"source_id": "1", "path": ["scope"]}, "path": ["items", index], "id_path": ["id"], "field": "@payable_total", "field_path": ["minimum_payable"]} for index, row in enumerate(rows)]
    state.apply({"requirements_complete": True, "roles": ROLES, "coverage_complete": True, "decline_evidence": proof, "search_exclusions": entries}, 1)
    return state, proof


def test_complete_payable_lower_bounds_prove_no_fit_without_opening():
    state, proof = payable_exclusions()
    assert not state.profile.opened
    assert state.coverage_proven(proof)
    assert state.decision_evidence().hard_excluded(state, ("a", ""), "1")
    assert state.guard("Finish", {"mode": "decline"}, steps_left=19)[0]


@pytest.mark.parametrize("lower", [200, 199, 0, -1, True, "NaN", "Infinity"])
def test_payable_bound_must_strictly_exceed_the_actual_budget(lower):
    state, _ = payable_exclusions(lower=lower)
    assert not state.decision_evidence().hard_excluded(state, ("a", ""), "1")
    assert not state.guard("Finish", {"mode": "decline"}, steps_left=19)[0]


@pytest.mark.parametrize("flag", ["authoritative_exclusions", "all_variants_excluded", "payable_lower_bounds", "discounts_included", "basket_coupling_included"])
def test_missing_payable_bound_guarantee_does_not_authorize_decline(flag):
    state, _ = payable_exclusions()
    state.sources["1"]["value"]["scope"].pop(flag)
    assert not state.decision_evidence().hard_excluded(state, ("a", ""), "1")
    assert not state.guard("Finish", {"mode": "decline"}, steps_left=19)[0]


@pytest.mark.parametrize("fields", [None, "@payable_total", {"@payable_total": True}, True, [None], ["@payable_total", None]])
def test_malformed_authority_field_shapes_remain_unresolved(fields):
    state, _ = payable_exclusions(certificate={"fields": fields})
    assert not state.decision_evidence().hard_excluded(state, ("a", ""), "1")
    assert not state.guard("Finish", {"mode": "decline"}, steps_left=19)[0]


@pytest.mark.parametrize("quantity", [True, 1.0, 2, "1", None])
def test_payable_bound_requires_the_exact_integer_quantity(quantity):
    state, _ = payable_exclusions(certificate={"quantity": quantity})
    assert not state.decision_evidence().hard_excluded(state, ("a", ""), "1")
    assert not state.guard("Finish", {"mode": "decline"}, steps_left=19)[0]


@pytest.mark.parametrize("unit", ["different credits", "$", "", None])
def test_payable_bound_requires_a_comparable_literal_money_unit(unit):
    state, _ = payable_exclusions(certificate={"unit": unit})
    assert not state.decision_evidence().hard_excluded(state, ("a", ""), "1")
    assert not state.guard("Finish", {"mode": "decline"}, steps_left=19)[0]


def test_typed_payable_bound_cannot_override_a_conflicting_certificate_unit():
    state, _ = payable_exclusions(lower={"amount": 201, "unit": "credits"}, certificate={"unit": "other credits"})
    assert not state.decision_evidence().hard_excluded(state, ("a", ""), "1")
    assert not state.guard("Finish", {"mode": "decline"}, steps_left=19)[0]


def test_payable_bound_without_discount_guarantee_cannot_ignore_a_voucher():
    voucher = {"kind": "fixed", "discount": 50, "threshold": 0, "unit": "credits"}
    state, _ = payable_exclusions(certificate={"discounts_included": False}, voucher=voucher)
    assert not state.decision_evidence().hard_excluded(state, ("a", ""), "1")
    assert not state.guard("Finish", {"mode": "decline"}, steps_left=19)[0]


def test_newer_affordable_offer_invalidates_the_old_payable_exclusion():
    state, proof = payable_exclusions()
    observe(state, record("a", price=90), step=2)
    compile_observations(state, proof, [membership("a", 2)], step=2)
    assert not state.decision_evidence().hard_excluded(state, ("a", ""), "1")
    assert not state.guard("Finish", {"mode": "decline"}, steps_left=18)[0]


@pytest.mark.parametrize("observed_unit,excluded", [("cm", True), ("other dimension", False), ("", False)])
def test_numeric_row_exclusions_use_the_authoritative_field_unit(observed_unit, excluded):
    requirement = {"id": "length", "item": "1", "field": "length", "op": "ge", "value": 100, "unit": "cm", "source_id": "query", "quote": "at least 100 cm"}
    state = fresh(query="Buy the cheapest widget at least 100 cm within 200 credits.", requirements=[requirement])
    rows = [{"id": "a", "title": "Widget", "length": 50}]
    proof = search(state, rows, authoritative_exclusions=True, all_variants_excluded=True, fields=["length"], field_units={"length": observed_unit})
    entry = {"id": "a", "item": "1", "source_id": "1", "quote": "length", "authority": {"source_id": "1", "path": ["scope"]}, "path": ["items", 0], "id_path": ["id"], "field": "length", "field_path": ["length"]}
    state.apply({"requirements_complete": True, "roles": ROLES, "coverage_complete": True, "decline_evidence": proof, "search_exclusions": [entry]}, 1)
    assert state.decision_evidence().hard_excluded(state, ("a", ""), "1") is excluded
    assert state.guard("Finish", {"mode": "decline"}, steps_left=19)[0] is excluded


def bind_total(state, lines, amount):
    evidence = state.engine.cost_evidence(lines, final_total=amount, unit="credits", source_id="fixture-quote")
    state.cost_quotes[state.engine._line_scope(lines)] = {"evidence": evidence, "step": state.current_step, "validity": None, "signature": str(amount)}


def test_payable_objective_chooses_final_total_instead_of_unit_price():
    state = fresh(query="Buy the cheapest final total red widget within 200 credits.", objective="payable_total")
    proof = search(state, [{"id": "a", "title": "Widget"}, {"id": "b", "title": "Widget"}])
    observe(state, record(price=90), step=2)
    observe(state, record("b", 95), step=3)
    compile_observations(state, proof, [membership("a", 2), membership("b", 3)])
    state.cost_required = True
    bind_total(state, [runtime.CartLine("a")], 110)
    bind_total(state, [runtime.CartLine("b")], 95)
    assert not buy(state, "a")[0]
    assert buy(state, "b")[0]


def test_joint_search_rejects_locally_optimal_120_when_80_is_feasible():
    query = "Buy one item for role A and one item for role B, cheapest final total from one seller within 200 credits."
    requirements = [{"id": "role-" + item, "item": item, "field": "role", "value": role, "source_id": "query", "quote": "role " + role} for item, role in [("1", "A"), ("2", "B")]]
    intents = [{"item": item, "kind": "item", "generic": True, "source_id": "query", "quote": "item"} for item in ("1", "2")]
    state = fresh(query=query, item_intents=intents, requirements=requirements, expected_quantities={"1": 1, "2": 1}, candidate_items={"x1": "1", "x2": "2", "y1": "1", "y2": "2"}, same_seller=True, objective=None)
    state.apply({"requirements_complete": True, "roles": ROLES, "objective": {"kind": "payable_total", "scope": "basket", "source_id": "query", "quote": "cheapest final total"}}, 0)
    rows = [record(identifier, price, seller=seller, role=role) for identifier, price, seller, role in [("x1", 60, "X", "A"), ("x2", 60, "X", "B"), ("y1", 40, "Y", "A"), ("y2", 40, "Y", "B")]]
    proof = search(state, [{"id": row["id"], "title": row["title"]} for row in rows], kind="item")
    for step, row in enumerate(rows, 2):
        observe(state, row, step=step)
    compile_observations(state, proof, step=5)
    costly = [runtime.CartLine("x1", item="1"), runtime.CartLine("x2", item="2")]
    cheaper = [runtime.CartLine("y1", item="1"), runtime.CartLine("y2", item="2")]
    evidence = state.decision_evidence()
    assert not evidence.basket_optimum(state, costly, evidence.objective)[0]
    assert evidence.basket_optimum(state, cheaper, evidence.objective)[0]


def prefix_fixture(**certificate_changes):
    state = fresh()
    rows = [{"id": "a" if index == 0 else "p" + str(index), "title": "Widget", "price": 90 + index} for index in range(25)]
    proof = search(state, rows, authoritative_price_bounds=True, all_variants_bound=True, order={"field": "@price", "direction": "min", "unit": "credits", "quantity": 1}, valid_through_step=20, **certificate_changes)
    proof.update({"rows_path": ["items"], "row_id_path": ["id"], "row_price_path": ["price"]})
    observe(state, record(), step=2)
    compile_observations(state, proof, [membership("a", 2)], step=2)
    return state, proof


def test_contract_supported_25_row_bound_needs_only_one_open():
    state, proof = prefix_fixture()
    assert len(state.profile.opened) == 1
    assert not state.decision_evidence().pending_ids(state, "1", selected=runtime.CartLine("a"), proof=proof)
    assert buy(state)[0]


@pytest.mark.parametrize("missing", ["all_variants_bound", "authoritative_price_bounds"])
def test_missing_bound_guarantee_does_not_hide_unopened_variants(missing):
    state, proof = prefix_fixture()
    state.sources["1"]["value"]["scope"].pop(missing)
    assert not buy(state)[0]


def test_expired_price_bound_does_not_clear_pending_inventory():
    state, proof = prefix_fixture()
    state.current_step = 20
    assert not buy(state)[0]


@pytest.mark.parametrize("quantity", [True, 2])
def test_bound_quantity_must_match_exactly_without_boolean_coercion(quantity):
    state, proof = prefix_fixture()
    state.sources["1"]["value"]["scope"]["order"]["quantity"] = quantity
    assert not buy(state)[0]


def test_bound_units_must_be_comparable_to_the_selected_objective():
    state, proof = prefix_fixture()
    state.sources["1"]["value"]["scope"]["order"]["unit"] = "different credits"
    assert not buy(state)[0]


def test_unit_price_order_does_not_prove_a_payable_total_objective():
    state, proof = prefix_fixture()
    state.decision_evidence().objective["kind"] = "payable_total"
    assert not state.decision_evidence().price_bound(state, "p1", "1", runtime.CartLine("a"), proof)
    assert not buy(state)[0]
