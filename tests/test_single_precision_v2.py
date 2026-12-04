"""Independent FSM acceptance traces and verification invariants, entirely offline."""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest

from test_independent_family_contracts import LINE, World, TraceProxy, product, single_request


SOURCE = Path(__file__).resolve().parents[1] / "implementations/single_precision/agent.py"


@pytest.fixture
def agent(monkeypatch):
    for name in ("INFERENCE_PROVIDER", "ORO_MINER_MODEL_PIN", "SANDBOX_MODEL"):
        monkeypatch.delenv(name, raising=False)
    name = "single_fsm_acceptance_source"
    spec = importlib.util.spec_from_file_location(name, SOURCE)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def execute(agent, monkeypatch, world, mutator=None, proxy_type=TraceProxy):
    proxy = proxy_type("single_precision", world, compiled_mutator=mutator)
    monkeypatch.setattr(agent, "ProxyClient", lambda **kwargs: proxy)
    events = []
    dialogue = agent.run_episode(world.episode(), telemetry=events)
    return proxy, dialogue, events


@pytest.mark.parametrize("limit", [None, "absent"])
def test_unstated_question_quota_still_allows_required_approval(agent, monkeypatch, limit):
    world = World(approval=True, replies=["Yes."])
    def modify(contract):
        if limit == "absent":
            contract["rules"].pop("questions_limit")
        else:
            contract["rules"]["questions_limit"] = None
    execute(agent, monkeypatch, world, modify)
    assert world.purchases and world.reply_count == 1


@pytest.mark.parametrize("voucher,budget,allowed", [
    ({"kind": "fixed", "discount": 10, "threshold": 100, "unit": "credits"}, 90, True),
    ({"kind": "fixed", "discount": 10, "threshold": 100, "strict_threshold": True, "must_apply": True, "unit": "credits"}, 100, False),
    ({"kind": "percent", "discount": 20, "threshold": 0, "cap": 5, "unit": "credits"}, 95, True),
    ({"kind": "percent", "discount": 20, "threshold": 0, "cap": 2, "unit": "credits"}, 95, False),
    ({"kind": "percent", "discount": 101, "threshold": 0, "unit": "credits"}, 100, False),
    ({"kind": "fixed", "discount": 20, "threshold": 0, "eligible_keys": [["other", ""]], "must_apply": True, "unit": "credits"}, 100, False),
    ({"kind": "fixed", "discount": 20, "threshold": 0, "eligible_keys": [["a", ""]], "must_apply": True, "unit": "credits"}, 80, True),
])
def test_actual_voucher_flags_change_affordability_without_weakening_them(agent, monkeypatch, voucher, budget, allowed):
    quote = "Use the supplied voucher."
    world = World(products=[product(price=100)], budget=budget, query_extra=quote)
    def modify(contract):
        contract["rules"]["voucher"] = {**voucher, "quote": quote}
    execute(agent, monkeypatch, world, modify)
    assert bool(world.purchases) is allowed


@pytest.mark.parametrize("stock,allowed", [(1, False), (2, True), (3, True)])
def test_same_sku_allocations_use_aggregate_stock_across_requested_items(agent, monkeypatch, stock, allowed):
    world = World(products=[product(stock=stock)], generic=True, quantity=2)
    def modify(contract):
        first = contract["items"][0]
        first["quantity"] = 1
        second = copy.deepcopy(first)
        second["id"] = "2"
        for condition in second["constraints"]:
            condition["id"] += ":2"
        contract["items"].append(second)
    execute(agent, monkeypatch, world, modify)
    assert bool(world.purchases) is allowed
    if allowed:
        assert sum(line["quantity"] for line in world.purchases[0]["lines"]) == 2


@pytest.mark.parametrize("variant_price,variant_stock,allowed", [(25, True, True), (101, True, False), (25, False, False)])
def test_exact_variant_offer_overrides_parent_offer(agent, monkeypatch, variant_price, variant_stock, allowed):
    value = product(price=1, variants=[{"sku": "red-pack", "attributes": {"color": "red"}, "price": variant_price, "currency": "credits", "in_stock": variant_stock}])
    world = World(products=[value])
    class VariantProxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if "listing" in context:
                return {"relations": [{"item": "1", "id": "a", "sku": "red-pack", "member": True, "preserved_qualifiers": True, "contradictions": [], "evidence": [{"path": ["title"], "quote": value["title"]}], "values": []}]}
            return super().output(payload)
    execute(agent, monkeypatch, world, proxy_type=VariantProxy)
    assert bool(world.purchases) is allowed
    if allowed:
        assert world.purchases[0]["lines"][0]["sku"] == "red-pack"


def make_machine(agent, monkeypatch):
    monkeypatch.setattr(agent, "ProxyClient", lambda **kwargs: None)
    machine = agent.VerificationFSM(World().episode(), agent.InferenceModelPolicy(), [])
    return machine


def test_observed_conversion_and_number_format_are_required_for_numeric_equivalence(agent, monkeypatch):
    machine = make_machine(agent, monkeypatch)
    item = {"id": "1", "quantity": 1}
    condition = {"id": "length", "field": "length", "op": "ge", "value": 10, "unit": "large-unit"}
    listing = agent.Listing("a", "", "listing", "", {"length": {"value": "1,200", "unit": "small-unit"}}, 1, "credits", True, "S", {}, 1)
    assert machine.condition(item, condition, listing) == "unknown"
    evidence = {"conversion": {"from": "small-unit", "to": "large-unit", "factor": .01}, "format": {"decimal_separator": ".", "group_separator": ","}}
    machine.adopt_numeric_evidence(evidence, [{"source": "1", "path": ["conversion"]}], [{"source": "1", "path": ["format"]}], source="1")
    assert machine.condition(item, condition, listing) == "pass"
    listing.attributes["length"]["value"] = "12,00"
    assert machine.condition(item, condition, listing) == "unknown"


def test_unrelated_missing_property_does_not_erase_a_proven_hard_failure(agent, monkeypatch):
    machine = make_machine(agent, monkeypatch)
    item = {"id": "1", "quantity": 1, "generic": True, "constraints": [
        {"id": "capacity", "field": "capacity", "op": "ge", "value": 8, "hard": True},
        {"id": "unknown", "field": "unobserved", "op": "eq", "value": True, "hard": True},
    ]}
    listing = agent.Listing("a", "", "listing", "", {"capacity": 2}, 10, "credits", True, "S", {}, 1)
    result = machine.check(item, listing)
    assert result["conditions"] == {"capacity": "fail", "unknown": "unknown", "stock": "pass", "membership": "pass"}
    assert result["status"] == "fail"


def test_actual_reference_record_changes_only_its_dependent_check(agent, monkeypatch):
    machine = make_machine(agent, monkeypatch)
    listing = agent.Listing("a", "", "listing", "", {"capacity": 12}, 10, "credits", True, "S", {}, 1)
    reference = agent.Listing("ref", "", "reference", "", {"capacity": 10}, 10, "credits", True, "S", {}, 1)
    condition = {"id": "capacity", "field": "capacity", "op": "ge", "reference": {"id": "ref", "field": "capacity"}}
    assert machine.condition({"id": "1"}, condition, listing) == "unknown"
    machine.listings[reference.key] = reference
    assert machine.condition({"id": "1"}, condition, listing) == "pass"
    reference.attributes["capacity"] = 15
    assert machine.condition({"id": "1"}, condition, listing) == "fail"


def test_observed_store_profile_changes_inspection_order_without_changing_conditions(agent, monkeypatch):
    machine = make_machine(agent, monkeypatch)
    machine.items = {"1": {"id": "1", "constraints": [{"id": "x", "field": "desired", "value": "yes"}]}}
    machine.summaries = {"first": {"category": "A"}, "second": {"category": "B"}}
    unchanged = copy.deepcopy(machine.items)
    machine.profile = {"label": "A", "categories": {"A": 3}, "confidence": 1}
    assert machine.inspection_order(["first", "second"]) == ["first", "second"]
    machine.profile = {"label": "mixed", "categories": {"A": 2, "B": 1}, "confidence": 2/3}
    assert machine.inspection_order(["first", "second"]) == ["second", "first"]
    assert machine.items == unchanged


@pytest.mark.parametrize("text", ["unsupported/reference", ""])
def test_reference_model_variable_does_not_pin_current_agent(agent, monkeypatch, text):
    monkeypatch.setenv("SANDBOX_MODEL", text)
    world = World()
    proxy, _, _ = execute(agent, monkeypatch, world)
    assert world.purchases
    assert {row["model"] for row in proxy.requests} == {agent.InferenceModelPolicy.LIGHT}


@pytest.mark.parametrize("key,value", [("INFERENCE_PROVIDER", "unsupported"), ("ORO_MINER_MODEL_PIN", "unsupported/model")])
def test_explicit_unsupported_configuration_has_no_proxy_construction(agent, monkeypatch, key, value):
    monkeypatch.setenv(key, value)
    monkeypatch.setattr(agent, "ProxyClient", lambda **kwargs: pytest.fail("must reject before client construction"))
    events = []
    assert agent.run_episode(World().episode(), telemetry=events) == []
    assert events[-1]["outcome"] == "inference_configuration_unresolved"


class Replies:
    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []
        self.timeout = 1

    def post_verbose(self, path, *, json_data):
        self.requests.append(copy.deepcopy(json_data))
        result = self.replies.pop(0)
        return result if hasattr(result, "data") else SimpleNamespace(data=result, error=None)


def completed(cost=0, **changes):
    return {"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}], "usage": {"cost": cost}, **changes}


def extract(agent, policy, proxy, task="single.request", purpose="extract"):
    return policy.extract(proxy, task, {}, agent.time.monotonic()+270, lambda *args, **kwargs: None, purpose=purpose)


@pytest.mark.parametrize("rejection_cost", [None, 0])
def test_definite_rejection_separates_dispatch_certainty_from_missing_billing(agent, rejection_cost):
    policy = agent.InferenceModelPolicy()
    body = {"error": {"code": 429}}
    if rejection_cost is not None:
        body["usage"] = {"cost": rejection_cost}
    rejected = Replies([SimpleNamespace(data=body, error=None), completed()])
    assert extract(agent, policy, rejected) == {}
    assert policy.indeterminate_dispatches == 0
    # A definite rejection does not supply a bill. Only the explicit cost
    # control keeps the optional specialist eligible after this response.
    assert (policy.SPECIALIST in policy.chain("reply")) is (rejection_cost is not None)
    assert policy.rejected_missing_cost == int(rejection_cost is None)
    ambiguous = Replies([SimpleNamespace(data=None, error={"status": 503}), completed()])
    assert extract(agent, policy, ambiguous) == {}
    assert policy.SPECIALIST not in policy.chain("reply")


def test_success_without_cost_remains_unknown_and_blocks_optional_specialist(agent):
    policy = agent.InferenceModelPolicy()
    proxy = Replies([{"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}]}])
    assert extract(agent, policy, proxy) == {}
    assert policy.success_without_cost == 1 and policy.reported_cost == 0
    assert policy.SPECIALIST not in policy.chain("reply")


@pytest.mark.parametrize("status", [400, 402, 403, 404, 422])
def test_schema_quarantine_is_task_shape_specific(agent, status):
    policy = agent.InferenceModelPolicy()
    proxy = Replies([{"error": {"code": status}}, completed(), completed()])
    assert extract(agent, policy, proxy, "single.observe") == {}
    assert extract(agent, policy, proxy, "single.request") == {}
    assert [row["model"] for row in proxy.requests] == [policy.LIGHT, policy.FALLBACK, policy.LIGHT]


@pytest.mark.parametrize("unsafe", [
    completed(model="other/model"),
    {"choices": [{"message": {"content": "{}", "reasoning": "unwanted"}}], "usage": {"cost": 0}},
    {"choices": [{"message": {"content": "{}", "refusal": "refused"}}], "usage": {"cost": 0}},
    {"choices": [{"message": {"content": "{}"}, "finish_reason": "length"}], "usage": {"cost": 0}},
])
def test_unsafe_inference_output_never_becomes_a_usable_extraction(agent, unsafe):
    policy = agent.InferenceModelPolicy()
    proxy = Replies([unsafe, completed()])
    assert extract(agent, policy, proxy) == {}
    assert len(proxy.requests) == 2
    for request in proxy.requests:
        assert request["reasoning"] == policy.OPENROUTER_CONTROLS[request["model"]]
        assert "temperature" not in request


def test_actual_usage_is_recorded_without_prompt_or_reply_contents(agent):
    policy = agent.InferenceModelPolicy()
    proxy = Replies([completed(cost=.003, usage={"cost": .003, "prompt_tokens": 30, "completion_tokens": 4, "prompt_tokens_details": {"cached_tokens": 20}, "completion_tokens_details": {"reasoning_tokens": 0}})])
    events = []
    assert policy.extract(proxy, "single.request", {"private": "do not log this"}, agent.time.monotonic()+270, lambda event, **values: events.append({"event": event, **values})) == {}
    event = next(row for row in events if row["event"] == "inference")
    assert (event["prompt_tokens"], event["completion_tokens"], event["cached_tokens"], event["reasoning_tokens"]) == (30, 4, 20, 0)
    assert event["cost_usd"] == "0.003" and event["elapsed_seconds"] >= 0
    assert "do not log this" not in json.dumps(events)


@pytest.mark.parametrize("voucher", [
    {"kind": "fixed", "discount": 0, "threshold": -1},
    {"kind": "percent", "discount": 101, "threshold": 1000},
    {"kind": "fixed", "discount": 0, "threshold": 1000, "cap": -1},
    {"kind": "fixed", "discount": -1, "threshold": 1000},
    {"kind": "unknown", "discount": 0, "threshold": 1000},
])
def test_invalid_voucher_is_rejected_even_when_its_threshold_would_not_trigger(agent, monkeypatch, voucher):
    quote = "Use exactly these voucher terms "+json.dumps(voucher)
    world = World(query_extra=quote)
    execute(agent, monkeypatch, world, lambda contract: contract["rules"].update(voucher={**voucher, "unit": "credits", "quote": quote}))
    assert not world.purchases


@pytest.mark.parametrize("wrong_scope", [False, True])
def test_custom_nested_quote_scope_cannot_cache_an_unrequested_other_basket(agent, monkeypatch, wrong_scope):
    class NestedWorld(World):
        def __init__(self):
            super().__init__(products=[product("a", price=30), product("b", price=20)], quote=True)
            definition = next(row["function"] for row in self.tools if row["function"]["name"] == "QuoteCart")
            definition["parameters"] = {"type": "object", "properties": {"order": {"type": "object", "properties": {"lines": {"type": "array", "items": LINE}}, "required": ["lines"], "additionalProperties": False}}, "required": ["order"], "additionalProperties": False}
            self.nested_requests = []

        def respond(self, envelope):
            if envelope["action"]["name"] != "QuoteCart":
                return super().respond(envelope)
            self.nested_requests.append(copy.deepcopy(envelope))
            adapted = copy.deepcopy(envelope)
            adapted["action"]["args"] = {"lines": copy.deepcopy(envelope["action"]["args"]["order"]["lines"])}
            result = super().respond(adapted)
            if wrong_scope:
                actual = adapted["action"]["args"]["lines"][0]["id"]
                other = "b" if actual == "a" else "a"
                result["observation"]["lines"] = [{"id": other, "sku": "", "quantity": 1}]
                result["observation"]["total"] = 20 if other == "b" else 30
                self.observations[-1] = copy.deepcopy(result["observation"])
            return result

    world = NestedWorld()
    def modify(contract):
        tool = next(row for row in contract["tools"] if row["role"] == "quote")
        tool["paths"]["lines"] = ["order", "lines"]
    execute(agent, monkeypatch, world, modify)
    assert bool(world.purchases) is not wrong_scope
    assert world.nested_requests


def test_nonverbose_no_receipt_remains_an_indeterminate_dispatch(agent):
    class OldInterface:
        def __init__(self):
            self.requests = []
            self.timeout = 1

        def post(self, path, *, json_data):
            self.requests.append(copy.deepcopy(json_data))
            return None if len(self.requests) == 1 else completed()
    policy = agent.InferenceModelPolicy()
    proxy = OldInterface()
    assert extract(agent, policy, proxy) == {}
    assert policy.indeterminate_dispatches == 1
    assert policy.SPECIALIST not in policy.chain("reply")


def test_read_tool_cannot_be_promoted_into_shopper_approval_authority(agent, monkeypatch):
    world = World(approval=True)
    def modify(contract):
        duty = contract["procedures"][0]
        duty.update(tool="ReadItem", args={"id": "a"})
    execute(agent, monkeypatch, world, modify)
    assert not world.purchases
    assert not any(row["name"] == "AskShopper" for row in world.calls)


def test_required_pre_read_is_not_satisfied_by_a_shopper_message(agent, monkeypatch):
    world = World(query_extra="Read item a before searching.")
    def modify(contract):
        contract["procedures"] = [{"id": "read-first", "tool": "AskShopper", "args": {"message": "Ready"}, "when": "before_search", "quote": "Read item a before searching", "dependencies": [], "expects_reply": False}]
    execute(agent, monkeypatch, world, modify)
    assert not world.purchases and not world.calls


@pytest.mark.parametrize("mode,allowed", [("complete", True), ("missing", False), ("repeated", False), ("changed_total", False), ("changed_scope", False)])
def test_actual_cursor_pages_need_stable_scope_total_and_reconciled_observed_union(agent, monkeypatch, mode, allowed):
    class PagedWorld(World):
        def __init__(self):
            super().__init__(products=[product("a", price=20), product("b", price=10), product("c", price=30)], optimize=True)
            self.tools[0]["function"]["parameters"]["properties"]["cursor"] = {"type": "string"}

        def respond(self, envelope):
            response = super().respond(envelope)
            if envelope["action"]["name"] != "FindItems":
                return response
            args = envelope["action"]["args"]
            index = int(args.get("cursor", "0"))
            raw = {"items": [{"id": self.products[index]["id"], "title": self.products[index]["title"]}], "total": len(self.products), "has_more": index < len(self.products)-1, "scope": copy.deepcopy(args)}
            if raw["has_more"] and mode != "missing":
                raw["next_cursor"] = "1" if mode == "repeated" else str(index+1)
            if index == 1 and mode == "changed_total":
                raw["total"] += 1
            if index == 1 and mode == "changed_scope":
                raw["scope"]["query"] = "different catalogue"
            response["observation"] = raw
            self.observations[-1] = copy.deepcopy(raw)
            return response

    class PageProxy(TraceProxy):
        def output(self, payload):
            result = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "query" in context and "tools" in context:
                next(row for row in result["tools"] if row["role"] == "search")["paths"]["cursor"] = ["cursor"]
            if "observation" in context and context.get("tool", {}).get("name") == "FindItems" and "coverage" in result:
                result["coverage"].update(next_path=["next_cursor"], args_path=["scope"])
            return result

    world = PagedWorld()
    execute(agent, monkeypatch, world, proxy_type=PageProxy)
    assert bool(world.purchases) is allowed
    if allowed:
        assert world.purchases[0]["lines"][0]["id"] == "b"
        assert [row["args"].get("cursor") for row in world.calls if row["name"] == "FindItems"] == [None, "1", "2"]
    else:
        assert not any(row["name"] == "Finish" for row in world.calls)


def test_context_estimate_reserves_output_without_claiming_actual_usage(agent, monkeypatch):
    policy = agent.InferenceModelPolicy()
    monkeypatch.setattr(policy, "MODEL_CONTEXT", {model: 100 for model in policy.OPENROUTER_CONTROLS})
    proxy = Replies([])
    events = []
    result = policy.extract(proxy, "single.request", {"required": "evidence"}, agent.time.monotonic()+270, lambda event, **values: events.append({"event": event, **values}))
    assert result is None and not proxy.requests
    budgets = [row for row in events if row["event"] == "context_budget"]
    assert budgets and all(row["allowed"] is False and row["requested_output_token_reserve"] > 0 for row in budgets)
    assert all("prompt_tokens" not in row for row in budgets)


def test_indispensable_oversize_evidence_is_not_silently_truncated(agent):
    policy = agent.InferenceModelPolicy()
    proxy = Replies([])
    events = []
    assert policy.extract(proxy, "single.request", {"required": "x"*360001}, agent.time.monotonic()+270, lambda event, **values: events.append({"event": event, **values})) is None
    assert not proxy.requests and events[0]["reason"] == "indispensable_task_context_exceeds_byte_budget"


@pytest.mark.parametrize("prefix", ["<think>private content</think>", "<analysis>private content</analysis>"])
def test_observed_thinking_prefix_globally_quarantines_model(agent, prefix):
    policy = agent.InferenceModelPolicy()
    proxy = Replies([{"choices": [{"message": {"content": prefix+"{}"}}], "usage": {"cost": 0}}, completed()])
    assert extract(agent, policy, proxy) == {}
    assert policy.LIGHT in policy.quarantined
    assert policy.LIGHT not in policy.chain("reply")
