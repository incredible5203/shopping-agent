"""Reproduce round-two plain-tool limits on our three delivered bundles.

No inference, network, archived agents, or production mutation. Synthetic
shopper queries, actual tool actions and actual responses are explicit here.
Run with the offline test dependencies available on PYTHONPATH.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys


PRIVATE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PRIVATE / "tests"))
from test_mining_runtime import TOOLS, approval, buy, observe, plan, record, requirement


FAMILIES = {
    "single_precision": "01_single_precision",
    "multi_optimizer": "02_multi_optimizer",
    "mixed_adaptive": "03_mixed_adaptive",
}


def fresh(module, *, named=True, limit=3, procedures=False, **changes):
    kind = "widget" if named else "item"
    query = changes.pop("query", f"Buy one red {kind}, spend at most 100 credits.")
    if procedures:
        query += " Ask for approval before buying."
    query += f" Use at most {limit} questions."
    tools = changes.pop("tools", copy.deepcopy(TOOLS))
    state = module.LivePlan(query, tools, module.BUILD_FAMILY)
    intent = {"item": "1", "kind": kind, "source_id": "query", "quote": kind}
    if not named:
        intent["generic"] = True
    state.apply(plan(item_intents=[intent], questions_limit=limit,
                     procedures=[approval()] if procedures else [], **changes), 0)
    return state


def opened(state, **changes):
    observe(state, record(title="Red widget", **changes))
    state.apply({"requirements_complete": True}, 1)


def question(state, identifier="a", step=1):
    state.apply({"requirements_complete": True, "evidence_questions": [{
        "kind": "membership", "id": identifier, "sku": "", "item": "1",
        "tool_name": "AskShopper", "args": {"message": "placeholder"},
        "message_path": ["message"],
    }]}, step)
    return next((task for task in state.work if task["kind"] == "question"), None)


def confirm(state, identifier="a", response="yes", step=2):
    task = question(state, identifier, step - 1)
    observe(state, response, name="AskShopper", args=task["args"], step=step)
    state.apply({"requirements_complete": True}, step)
    return task


def scope(state, ids, *, source=1, **proof_changes):
    proof = {"item": "1", "source_id": str(source), "quote": "total",
             "total_path": ["total"], "has_more_path": ["has_more"], "seen_ids": ids,
             **proof_changes}
    state.apply({"requirements_complete": True, "coverage_complete": True,
                 "coverage_evidence": proof, "decline_evidence": proof}, state.current_step)
    return proof


def probes(module):
    rows = {}
    state = fresh(module)
    opened(state)
    rows["V1_before_confirmation"] = {"buy": buy(state), "member": state.decision_evidence().member(state, ("a", ""), "1")}
    replies = ["yes", "YES", {"value": "Yes"}, True, "Yes.",
               "Yes, that's the one I want.", {"reply": "yes"},
               {"message": "Yes, it is."}, "no", "No.",
               "Yes but not in red", "No, I need the case"]
    rows["V1_replies"] = []
    for reply in replies:
        state = fresh(module)
        opened(state)
        task = confirm(state, response=reply)
        rows["V1_replies"].append({"reply": reply, "question_length": len(task["args"]["message"]),
                                  "member": state.decision_evidence().member(state, ("a", ""), "1"), "buy": buy(state)})

    tools = copy.deepcopy(TOOLS)
    tools[4]["function"]["parameters"]["properties"]["message"]["maxLength"] = 200
    state = fresh(module, tools=tools)
    opened(state)
    task = question(state)
    rows["V2_short_schema"] = {"question_generated": task is not None, "diagnostics": state.constraint_diagnostics, "advisory": state.advisory_diagnostics}

    state = fresh(module, procedures=True, limit=1)
    opened(state)
    task = question(state)
    rows["V2b_reserved_approval"] = {"question_generated": task is not None, "question_guard": state.guard(task["tool_name"], task["args"], steps_left=12), "buy": buy(state)}

    state = fresh(module)
    observe(state, {"items": [{"id": "a", "title": "Blue widget"}, {"id": "b", "title": "Blue widget"}], "total": 2, "has_more": False}, name="FindItems", args={"query": "widget"}, step=1)
    observe(state, record(title="Blue widget", attributes={"color": "blue"}), step=2)
    observe(state, record(id="b", title="Blue widget", attributes={"color": "blue"}), args={"id": "b"}, step=3)
    scope(state, ["a", "b"])
    rows["V3_plain_exhaustion"] = {"coverage": state.coverage_proven(state.plan["decline_evidence"]), "pending": state.decision_evidence().pending_ids(state, "1"), "decline": state.guard("Finish", {"mode": "decline"}, steps_left=12)}

    state = fresh(module, query="Buy the cheapest red widget, spend at most 100 credits.", criteria=[{"field": "@price", "direction": "min"}], objective={"kind": "unit_price", "scope": "item", "source_id": "query", "quote": "cheapest"})
    observe(state, {"items": [{"id": "a", "title": "Red widget"}, {"id": "b", "title": "Red widget"}], "total": 2, "has_more": False}, name="FindItems", args={"query": "widget"}, step=1)
    observe(state, record(title="Red widget", price=50), step=2)
    observe(state, record(id="b", title="Red widget", price=60), args={"id": "b"}, step=3)
    confirm(state, "a", step=4)
    confirm(state, "b", step=5)
    scope(state, ["a", "b"])
    rows["V4_plain_optimum"] = {"coverage": state.coverage_proven(state.plan["coverage_evidence"]), "pending": state.decision_evidence().pending_ids(state, "1"), "buy": buy(state)}

    state = fresh(module, named=False)
    opened(state)
    observe(state, "Actually my budget is now 80 credits.", name="AskShopper", args={"message": "Any changes?"}, step=2)
    state.apply({"requirements_complete": True, "budget": 80, "rule_updates": [{"field": "budget", "source_id": "2", "quote": "Actually my budget is now 80 credits."}]}, 2)
    snapshots = [{"budget": state.plan["budget"], "pending": sorted(state.pending_rule_revisions), "buy": buy(state)}]
    for patch, step in [({"requirements_complete": True, "budget": 100}, 3), ({"requirements_complete": True}, 4)]:
        state.apply(patch, step)
        snapshots.append({"budget": state.plan["budget"], "pending": sorted(state.pending_rule_revisions), "buy": buy(state)})
    rows["V5_free_text_budget"] = snapshots

    rows["V6_free_text_field_revision"] = []
    for reply in ["blue", "Blue, please.", "I'd like it in blue instead.", "not blue", "keep red, not blue"]:
        state = fresh(module, named=False)
        opened(state, attributes={"color": "blue"})
        state.apply({"requirements_complete": True, "clarification_candidates": [{"id": "color-check", "item": "1", "field": "color", "tool_name": "AskShopper", "args": {"message": "placeholder"}, "message_path": ["message"]}]}, 1)
        task = next(work for work in state.work if work["kind"] == "question")
        observe(state, reply, name="AskShopper", args=task["args"], step=2)
        state.apply({"requirements_complete": True, "requirements": [requirement(value="blue", source_id="2", quote=reply)]}, 2)
        rows["V6_free_text_field_revision"].append({"reply": reply, "value": state.requirements["requested-color"]["value"], "pending": sorted(state.pending_revisions), "diagnostics": state.constraint_diagnostics})

    state = fresh(module, named=False, query="Buy one black item, spend at most 100 credits.", requirements=[requirement(value="black", quote="black")])
    opened(state, attributes={"color": "Jet Black"})
    rows["V7_overlap"] = {"comparison": state.compare_requirement(state.requirements["requested-color"], "Jet Black"), "assessment": str(state.item_assessments("1", 1)), "buy": buy(state)}

    state = fresh(module, named=False, query="Buy one red item that must be waterproof, spend at most 100 credits.", requirements=[requirement(), requirement(id="waterproof", field="waterproof", value=True, quote="waterproof")])
    opened(state)
    rows["V8_unbound_requirement"] = {"requirements_known": state.engine.requirements_known, "unbound": sorted(state.unbound_requirements), "buy": buy(state), "decline": state.guard("Finish", {"mode": "decline"}, steps_left=12)}

    rows["V8_binding_confirmation"] = []
    for reply in ["yes", "Yes.", "Yes, that's right.", "no"]:
        state = fresh(module, named=False, query="Buy one red item that must be waterproof, spend at most 100 credits.", requirements=[requirement(), requirement(id="waterproof", field="waterproof", value=True, quote="waterproof")])
        opened(state, attributes={"color": "red", "water_resistance": True})
        state.apply({"requirements_complete": True, "binding_questions": [{"id": "waterproof", "field": "water_resistance", "tool_name": "AskShopper", "args": {"message": "placeholder"}, "message_path": ["message"]}]}, 1)
        task = next(work for work in state.work if work["kind"] == "question")
        observe(state, reply, name="AskShopper", args=task["args"], step=2)
        state.apply({"requirements_complete": True, "binding_corrections": [{"id": "waterproof", "field": "water_resistance", "confirmation_source_id": "2"}]}, 2)
        rows["V8_binding_confirmation"].append({"reply": reply, "field": state.requirements["waterproof"]["field"], "requirements_known": state.engine.requirements_known, "diagnostics": state.constraint_diagnostics, "buy": buy(state)})

    rows["approval_not_membership"] = []
    for title in ["Red widget", "Widget carrying case"]:
        state = fresh(module, procedures=True, limit=1)
        observe(state, record(title=title))
        state.apply({"requirements_complete": True}, 1)
        args = {"message": f"May I buy one {title} (a) for 90 credits?"}
        state.apply({"requirements_complete": True, "procedure_actions": [{"identifier": "approval", "tool_name": "AskShopper", "args": args, "lines": [{"id": "a", "sku": "", "quantity": 1, "item": "1"}]}]}, 1)
        guard = state.guard("AskShopper", args, steps_left=12)
        observe(state, "Yes, go ahead and buy it.", name="AskShopper", args=args, step=2)
        state.apply({"requirements_complete": True, "completed_procedures": [{"identifier": "approval", "source_id": "2", "passed": True, "quote": "Yes, go ahead and buy it."}]}, 2)
        rows["approval_not_membership"].append({"title": title, "question_guard": guard, "completed": sorted(state.engine.completed), "member": state.decision_evidence().member(state, ("a", ""), "1"), "buy": buy(state)})

    # Positive plain-tool control: a shopper supplies an explicit structured
    # membership authority, without any tool evidence_contract extension.
    state = fresh(module)
    opened(state)
    observe(state, {"membership": {"kind": "widget", "field": "@title", "member_values": ["Red widget"]}}, name="AskShopper", args={"message": "Confirm this listing's product kind."}, step=2)
    state.apply({"requirements_complete": True, "membership_evidence": [{"id": "a", "sku": "", "item": "1", "source_id": "1", "quote": "Red widget", "authority": {"source_id": "2", "path": ["membership"]}}]}, 2)
    rows["structured_shopper_without_tool_certificate"] = {"member": state.decision_evidence().member(state, ("a", ""), "1"), "buy": buy(state)}
    assert rows["V1_before_confirmation"]["buy"][0] is False
    assert [row["member"] for row in rows["V1_replies"]] == ["member"] * 4 + ["unresolved"] * 4 + ["nonmember"] + ["unresolved"] * 3
    assert rows["V2_short_schema"]["question_generated"] is False
    assert rows["V2_short_schema"]["diagnostics"] == []
    assert rows["V2b_reserved_approval"]["question_guard"][0] is False
    assert rows["V3_plain_exhaustion"]["pending"] == []
    assert rows["V3_plain_exhaustion"]["decline"][0] is False
    assert rows["V4_plain_optimum"]["pending"] == []
    assert rows["V4_plain_optimum"]["buy"][0] is False
    assert all(row["budget"] == 100 and row["pending"] == ["budget"] and row["buy"][0] is False for row in snapshots)
    assert [row["value"] for row in rows["V6_free_text_field_revision"]] == ["blue", "red", "red", "red", "red"]
    assert rows["V7_overlap"]["comparison"] is None
    assert rows["V8_unbound_requirement"]["requirements_known"] is False
    assert [row["field"] for row in rows["V8_binding_confirmation"]] == ["water_resistance", "waterproof", "waterproof", "waterproof"]
    assert all(row["completed"] == ["approval"] and row["buy"][0] is False for row in rows["approval_not_membership"])
    assert rows["structured_shopper_without_tool_certificate"]["buy"][0] is True
    return rows


def main():
    output = {"method": "Offline synthetic actual tool observations; current delivered development bundles only; no network or inference.", "bundles": {}}
    for family, directory in FAMILIES.items():
        path = PRIVATE / "miners" / directory / "agent.py"
        name = "wesley_round2_plain_" + family
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        assert module.BUILD_FAMILY == family
        output["bundles"][family] = {"path": str(path.relative_to(PRIVATE)), "bytes": len(path.read_bytes()), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "planner_characters": len(module._PLANNER), "probes": probes(module)}
        sys.modules.pop(name, None)
    first = next(iter(output["bundles"].values()))["probes"]
    assert all(bundle["probes"] == first for bundle in output["bundles"].values())
    target = Path(__file__).with_name("plain-probes-results.json")
    target.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"results": str(target), "families": list(output["bundles"]), "probe_groups": len(next(iter(output["bundles"].values()))["probes"])}, indent=2))


if __name__ == "__main__":
    main()
