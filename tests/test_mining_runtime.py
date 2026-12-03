"""Offline live-plan regressions with invented stores and a recording proxy.

Only the private implementation and public transport interface are imported.
No winner archive, inference service or environment is executed.
"""

import copy
import json
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "public" / "oro"))
sys.path.insert(0, str(ROOT / "private" / "oro"))

import mining_runtime as runtime


QUERY = (
    "Buy one red item, spend at most 100 credits. "
    "Ask for approval before buying. Use at most three questions."
)


def tool(name, description, properties=None, required=()):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties or {},
                "required": list(required),
                "additionalProperties": False,
            },
        },
    }


TOOLS = [
    tool("ReadItem", "Read one product's full attributes.", {"id": {"type": "string"}}, ["id"]),
    tool("FindItems", "Search products.", {"query": {"type": "string"}}, ["query"]),
    tool("CompareItems", "Compare full product attributes.", {"id": {"type": "string"}}, ["id"]),
    tool("RefreshItem", "Read the current product details.", {"id": {"type": "string"}}, ["id"]),
    tool("AskShopper", "Send a question to the shopper.", {"message": {"type": "string"}}, ["message"]),
    tool("ReadCart", "View the current cart."),
    tool("SetCart", "Set the cart quantity.", {"id": {"type": "string"}, "quantity": {"type": "integer"}}, ["id", "quantity"]),
    tool(
        "Finish",
        "End the episode by buying an item or declining.",
        {"id": {"type": "string"}, "sku": {"type": "string"}, "quantity": {"type": "integer"}, "mode": {"type": "string", "enum": ["buy", "decline"]}},
        ["mode"],
    ),
]


def requirement(**changes):
    return {
        "id": "requested-color", "item": "1", "field": "color", "op": "eq",
        "value": "red", "hard": True, "source_id": "query", "quote": "red",
        **changes,
    }


def approval(**changes):
    return {
        "identifier": "approval", "depends_on": [], "steps": 1,
        "questions": 1, "required": True, "repeat_on_change": True,
        "source_id": "query", "quote": "Ask for approval before buying",
        **changes,
    }


def plan(**changes):
    return {
        "item_intents": [{"item": str(item), "kind": "item", "generic": True, "source_id": "query", "quote": "item"} for item in changes.get("expected_quantities", {"1": 1})],
        **({"objective": {"kind": "unit_price" if changes.get("criteria", [{}])[0].get("field") == "@price" else "attributes", "scope": "item", "source_id": "query", "quote": "red"}} if changes.get("criteria") else {}),
        "requirements_complete": True,
        "requirements": [requirement()],
        "expected_quantities": {"1": 1}, "budget": 100,
        "money_unit": "credits", "same_seller": False,
        "criteria": [], "pareto": False, "questions_limit": 3,
        "procedures": [], "candidate_items": {"a": "1"},
        "procedure_actions": [{"identifier": "approval", "tool_name": "AskShopper", "args": {"message": "May I buy this exact cart?"}}],
        "roles": [
            {"tool": "ReadItem", "role": "detail"},
            {"tool": "FindItems", "role": "search"},
            {"tool": "CompareItems", "role": "compare"},
            {"tool": "RefreshItem", "role": "detail"},
            {"tool": "AskShopper", "role": "message", "procedure_id": "approval"},
            {"tool": "SetCart", "role": "cart_add"},
            {"tool": "ReadCart", "role": "cart_view"},
            {"tool": "Finish", "role": "buy", "when_args": {"mode": "buy"}, "id_path": ["id"], "sku_path": ["sku"], "quantity_path": ["quantity"]},
            {"tool": "Finish", "role": "decline", "when_args": {"mode": "decline"}},
        ],
        "record_bindings": {
            "price_path": ["price"], "stock_path": ["in_stock"],
            "seller_path": ["seller"], "price_unit": "credits",
        },
        "work": [], **changes,
    }


def fresh_state(*, family="mixed_adaptive", **changes):
    state = runtime.LivePlan(QUERY, copy.deepcopy(TOOLS), family)
    state.apply(plan(**changes), 0)
    return state


def observe(state, value, *, name="ReadItem", args=None, step=1, role=None):
    args = {"id": "a"} if args is None else args
    state.observe(value, name, args, step, role or state.role(name, args), state.catalog)


def record(**changes):
    return {
        "id": "a", "title": "Example item", "attributes": {"color": "red"},
        "price": 90, "in_stock": True, "seller": "example seller", **changes,
    }


def buy(state, **changes):
    return state.guard("Finish", {"mode": "buy", "id": "a", "quantity": 1, **changes}, steps_left=12)


def certified_coverage(state, ids, *, source=4, item="1"):
    """An explicit synthetic contract, not arbitrary keyword completeness."""
    state.tools["FindItems"]["function"]["evidence_contract"] = {"certificate_paths": [["inventory_scope"]]}
    args = {"query": "complete requested inventory"}
    observation = {"items": [{"id": key, "title": "Example item"} for key in ids], "total": len(ids), "has_more": False, "inventory_scope": {"kind": state.decision_evidence().intents[item]["kind"], "complete_scope": True, "tool": "FindItems", "args": args}}
    observe(state, observation, name="FindItems", args=args, step=source)
    proof = {"item": item, "source_id": str(source), "quote": "total", "total_path": ["total"], "has_more_path": ["has_more"], "seen_ids": ids, "authority": {"source_id": str(source), "path": ["inventory_scope"]}}
    state.apply({"requirements_complete": True, "coverage_complete": True, "coverage_evidence": proof, "decline_evidence": proof}, source)
    return proof


def projection(source_id):
    return {
        "source_id": str(source_id), "path": ["cart"], "id_path": ["id"],
        "quantity_path": ["quantity"], "item_by_id": {"a": "1"},
    }


def cart_observation(state, quantity=1, *, step=2):
    observe(state, {"cart": [{"id": "a", "quantity": quantity}]}, name="ReadCart", args={}, step=step)
    state.apply({"requirements_complete": True, "roles": plan()["roles"], "cart_projection": projection(step)}, step)


def complete_approval(state, *, step=3, value=None, identifier="approval", attempt="approval", **completion):
    state.apply({"requirements_complete": True, "roles": plan()["roles"], "procedure_actions": [{"identifier": attempt, "tool_name": "AskShopper", "args": {"message": "May I buy this exact cart?"}}]}, step - 1)
    observe(
        state, {"approved": True} if value is None else value,
        name="AskShopper", args={"message": "May I buy this exact cart?"},
        step=step, role={"role": "message", "procedure_id": attempt},
    )
    entry = {"identifier": identifier, "source_id": str(step), "path": ["approved"], **completion}
    state.apply({"requirements_complete": True, "roles": plan()["roles"], "cart_projection": projection(state.last_cart_source), "completed_procedures": [entry]}, step)


def test_unknown_tool_role_never_bypasses_terminal_validation():
    state = fresh_state(roles=[])
    observe(state, record())
    assert buy(state)[0] is False


@pytest.mark.parametrize("label", ["detail", "search", "procedure"])
def test_terminal_tool_cannot_be_relabeled_as_nonterminal(label):
    state = fresh_state(roles=[{"tool": "Finish", "role": label}])
    observe(state, record())
    assert buy(state)[0] is False


def test_shared_tool_selects_argument_specific_decline_role():
    state = fresh_state()
    assert state.role("Finish", {"mode": "decline"})["role"] == "decline"
    assert state.role("Finish", {"mode": "buy"})["role"] == "buy"
    assert state.role("Finish", {})["role"] == "unknown"


def test_missing_procedure_patch_retains_original_required_duty():
    state = fresh_state(procedures=[approval()])
    observe(state, record())
    state.apply({"requirements_complete": True, "roles": plan()["roles"]}, 1)
    assert "approval" in state.engine.procedures
    assert state.engine.procedures["approval"].required
    assert buy(state)[0] is False


@pytest.mark.parametrize("rewrite", [{"required": False}, {"repeat_on_change": False}, {"questions": 0}, {"depends_on": ["invented"]}])
def test_same_query_cannot_silently_relax_an_existing_procedure(rewrite):
    state = fresh_state(procedures=[approval()])
    observe(state, record())
    state.apply(plan(procedures=[approval(**rewrite)]), 1)
    assert state.procedure_specs["approval"] == approval()
    assert state.constraint_diagnostics
    assert buy(state)[0] is False


@pytest.mark.parametrize("replacement", [None, 1000])
def test_budget_refresh_cannot_erase_or_relax_original_budget(replacement):
    state = fresh_state()
    observe(state, record(price=110))
    state.apply(plan(budget=replacement), 1)
    assert state.plan["budget"] == 100
    assert any("budget" in message for message in state.constraint_diagnostics)
    assert buy(state)[0] is False


@pytest.mark.parametrize("rewrite", [{"field": "alternate color"}, {"hard": False}, {"value": "blue"}, {"item": "other"}])
def test_same_query_cannot_rewrite_constraint_identity_or_hardness(rewrite):
    state = fresh_state()
    observe(state, record(attributes={"color": "blue", "alternate color": "red"}))
    state.apply(plan(requirements=[requirement(**rewrite)]), 1)
    assert state.requirements["requested-color"] == requirement()
    assert state.constraint_diagnostics
    assert buy(state)[0] is False


def test_new_shopper_response_can_explicitly_change_budget():
    state = fresh_state()
    observe(state, {"revision": {"field": "budget", "value": 120, "action": "replace"}}, name="AskShopper", args={"message": "Can I spend more?"}, step=1)
    state.apply(plan(budget=120, rule_updates=[{"field": "budget", "source_id": "1", "quote": "120", "authority": {"source_id": "1", "path": ["revision"]}}]), 1)
    assert state.plan["budget"] == 120
    assert not state.constraint_diagnostics


def test_original_query_is_never_decline_evidence():
    state = fresh_state(coverage_complete=True, decline_evidence={"source_id": "query", "quote": "red", "total_path": ["total"], "has_more_path": ["has_more"], "seen_ids": ["a"]})
    observe(state, record(attributes={"color": "blue"}))
    assert state.guard("Finish", {"mode": "decline"}, steps_left=12)[0] is False


@pytest.mark.parametrize("total,more,seen_ids", [(1, True, ["a"]), (True, False, ["a"]), (2, False, ["a"]), (1, False, ["unseen"]), (1, False, ["a", "a"])])
def test_incomplete_or_untyped_coverage_is_not_a_proof(total, more, seen_ids):
    state = fresh_state(coverage_complete=True)
    observe(state, record(attributes={"color": "blue"}))
    state.sources["2"] = {"role": "environment", "value": {"total": total, "has_more": more}}
    proof = {"source_id": "2", "quote": "total", "total_path": ["total"], "has_more_path": ["has_more"], "seen_ids": seen_ids}
    # Duplicate identifiers are not evidence of additional observed products.
    if seen_ids == ["a", "a"]:
        state.sources["2"]["value"]["total"] = 2
    state.plan["decline_evidence"] = proof
    assert state.guard("Finish", {"mode": "decline"}, steps_left=12)[0] is False


def test_exhausted_observed_catalog_can_support_declining_all_failed_candidates():
    state = fresh_state(coverage_complete=True)
    observe(state, record(attributes={"color": "blue"}))
    certified_coverage(state, ["a"], source=2)
    assert state.guard("Finish", {"mode": "decline"}, steps_left=12)[0] is True


def test_old_raw_snapshot_does_not_revive_price_or_stock_after_change_event():
    state = fresh_state()
    observe(state, record())
    assert buy(state)[0] is True
    state.sources["2"] = {"role": "environment", "value": {"notice": "price and stock changed"}}
    state.apply(plan(changes=[{"source_id": "2", "quote": "price and stock changed"}]), 2)
    assert buy(state)[0] is False
    state.sync_records()
    assert buy(state)[0] is False
    observe(state, record(price=120, in_stock=False), step=3)
    state.apply(plan(), 3)
    assert buy(state)[0] is False
    result = state.engine.assess_cart([runtime.CartLine("a")], budget=100, unit="credits", expected_quantities={"1": 1})
    assert result.status == "fail"


def test_partial_fresh_price_does_not_refresh_stale_stock_or_attributes():
    state = fresh_state()
    observe(state, record())
    state.sources["2"] = {"role": "environment", "value": "The catalog changed."}
    state.apply(plan(changes=[{"source_id": "2", "quote": "catalog changed"}]), 2)
    observe(state, {"id": "a", "price": 80}, name="FindItems", args={"query": "a"}, step=3)
    state.apply(plan(), 3)
    assert buy(state)[0] is False


def test_approval_is_grounded_in_fresh_response_to_the_same_procedure():
    state = fresh_state(procedures=[approval()])
    observe(state, record())
    cart_observation(state)
    complete_approval(state)
    assert "approval" in state.engine.completed
    assert buy(state)[0] is True


def test_natural_language_approval_requires_explicit_grounded_interpretation():
    state = fresh_state(procedures=[approval()])
    observe(state, record())
    cart_observation(state)
    complete_approval(state, value={"value": "Yes, buy that exact cart."}, path=None, passed=True, quote="Yes, buy that exact cart.")
    assert "approval" in state.engine.completed
    assert buy(state)[0] is True


@pytest.mark.parametrize("value,completion", [({"approved": "true"}, {}), ({"approved": 1}, {}), ({"value": "I am uncertain."}, {"path": None, "passed": True, "quote": "yes"}), ({"value": "Yes."}, {"path": None, "passed": "true", "quote": "Yes."})])
def test_ambiguous_or_invented_approval_is_unknown(value, completion):
    state = fresh_state(procedures=[approval()])
    observe(state, record())
    cart_observation(state)
    complete_approval(state, value=value, **completion)
    assert "approval" not in state.engine.completed
    assert buy(state)[0] is False


def test_true_reply_to_another_procedure_does_not_complete_approval():
    state = fresh_state(procedures=[approval()])
    observe(state, record())
    cart_observation(state)
    complete_approval(state, attempt="different-procedure")
    assert "approval" not in state.engine.completed
    assert buy(state)[0] is False


def test_old_approval_cannot_be_replayed_after_cart_quantity_change():
    state = fresh_state(procedures=[approval()])
    observe(state, record(price=40))
    cart_observation(state)
    complete_approval(state)
    assert "approval" in state.engine.completed
    cart_observation(state, quantity=2, step=4)
    state.apply({"requirements_complete": True, "roles": plan()["roles"], "cart_projection": projection(4), "completed_procedures": [{"identifier": "approval", "source_id": "3", "path": ["approved"]}]}, 4)
    assert "approval" not in state.engine.completed


def test_unapproved_quantity_proposal_is_rejected_without_erasing_original_approval():
    state = fresh_state(procedures=[approval()], expected_quantities={"1": 2})
    observe(state, record(price=40))
    cart_observation(state, quantity=1)
    complete_approval(state)
    assert "approval" in state.engine.completed
    allowed, reason = buy(state, quantity=2)
    assert allowed is False
    assert "approval" in state.engine.completed
    assert state.cart[0].quantity == 1
    assert "procedure" in reason or "required" in reason or "approved snapshot" in reason


def test_unapproved_product_proposal_preserves_the_original_cart_approval():
    state = fresh_state(procedures=[approval()], candidate_items={"a": "1", "b": "1"})
    observe(state, record(price=40))
    observe(state, record(id="b", price=40), args={"id": "b"}, step=2)
    cart_observation(state, quantity=1, step=3)
    complete_approval(state, step=4)
    assert buy(state)[0] is True
    assert buy(state, id="b")[0] is False
    assert "approval" in state.engine.completed
    assert state.engine._cart_keys == {("a", "")}
    assert buy(state)[0] is True


def test_old_approval_cannot_be_replayed_after_requirement_revision():
    state = fresh_state(procedures=[approval()])
    observe(state, record())
    cart_observation(state)
    complete_approval(state)
    assert "approval" in state.engine.completed
    observe(state, {"value": "Please buy a blue item instead."}, name="AskShopper", args={"message": "Has the color changed?"}, step=4, role={"role": "message"})
    revised = requirement(value="blue", source_id="4", quote="blue")
    state.apply({"requirements_complete": True, "requirements": [revised], "roles": plan()["roles"], "cart_projection": projection(2), "completed_procedures": [{"identifier": "approval", "source_id": "3", "path": ["approved"]}]}, 4)
    assert "approval" not in state.engine.completed
    assert buy(state)[0] is False


def test_sku_bindings_validate_exact_variant_instead_of_parent_union():
    state = fresh_state(variant_bindings={"path": ["variants"], "sku_path": ["sku"], "attributes_path": ["attributes"], "price_path": ["price"], "stock_path": ["in_stock"]})
    observe(state, record(attributes={}, variants=[
        {"sku": "red-small", "attributes": {"color": "red"}, "price": 90, "in_stock": True},
        {"sku": "blue-large", "attributes": {"color": "blue"}, "price": 70, "in_stock": True},
    ]))
    assert buy(state, sku="blue-large")[0] is False
    assert buy(state, sku="unobserved")[0] is False
    assert buy(state, sku="red-small")[0] is True


@pytest.mark.parametrize("budget,allowed", [(100, True), (99.74, False)])
def test_voucher_rule_is_applied_to_actual_cart_before_budget_check(budget, allowed):
    state = fresh_state(budget=budget, voucher={"kind": "fixed", "discount": 5.75, "threshold": 100, "unit": "credits", "must_apply": True, "eligible_keys": [["a", ""]]})
    observe(state, record(price=105.50))
    assert buy(state)[0] is allowed


def test_voucher_threshold_unknown_or_ineligible_never_creates_a_discount():
    state = fresh_state(voucher={"kind": "fixed", "discount": 10, "threshold": 100, "unit": "credits", "must_apply": True, "eligible_keys": [["other", ""]]})
    observe(state, record(price=105))
    assert buy(state)[0] is False


def test_multi_item_terminal_bindings_keep_scopes_quantities_and_basket_total():
    basket_tool = tool(
        "FinishBasket", "Place the order and end the episode.",
        {"lines": {"type": "array", "items": {"type": "object", "properties": {"id": {"type": "string"}, "quantity": {"type": "integer"}}, "required": ["id", "quantity"]}}},
        ["lines"],
    )
    state = runtime.LivePlan("Buy one red item and two items with capacity 16. Use the same seller, at most 100 credits.", [*copy.deepcopy(TOOLS), basket_tool], "multi_optimizer")
    compiled = plan(
        requirements=[requirement(item="first"), requirement(id="requested-capacity", item="second", field="capacity", value=16, quote="capacity 16")],
        expected_quantities={"first": 1, "second": 2}, same_seller=True,
        candidate_items={"a": "first", "b": "second"},
    )
    compiled["roles"].append({"tool": "FinishBasket", "role": "buy", "lines_path": ["lines"], "id_path": ["id"], "quantity_path": ["quantity"]})
    state.apply(compiled, 0)
    observe(state, record(price=40))
    observe(state, record(id="b", attributes={"capacity": 16}, price=30), args={"id": "b"}, step=2)
    exact = {"lines": [{"id": "a", "quantity": 1}, {"id": "b", "quantity": 2}]}
    assert state.guard("FinishBasket", exact, steps_left=12)[0] is True
    assert state.guard("FinishBasket", {"lines": [{"id": "a", "quantity": 1}, {"id": "b", "quantity": 1}]}, steps_left=12)[0] is False
    assert state.guard("FinishBasket", {"lines": [{"id": "a", "quantity": 3}]}, steps_left=12)[0] is False
    observe(state, record(id="b", attributes={"capacity": 16}, price=30, seller="different seller"), args={"id": "b"}, step=3)
    assert state.guard("FinishBasket", exact, steps_left=12)[0] is False


def test_ranking_optimizes_only_hard_feasible_candidates_and_requires_coverage():
    state = fresh_state(criteria=[{"field": "@price", "direction": "min"}], candidate_items={"a": "1", "b": "1", "c": "1"})
    observe(state, record(price=90))
    observe(state, record(id="b", attributes={"color": "blue"}, price=1), args={"id": "b"}, step=2)
    observe(state, record(id="c", price=80), args={"id": "c"}, step=3)
    assert buy(state, id="b")[0] is False  # Best objective cannot cancel a hard color failure.
    assert buy(state, id="a")[0] is False  # Feasible, but inferior to the observed red candidate.
    assert buy(state, id="c")[0] is False  # Even the observed optimum needs scope coverage.
    certified_coverage(state, ["a", "b", "c"], source=4)
    assert buy(state, id="c")[0] is True


class RecordingProxy:
    """Strict fixture: every request is in-memory and unexpected inference fails."""

    def __init__(self, compiled, results, actor_calls=()):
        self.compiled = compiled
        self.results = list(results)
        self.actor_calls = list(actor_calls)
        self.environment_calls = []
        self.inference_calls = []
        self.timeout = 45

    def post(self, path, *, json_data):
        if path == "/environment/call":
            self.environment_calls.append(copy.deepcopy(json_data))
            assert self.results, "an environment action was replayed after the fixture finished"
            return self.results.pop(0)
        assert path == "/inference/chat/completions"
        self.inference_calls.append(copy.deepcopy(json_data))
        if json_data.get("response_format"):
            message = {"content": json.dumps(self.compiled)}
        else:
            assert self.actor_calls, "unexpected actor inference"
            message = {"tool_calls": self.actor_calls.pop(0)}
        return {"choices": [{"message": message}]}


def episode(*, finished=False):
    return {"environment": {"binding": {"opaque_episode": "offline"}, "policy_view": {"query": QUERY, "tools": copy.deepcopy(TOOLS), "opening": None, "max_steps": 8, "finished": finished}}}


def install_proxy(monkeypatch, compiled, results, actor_calls=()):
    proxy = RecordingProxy(compiled, results, actor_calls)
    monkeypatch.setattr(runtime, "ProxyClient", lambda **kwargs: proxy)
    return proxy


@pytest.mark.parametrize("family,first", [("single_precision", "ReadItem"), ("multi_optimizer", "CompareItems"), ("mixed_adaptive", "RefreshItem")])
def test_policy_queue_changes_the_actual_first_environment_action(monkeypatch, family, first):
    work = [
        {"kind": "retrieve", "tool_name": "FindItems", "args": {"query": "red"}},
        {"kind": "verify", "tool_name": "ReadItem", "args": {"id": "a"}},
        {"kind": "compare", "tool_name": "CompareItems", "args": {"id": "a"}},
        {"kind": "refresh", "tool_name": "RefreshItem", "args": {"id": "a"}},
    ]
    proxy = install_proxy(monkeypatch, plan(work=work), [{"observation": record(), "finished": True}])
    dialogue = runtime.run_episode(episode(), family)
    assert len(dialogue) == len(proxy.environment_calls) == 1
    assert proxy.environment_calls[0]["action"]["name"] == first
    assert proxy.environment_calls[0]["step"] == 1
    assert len(proxy.inference_calls) == 1  # The policy queue, not an actor prompt, selected it.


def test_one_environment_call_per_step_and_stop_immediately_when_finished(monkeypatch):
    work = [
        {"kind": "verify", "tool_name": "ReadItem", "args": {"id": "a"}},
        {"kind": "retrieve", "tool_name": "FindItems", "args": {"query": "red"}},
    ]
    proxy = install_proxy(monkeypatch, plan(work=work), [
        {"observation": record(), "finished": False},
        {"observation": {"results": [], "total": 0}, "finished": True},
    ])
    original_post = proxy.post

    def scripted_post(path, *, json_data):
        result = original_post(path, json_data=json_data)
        if path == "/environment/call" and len(proxy.environment_calls) == 1:
            # The first result invalidates optional alternatives; explicitly
            # choose the search again using the new observation.
            proxy.compiled = plan(work=[work[1]])
        return result

    monkeypatch.setattr(proxy, "post", scripted_post)
    dialogue = runtime.run_episode(episode(), "single_precision")
    assert len(dialogue) == 2
    assert [call["step"] for call in proxy.environment_calls] == [1, 2]
    assert [call["action"]["name"] for call in proxy.environment_calls] == ["ReadItem", "FindItems"]
    assert not proxy.results
    assert len(proxy.inference_calls) == 2


def test_actor_batch_is_reduced_to_one_action_and_never_runs_after_finish(monkeypatch):
    calls = [{"id": identifier, "type": "function", "function": {"name": "ReadItem", "arguments": json.dumps({"id": identifier})}} for identifier in ("a", "b")]
    proxy = install_proxy(monkeypatch, plan(), [{"observation": record(), "finished": True}], actor_calls=[calls])
    dialogue = runtime.run_episode(episode(), "single_precision")
    assert len(dialogue) == 1
    assert len(proxy.environment_calls) == 1
    assert proxy.environment_calls[0]["action"]["args"] == {"id": "a"}


def test_ambiguous_environment_response_only_redelivers_the_identical_envelope(monkeypatch):
    compiled = plan(work=[{"kind": "verify", "tool_name": "ReadItem", "args": {"id": "a"}}])
    proxy = install_proxy(monkeypatch, compiled, [None, None, None])
    with pytest.raises(RuntimeError, match="ambiguous environment result"):
        runtime.run_episode(episode())
    assert len(proxy.environment_calls) == 3
    assert all(call == proxy.environment_calls[0] for call in proxy.environment_calls)


def test_already_finished_episode_makes_no_proxy_or_inference_call(monkeypatch):
    def forbidden_proxy(**kwargs):
        pytest.fail("a finished policy must return before constructing the proxy")
    monkeypatch.setattr(runtime, "ProxyClient", forbidden_proxy)
    assert runtime.run_episode(episode(finished=True)) == []
