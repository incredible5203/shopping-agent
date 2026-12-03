"""A five-action synthetic optimum proof, with explicitly supplied certificates.

This is a guarded local environment trace, not a live/practice score. The
invented search contract certifies the current unopened suffix for one exact
unit-price objective; ordinary search names or sorted samples do not suffice.
"""
import copy

import pytest

from test_live_candidate_updates import EXTRA_TOOLS, bound_roles, quote_binding
from test_mining_runtime import TOOLS, approval, plan, record, runtime


MAX_STEPS = 20
QUERY = (
    "Buy one red item with the lowest unit price, spend at most 100 credits. "
    "Obtain the mandatory final payable quote including all charges. "
    "Ask for approval before buying. Use at most one question."
)
FAMILIES = ["single_precision", "multi_optimizer", "mixed_adaptive"]


def guarded_prefix(family, *, certified_bound=True):
    tools = copy.deepcopy([*TOOLS, *EXTRA_TOOLS])
    search_tool = next(tool for tool in tools if tool["function"]["name"] == "FindItems")
    # This extension belongs to the actual supplied synthetic tool schema.
    # A planner-added certificate at an arbitrary response path is insufficient.
    search_tool["function"]["evidence_contract"] = {"certificate_paths": [["scope"]]}
    state = runtime.LivePlan(QUERY, tools, family)
    state.apply(plan(
        roles=bound_roles(), questions_limit=1,
        criteria=[{"field": "@price", "direction": "min"}],
        objective={"kind": "unit_price", "scope": "item", "source_id": "query", "quote": "lowest unit price"},
        procedures=[approval(applies_to="buy")],
        cost_policy={"requires_quote": True, "source_id": "tools", "quote": "mandatory final payable quote including all charges"},
    ), 0)
    calls = []

    def perform(name, args, response):
        allowed, reason = state.guard(name, args, steps_left=MAX_STEPS - len(calls))
        assert allowed, (name, reason)
        step = len(calls) + 1
        calls.append({"step": step, "name": name, "args": copy.deepcopy(args)})
        state.observe(response, name, args, step, state.role(name, args), state.catalog)
        return step

    search_args = {"query": "red items with current unit-price suffix certificate"}
    rows = [{"id": "a" if index == 0 else f"p{index}", "title": "Item", "price": 90 + index} for index in range(25)]
    scope = {
        "kind": "item", "complete_scope": True, "tool": "FindItems", "args": search_args,
        "authoritative_price_bounds": certified_bound, "all_variants_bound": True,
        "order": {"field": "@price", "direction": "min", "unit": "credits", "quantity": 1},
        "valid_through_step": 5,
    }
    perform("FindItems", search_args, {"items": rows, "total": 25, "has_more": False, "scope": scope})
    proof = {
        "item": "1", "source_id": "1", "quote": "total", "authority": {"source_id": "1", "path": ["scope"]},
        "total_path": ["total"], "has_more_path": ["has_more"], "seen_ids": [row["id"] for row in rows],
        "rows_path": ["items"], "row_id_path": ["id"], "row_price_path": ["price"],
    }
    state.apply({"requirements_complete": True, "coverage_complete": True, "coverage_evidence": proof}, 1)
    perform("ReadItem", {"id": "a"}, record(price=90))
    state.apply({"requirements_complete": True}, 2)
    assert len(state.profile.opened) == 1
    assert len(state.decision_evidence().discovered) == 25
    assert state.coverage_proven(proof)

    exact_lines = [{"id": "a", "sku": "", "quantity": 1}]
    quote = {
        "quote": "payable", "lines": exact_lines, "currency": "credits", "total": 90,
        "mandatory_fee": 0, "complete": True, "valid_through_step": 5,
    }
    perform("ReadQuote", {"lines": exact_lines}, quote)
    approval_args = {"message": "May I buy exactly one Example item, id a, for a final payable total of 90 credits?"}
    proposal = {"identifier": "approval", "tool_name": "AskShopper", "args": approval_args, "lines": [{"id": "a", "sku": "", "quantity": 1, "item": "1"}]}
    state.apply({"requirements_complete": True, "cost_quotes": [quote_binding(source_id=3)], "procedure_actions": [proposal]}, 3)
    assert state.current_cost([runtime.CartLine("a")]).complete
    assert "approval" not in state.engine.completed
    perform("AskShopper", approval_args, {"approved": True})
    state.apply({"requirements_complete": True, "completed_procedures": [{"identifier": "approval", "source_id": "4", "path": ["approved"]}]}, 4)
    assert "approval" in state.engine.completed
    assert state.questions_used == 1
    assert state.approval_lines["approval"] == [runtime.CartLine("a")]
    return state, calls, perform, proof


@pytest.mark.parametrize("family", FAMILIES)
def test_certified_25_hit_optimum_finishes_in_five_guarded_actions(family):
    state, calls, perform, proof = guarded_prefix(family)
    selected = runtime.CartLine("a")
    assert not state.decision_evidence().pending_ids(state, "1", selected=selected, proof=proof)
    assert state.cost_quotes[state.engine._line_scope([selected])]["validity"] == 5
    perform("Finish", {"mode": "buy", "id": "a", "quantity": 1}, {"finished": True, "purchased": [{"id": "a", "quantity": 1}]})
    assert [call["name"] for call in calls] == ["FindItems", "ReadItem", "ReadQuote", "AskShopper", "Finish"]
    assert len(calls) == 5 <= MAX_STEPS
    assert len(state.profile.opened) == 1


@pytest.mark.parametrize("family", FAMILIES)
def test_same_prefix_without_authoritative_bound_cannot_finish(family):
    state, calls, _, proof = guarded_prefix(family, certified_bound=False)
    assert len(calls) == 4
    assert len(state.profile.opened) == 1
    pending = state.decision_evidence().pending_ids(state, "1", selected=runtime.CartLine("a"), proof=proof)
    assert len(pending) == 24
    allowed, reason = state.guard("Finish", {"mode": "buy", "id": "a", "quantity": 1}, steps_left=MAX_STEPS - len(calls))
    assert not allowed and "unresolved" in reason
    assert len(calls) == 4  # A withheld terminal attempt is not an environment action.
