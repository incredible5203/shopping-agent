"""Offline review probes of our three generated development bundles.

No inference, network, environment execution, or archived miner imports.
Only invented state observations are provided to the bundled LivePlan.
Run from private/oro with the offline dependency directory on PYTHONPATH.
"""

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys


PRIVATE = Path(__file__).resolve().parents[3]
WORKSPACE = PRIVATE.parents[1]
sys.path.insert(0, str(WORKSPACE / "public" / "oro"))
FAMILIES = {
    "single_precision": "01_single_precision",
    "multi_optimizer": "02_multi_optimizer",
    "mixed_adaptive": "03_mixed_adaptive",
}


def tool(name, description, properties=None, certificates=()):
    function = {
        "name": name,
        "description": description,
        "parameters": {"type": "object", "properties": properties or {}},
    }
    if certificates:
        function["evidence_contract"] = {"certificate_paths": list(certificates)}
    return {"type": "function", "function": function}


TOOLS = [
    tool("ReadItem", "Read a product's complete attributes.", {"id": {"type": "string"}}, [["membership"]]),
    tool("FindItems", "Search products.", {"query": {"type": "string"}}, [["scope"]]),
    tool("AskShopper", "Send a question to the shopper.", {"message": {"type": "string"}}),
    tool("Finish", "Finish the episode by buying or declining.", {
        "mode": {"type": "string"}, "id": {"type": "string"}, "quantity": {"type": "integer"},
    }),
]
ROLES = [
    {"tool": "ReadItem", "role": "detail"},
    {"tool": "FindItems", "role": "search"},
    {"tool": "AskShopper", "role": "message"},
    {"tool": "Finish", "role": "buy", "when_args": {"mode": "buy"}, "id_path": ["id"], "quantity_path": ["quantity"]},
    {"tool": "Finish", "role": "decline", "when_args": {"mode": "decline"}},
]


def fresh(module, family, *, questions=3, query=None, **changes):
    query = query or "Buy the cheapest red widget, spend at most 200 credits."
    state = module.LivePlan(query, copy.deepcopy(TOOLS), family)
    patch = {
        "requirements_complete": True,
        "requirements": [{"id": "color", "item": "1", "field": "color", "op": "eq", "value": "red", "hard": True, "source_id": "query", "quote": "red"}],
        "expected_quantities": {"1": 1}, "budget": 200, "money_unit": "credits",
        "criteria": [{"field": "@price", "direction": "min"}], "pareto": False,
        "questions_limit": questions, "same_seller": False, "candidate_items": {},
        "roles": copy.deepcopy(ROLES),
        "record_bindings": {"price_path": ["price"], "stock_path": ["in_stock"], "seller_path": ["seller"], "price_unit": "credits"},
        "item_intents": [{"item": "1", "kind": "widget", "source_id": "query", "quote": "widget"}],
        "objective": {"kind": "unit_price", "scope": "item", "source_id": "query", "quote": "cheapest"},
        **changes,
    }
    state.apply(patch, 0)
    return state


def observe(state, value, *, name="ReadItem", args=None, step=1):
    args = {"id": value["id"]} if args is None else args
    state.observe(value, name, args, step, state.role(name, args), state.catalog)


def record(identifier="a", price=90, *, category="Widgets", membership=None):
    value = {
        "id": identifier, "title": "Red " + category.rstrip("s").lower(),
        "category": category, "attributes": {"color": "red"},
        "price": price, "in_stock": True, "seller": "seller",
    }
    if membership is not None:
        value["membership"] = membership
    return value


def search(state, rows, *, step=1, kind="widget", query="widgets"):
    args = {"query": query}
    value = {
        "items": rows, "total": len(rows), "has_more": False,
        "scope": {"kind": kind, "complete_scope": True, "tool": "FindItems", "args": args},
    }
    observe(state, value, name="FindItems", args=args, step=step)
    return {"item": "1", "source_id": str(step), "quote": "total", "authority": {"source_id": str(step), "path": ["scope"]}, "total_path": ["total"], "has_more_path": ["has_more"], "seen_ids": [row["id"] for row in rows]}


def compile_state(state, proof=None, *, step=None, **changes):
    state.apply({"requirements_complete": True, "roles": copy.deepcopy(ROLES), "coverage_complete": True, **({"coverage_evidence": proof, "decline_evidence": proof} if proof else {}), **changes}, state.current_step if step is None else step)


def buy(state, identifier="a"):
    return state.guard("Finish", {"mode": "buy", "id": identifier, "quantity": 1}, steps_left=30)


def membership_rule(kind="widget", *, member="Widgets", nonmember="Cases"):
    return {"kind": kind, "field": "@category", "member_values": [member], "nonmember_values": [nonmember]}


def member_entry(identifier, step, *, item="1", path=None):
    return {"id": identifier, "item": item, "source_id": str(step), "quote": "membership", "authority": {"source_id": str(step), "path": path or ["membership"]}}


def ask_membership(state, identifier, *, step):
    state.apply({"requirements_complete": True, "evidence_questions": [{"kind": "membership", "id": identifier, "item": "1", "tool_name": "AskShopper", "args": {"message": "placeholder"}, "message_path": ["message"]}]}, step - 1)
    actions = [row for row in state.work if row.get("tool_name") == "AskShopper" and identifier in row.get("args", {}).get("message", "")]
    assert actions, (identifier, state.work)
    action = actions[-1]
    allowed = state.guard("AskShopper", action["args"], steps_left=30)
    if allowed[0]:
        observe(state, "yes", name="AskShopper", args=action["args"], step=step)
        compile_state(state)
    return allowed


def mo2_probe(module, family, *, other_price=95, questions=3):
    state = fresh(module, family, questions=questions)
    proof = search(state, [{"id": identifier, "title": "Red widget"} for identifier in "abcd"])
    for step, (identifier, price) in enumerate(zip("abcd", [90, other_price, 100, 105]), 2):
        observe(state, record(identifier, price), step=step)
    compile_state(state, proof)
    assert state.decision_evidence().coverage(state, proof, "1")
    answer_results = {"a": ask_membership(state, "a", step=6)}
    selected = module.CartLine("a")
    evidence = state.decision_evidence()
    ranking = state.engine.rank(
        state.active_keys("1"), [module.Criterion("@price")], item="1",
        quantity=1, eligibility=state.item_assessments("1", 1, context=[selected]),
        selected=selected.key, constraint_assessments=state.constraint_assessments(),
    )
    after_one = {
        "buy": buy(state), "questions_used": state.questions_used,
        "pending_ids": sorted(evidence.pending_ids(state, "1", selected=selected, proof=proof)),
        "engine_rank_pruned": ranking.pruned,
        "engine_rank_unresolved": ranking.unresolved,
        "eligibility_b": state.item_assessments("1", 1)[("b", "")].status,
    }
    assert not after_one["buy"][0]
    assert after_one["eligibility_b"] == "unknown"
    if other_price >= 90:
        assert ("b", "") in ranking.pruned
    else:
        assert ("b", "") in ranking.unresolved
    for step, identifier in enumerate("bcd", 7):
        answer_results[identifier] = ask_membership(state, identifier, step=step)
    result = {
        "case": "MO2", "other_price": other_price, "question_limit": questions,
        "after_one_confirmation": after_one, "question_guards": answer_results,
        "questions_used_final": state.questions_used, "buy_final": buy(state),
    }
    if questions == 3:
        assert not answer_results["d"][0]
        assert not result["buy_final"][0]
    elif other_price >= 90:
        assert result["buy_final"][0]
    else:
        assert not result["buy_final"][0]
    return result


def x9_probe(module, family):
    query = "Buy the cheapest red widget and red gadget, spend at most 200 credits."
    state = fresh(module, family, query=query,
        expected_quantities={"1": 1, "2": 1},
        item_intents=[{"item": item, "kind": kind, "source_id": "query", "quote": kind} for item, kind in [("1", "widget"), ("2", "gadget")]],
    )
    proof = search(state, [{"id": "a", "title": "Red widget"}])
    observe(state, record(membership=membership_rule()), step=2)
    search(state, [{"id": "b", "title": "Red gadget"}], step=3, kind="gadget", query="gadgets")
    compile_state(state, proof, candidate_items={"a": "1", "b": "2"},
        membership_evidence=[member_entry("a", 2)])
    evidence = state.decision_evidence()
    before = {
        "widget_coverage": evidence.coverage(state, proof, "1"),
        "widget_pending": sorted(evidence.pending_ids(state, "1")),
        "widget_optimum": evidence.optimum(state, [module.CartLine("a", item="1")]),
        "candidate_items": state.plan["candidate_items"],
    }
    assert before["widget_coverage"]
    assert before["widget_pending"] == ["b"]
    assert not before["widget_optimum"][0]
    observe(state, record("b", 85, category="Gadgets", membership=membership_rule(nonmember="Gadgets")), step=4)
    compile_state(state, proof, membership_evidence=[member_entry("b", 4)])
    evidence = state.decision_evidence()
    after = {"widget_pending": sorted(evidence.pending_ids(state, "1")), "widget_optimum": evidence.optimum(state, [module.CartLine("a", item="1")])}
    assert not after["widget_pending"]
    assert after["widget_optimum"][0]
    return {"case": "X9", "before_opening_other_item": before, "after_independent_nonmembership_evidence": after}


def objective_pruning_control(module, family, *, payable_b=None, tie_breaker=False):
    payable = not tie_breaker
    query = "Buy the cheapest final total red widget, spend at most 200 credits."
    state = fresh(module, family, query=query,
        objective={"kind": "payable_total" if payable else "unit_price", "scope": "item", "source_id": "query", "quote": "cheapest"},
        criteria=[{"field": "@price", "direction": "min"}, *([{"field": "mass", "direction": "min"}] if tie_breaker else [])],
    )
    proof = search(state, [{"id": identifier, "title": "Red widget"} for identifier in "ab"])
    a = record("a", 90, membership=membership_rule())
    b = record("b", 90 if tie_breaker else 95)
    if tie_breaker:
        a["attributes"]["mass"], b["attributes"]["mass"] = 10, 5
    observe(state, a, step=2)
    observe(state, b, step=3)
    compile_state(state, proof, membership_evidence=[member_entry("a", 2)])
    selected = module.CartLine("a")
    values = None
    criteria = [module.Criterion(row["field"], row["direction"]) for row in state.plan["criteria"]]
    if payable:
        state.cost_required = True
        for key, amount in [("a", 110), ("b", payable_b)]:
            if amount is None:
                continue
            lines = [module.CartLine(key)]
            quote = state.engine.cost_evidence(lines, final_total=amount, unit="credits", source_id="invented-quote-" + key)
            state.cost_quotes[state.engine._line_scope(lines)] = {"evidence": quote, "step": state.current_step, "validity": None, "signature": str(amount)}
        criteria = [module.Criterion("@payable_total")]
        values = {key: module.ObjectiveEvidence((state.decision_evidence().payable(state, [module.CartLine(*key)]),), "1", 1) for key in state.active_keys("1")}
    ranking = state.engine.rank(state.active_keys("1"), criteria, item="1", quantity=1,
        eligibility=state.item_assessments("1", 1, context=[selected]), selected=selected.key,
        objective_values=values, constraint_assessments=state.constraint_assessments())
    result = {"case": "objective_pruning_control", "kind": "unit_price_with_mass_tie_breaker" if tie_breaker else "payable_total", "payable_b": payable_b, "rank_pruned": ranking.pruned, "rank_unresolved": ranking.unresolved, "buy": buy(state)}
    assert not result["buy"][0]
    if payable and payable_b is not None and payable_b >= 110:
        assert ("b", "") in ranking.pruned
    else:
        assert ("b", "") in ranking.unresolved
    return result


def joint_scope_probe(module, family):
    query = "Buy the cheapest final total red widget and red gadget, spend at most 200 credits."
    tools = copy.deepcopy(TOOLS)
    tools[0]["function"]["evidence_contract"] = {"certificate_paths": [["membership", "1"], ["membership", "2"]]}
    state = fresh(module, family, query=query,
        expected_quantities={"1": 1, "2": 1},
        item_intents=[{"item": item, "kind": kind, "source_id": "query", "quote": kind} for item, kind in [("1", "widget"), ("2", "gadget")]],
        objective={"kind": "payable_total", "scope": "basket", "source_id": "query", "quote": "cheapest final total"},
    )
    state.tools["ReadItem"]["function"]["evidence_contract"] = tools[0]["function"]["evidence_contract"]
    proofs = [search(state, [{"id": identifier, "title": "Red " + kind}], step=step, kind=kind, query=kind + "s") for step, identifier, kind in [(1, "a", "widget"), (2, "b", "gadget")]]
    proofs[1]["item"] = "2"
    membership = {
        "1": membership_rule(nonmember="Gadgets"),
        "2": membership_rule("gadget", member="Gadgets", nonmember="Widgets"),
    }
    observe(state, record("a", 90, membership=membership), step=3)
    observe(state, record("b", 90, category="Gadgets", membership=membership), step=4)
    entries = [member_entry(identifier, step, item=item, path=["membership", item]) for identifier, step in [("a", 3), ("b", 4)] for item in ("1", "2")]
    compile_state(state, proofs[0], membership_evidence=entries)
    evidence = state.decision_evidence()
    lines = [module.CartLine("a", item="1"), module.CartLine("b", item="2")]
    result = {
        "case": "distinct_item_joint_coverage",
        "each_individual_coverage": [evidence.coverage(state, proof, item) for item, proof in zip(("1", "2"), proofs)],
        "pending_by_item": {item: evidence.pending_ids(state, item) for item in ("1", "2")},
        "cart_assessment": state.engine.preview_cart(lines, budget=200, unit="credits", expected_quantities={"1": 1, "2": 1}, constraint_assessments=state.constraint_assessments()).status,
        "with_first_coverage": evidence.basket_optimum(state, lines, evidence.objective),
    }
    compile_state(state, proofs[1])
    result["with_second_coverage"] = evidence.basket_optimum(state, lines, evidence.objective)
    assert all(result["each_individual_coverage"])
    assert result["pending_by_item"] == {"1": [], "2": []}
    assert result["cart_assessment"] == "pass"
    assert not result["with_first_coverage"][0]
    assert not result["with_second_coverage"][0]
    return result


def main():
    results = {"method": "Invented offline state probes of current development bundles; no inference, network, or archived source execution.", "artifacts": {}, "families": {}}
    for family, directory in FAMILIES.items():
        path = PRIVATE / "miners" / directory / "agent.py"
        name = "wesley_round2_optimizer_" + family
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        assert module.BUILD_FAMILY == family
        data = path.read_bytes()
        results["artifacts"][family] = {"path": str(path.relative_to(PRIVATE)), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        results["families"][family] = [
            mo2_probe(module, family),
            mo2_probe(module, family, questions=4),
            mo2_probe(module, family, other_price=85, questions=4),
            mo2_probe(module, family, other_price=90, questions=4),
            objective_pruning_control(module, family, payable_b=95),
            objective_pruning_control(module, family, payable_b=120),
            objective_pruning_control(module, family),
            objective_pruning_control(module, family, tie_breaker=True),
            x9_probe(module, family),
            joint_scope_probe(module, family),
        ]
        sys.modules.pop(name)
    output = Path(__file__).with_name("optimizer-results.json")
    output.write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps({"result": str(output), "families": len(results["families"]), "assertion_cases": sum(map(len, results["families"].values()))}))


if __name__ == "__main__":
    main()
