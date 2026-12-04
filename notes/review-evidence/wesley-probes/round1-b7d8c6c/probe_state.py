"""State-level probes of the fixed bundle (LivePlan/StrategyEngine), offline only."""
import copy
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from harness import *  # noqa

m = load(sys.argv[1] if len(sys.argv) > 1 else 'single_precision')
out = {}

# Control: approval completes when the completion patch carries nothing else.
s = ready_cart(m); ask_approval(m, s)
s.apply({"requirements_complete": True, "roles": ROLES, "cart_projection": projection(3), "completed_procedures": [completion()]}, 4)
out['control_approval_completed'] = dict(s.engine.completed)
out['control_buy'] = s.guard("Finish", {"mode": "buy", "id": "a", "quantity": 1}, steps_left=8)

# P2a: same requirement re-emitted with a different (still verbatim) quote in the completion patch.
s = ready_cart(m); ask_approval(m, s)
s.apply({"requirements_complete": True, "roles": ROLES, "cart_projection": projection(3),
         "requirements": [requirement(quote="one red item")], "completed_procedures": [completion()]}, 4)
out['P2a_requote_requirement_completed'] = dict(s.engine.completed)
out['P2a_approval_floor'] = s.approval_floor
out['P2a_requirement_revision_semantic_change'] = s.engine.requirement_revision

# P2b: same procedure re-emitted with a different verbatim quote.
s = ready_cart(m); ask_approval(m, s)
s.apply({"requirements_complete": True, "roles": ROLES, "cart_projection": projection(3),
         "procedures": [approval(quote="approval before buying")], "completed_procedures": [completion()]}, 4)
out['P2b_requote_procedure_completed'] = dict(s.engine.completed)

# P2c: requirement re-sourced to the approval reply ("Yes, go ahead" has no colour; use a reply that restates it).
s = ready_cart(m); ask_approval(m, s, reply={"approved": True, "reply": "Yes, the red one is fine"})
s.apply({"requirements_complete": True, "roles": ROLES, "cart_projection": projection(3),
         "requirements": [requirement(source_id="4", quote="red")], "completed_procedures": [completion()]}, 4)
out['P2c_resource_requirement_completed'] = dict(s.engine.completed)
out['P2c_diagnostics'] = list(s.constraint_diagnostics)

# P3: protected rule restated with an equal number of a different JSON type.
s = ready_cart(m); ask_approval(m, s)
s.apply({"requirements_complete": True, "roles": ROLES, "cart_projection": projection(3), "budget": 100.0,
         "completed_procedures": [completion()]}, 4)
out['P3_budget_100.0_diagnostics'] = list(s.constraint_diagnostics)
out['P3_budget_100.0_completed'] = dict(s.engine.completed)
s2 = ready_cart(m); ask_approval(m, s2)
s2.apply({"requirements_complete": True, "roles": ROLES, "cart_projection": projection(3), "completed_procedures": [completion()]}, 4)
s2.apply({"requirements_complete": True, "roles": ROLES, "budget": 100.0}, 5)
out['P3_buy_after_restated_budget'] = s2.guard("Finish", {"mode": "buy", "id": "a", "quantity": 1}, steps_left=8)
s2.apply({"requirements_complete": True, "roles": ROLES, "criteria": [], "expected_quantities": {"1": 1}}, 6)
out['P3_buy_after_plan_omits_budget'] = s2.guard("Finish", {"mode": "buy", "id": "a", "quantity": 1}, steps_left=8)

# P4: initial requirement bound to a guessed field before any product was opened.
s = m.LivePlan(QUERY, copy.deepcopy(TOOLS), 'single_precision')
s.apply(plan(requirements=[requirement(field="colour")], procedures=[]), 0)
observe(m, s, record(), step=1)
s.apply({"requirements_complete": True, "roles": ROLES, "requirements": [requirement(field="color")]}, 1)
out['P4_fix_field_same_id_diagnostics'] = list(s.constraint_diagnostics)
out['P4_fix_field_same_id_requirements_known'] = s.engine.requirements_known
s.apply({"requirements_complete": True, "roles": ROLES,
         "requirements": [requirement(field="colour"), requirement(id="color-2", field="color")]}, 2)
out['P4_new_id_eval'] = s.engine.evaluate(('a', ''), item='1')
s.apply({"requirements_complete": True, "roles": ROLES, "drops": [{"id": "requested-color", "source_id": "query", "quote": "red"}]}, 3)
out['P4_drop_wrong_field_from_query'] = sorted(s.requirements)

# P13: revision stated in an approval reply without naming the internal field key.
s = ready_cart(m); ask_approval(m, s, reply={"approved": False, "reply": "Actually make it blue instead"})
s.apply({"requirements_complete": True, "roles": ROLES,
         "requirements": [requirement(value="blue", source_id="4", quote="make it blue instead")],
         "requirement_updates": [{"id": "requested-color", "item": "1", "field": "color", "action": "replace", "source_id": "4", "quote": "make it blue instead"}]}, 4)
out['P13_revision_without_field_word'] = {"value": s.requirements["requested-color"]["value"], "diagnostics": list(s.constraint_diagnostics), "known": s.engine.requirements_known}

# P6: decline from one empty search while broader search rows were never opened.
s = m.LivePlan("Buy one red widget. If nothing fits, decline.", copy.deepcopy(TOOLS), 'single_precision')
p = plan(requirements=[requirement(quote="red")], procedures=[], budget=None, procedure_actions=[], candidate_items={})
p.pop('budget')
s.apply(p, 0)
observe(m, s, {"results": [{"id": f"r{i}", "title": f"Red widget {i}"} for i in range(5)], "total": 5, "has_more": False},
        name="FindItems", args={"query": "red widget"}, step=1)
observe(m, s, {"results": [], "total": 0, "has_more": False}, name="FindItems", args={"query": "crimson widget with gold trim"}, step=2)
s.apply({"requirements_complete": True, "roles": ROLES, "coverage_complete": True,
         "decline_evidence": {"source_id": "2", "quote": "total", "total_path": ["total"], "has_more_path": ["has_more"], "seen_ids": []}}, 2)
out['P6_unopened_rows'] = sorted(pid for pid, pr in s.profile.products.items() if not pr.opened)
out['P6_decline_after_one_empty_search'] = s.guard("Finish", {"mode": "decline"}, steps_left=8)

# P7: criteria purchase blocked by an opened unrelated/attribute-less product.
s = m.LivePlan(QUERY, copy.deepcopy(TOOLS), 'multi_optimizer')
s.apply(plan(procedures=[], procedure_actions=[], candidate_items={}, criteria=[{"field": "@price", "direction": "min"}]), 0)
observe(m, s, record(), step=1)
observe(m, s, record(id="b", title="Cleaning cloth", attributes={"material": "microfiber"}, price=5), args={"id": "b"}, step=2)
observe(m, s, {"results": [{"id": "a", "title": "Example item"}, {"id": "b", "title": "Cleaning cloth"}], "total": 2, "has_more": False},
        name="FindItems", args={"query": "red"}, step=3)
s.apply({"requirements_complete": True, "roles": ROLES, "coverage_complete": True,
         "coverage_evidence": {"source_id": "3", "quote": "total", "total_path": ["total"], "has_more_path": ["has_more"], "seen_ids": ["a", "b"]}}, 3)
out['P7_b_assessment'] = s.engine.evaluate(('b', ''), item='1')
out['P7_cheapest_buy_with_unrelated_opened'] = s.guard("Finish", {"mode": "buy", "id": "a", "quantity": 1}, steps_left=8)
# P7b: competitor is red but its stock field is simply absent from the record.
s = m.LivePlan(QUERY, copy.deepcopy(TOOLS), 'multi_optimizer')
s.apply(plan(procedures=[], procedure_actions=[], candidate_items={}, criteria=[{"field": "@price", "direction": "min"}]), 0)
observe(m, s, record(), step=1)
rec_b = record(id="b", price=95); rec_b.pop("in_stock")
observe(m, s, rec_b, args={"id": "b"}, step=2)
observe(m, s, {"results": [{"id": "a", "title": "Example item"}, {"id": "b", "title": "Example item"}], "total": 2, "has_more": False},
        name="FindItems", args={"query": "red"}, step=3)
s.apply({"requirements_complete": True, "roles": ROLES, "coverage_complete": True,
         "coverage_evidence": {"source_id": "3", "quote": "total", "total_path": ["total"], "has_more_path": ["has_more"], "seen_ids": ["a", "b"]}}, 3)
out['P7b_cheapest_buy_when_dearer_competitor_stock_unknown'] = s.guard("Finish", {"mode": "buy", "id": "a", "quantity": 1}, steps_left=8)

# P11: label evidence from title is rejected by LivePlan even though set_label supports @title.
s = m.LivePlan(QUERY, copy.deepcopy(TOOLS), 'single_precision'); s.apply(plan(), 0)
observe(m, s, record(title="Red cotton T-shirt"), step=1)
s.apply({"requirements_complete": True, "roles": ROLES, "labels": [{"id": "a", "label": "apparel", "evidence_fields": ["@title"]}]}, 1)
out['P11_title_label_installed'] = s.profile.products['a'].profile_label
out['P11_set_label_direct'] = s.profile.set_label('a', 'apparel', ['@title'])

# P12: malformed optional subfield rejects the whole patch (atomic) - including valid completions.
s = ready_cart(m); ask_approval(m, s)
try:
    s.apply({"requirements_complete": True, "roles": ROLES, "cart_projection": projection(3), "completed_procedures": [completion()],
             "changes": [{"source_id": "4", "quote": "Yes", "fields": None}]}, 4)
    out['P12_changes_fields_null'] = 'applied'
except Exception as e:
    out['P12_changes_fields_null'] = type(e).__name__ + ': ' + str(e)
out['P12_completed_after_reject'] = dict(s.engine.completed)
for label, bad in {'money_unit_null': {"money_unit": None}, 'expected_quantities_null': {"expected_quantities": None},
                   'budget_string': {"budget": "100"}, 'op_contains': {"requirements": [requirement(op="contains")]},
                   'voucher_empty': {"voucher": {}}, 'voucher_extra_key': {"voucher": {"kind": "fixed", "discount": 5, "source_id": "query"}},
                   'projection_item_by_id_null': {"cart_projection": {**projection(3), "item_by_id": None}},
                   'criteria_direction_asc': {"criteria": [{"field": "@price", "direction": "asc"}]}}.items():
    t = m.LivePlan(QUERY, copy.deepcopy(TOOLS), 'single_precision')
    try:
        t.apply(plan(**bad), 0)
        out['P1_' + label] = 'accepted'
    except Exception as e:
        out['P1_' + label] = type(e).__name__

# P16: read-only quote tool whose description mentions checkout.
tools = copy.deepcopy(TOOLS) + [tool("GetQuote", "Returns the final checkout total including shipping for the given item.", {"id": {"type": "string"}}, ["id"])]
s = m.LivePlan(QUERY, tools, 'single_precision')
s.apply(plan(roles=ROLES + [{"tool": "GetQuote", "role": "offer", "id_path": ["id"]}]), 0)
out['P16_catalog_role'] = s.catalog.roles['GetQuote']
out['P16_guard_quote_read'] = s.guard("GetQuote", {"id": "a"}, steps_left=8)

# S8: exact negation over a partially overlapping value.
e = m.StrategyEngine('single_precision')
out['S8_ne_black_vs_Jet_Black'] = e._compare('Jet Black', 'black', 'ne')
out['S8_eq_black_vs_Jet_Black'] = e._compare('Jet Black', 'black', 'eq')

for k, v in out.items():
    print(f'{k}: {v}')
