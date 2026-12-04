"""Desired behavior and adversarial boundaries for the repaired precision FSM."""
import copy
import importlib.util
import json
from pathlib import Path
import sys

import pytest
from test_independent_family_contracts import World, TraceProxy, product, single_request
from round4_cart_world import CartWorld, StockProxy, cart_contract


@pytest.fixture
def agent(monkeypatch):
    for key in ("ORO_MINER_MODEL_PIN", "INFERENCE_PROVIDER"):
        monkeypatch.delenv(key, raising=False)
    path = Path(__file__).resolve().parents[1] / "implementations/single_precision/agent.py"
    spec = importlib.util.spec_from_file_location("single_remediation_v3", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def run(agent, monkeypatch, world, mutate=None, proxy=TraceProxy):
    client = proxy("single_precision", world, compiled_mutator=mutate)
    monkeypatch.setattr(agent, "ProxyClient", lambda **kw: client)
    events = []
    agent.run_episode(world.episode(), telemetry=events)
    return client, events


@pytest.mark.parametrize("mode,allowed", [("offset", True), ("period", True), ("invented", False), ("unknown", False), ("incomplete", False)])
def test_source_derived_ledger_never_drops_missing_obligation(agent, monkeypatch, mode, allowed):
    world = World()
    def mutate(c):
        quote = world.query.rstrip()
        c["clauses"] = [{"span": [1, len(quote)], "quote": quote, "kind": "hard", "targets": ["1", "color", "budget", "stock", "steps", "questions_limit"]}]
        if mode == "period":
            c["clauses"][0]["quote"] = quote[:-1]
        if mode == "invented":
            c["clauses"][0]["quote"] = "invented"
        if mode == "unknown":
            c["clauses"][0]["targets"] = ["absent"]
        if mode == "incomplete":
            c["coverage_complete"] = False
    _, events = run(agent, monkeypatch, world, mutate)
    assert bool(world.purchases) is allowed
    assert any(e["event"] == "episode" for e in events)


@pytest.mark.parametrize("field", ["constraints", "procedures", "objective", "searches", "choice_groups"])
def test_null_request_is_reextracted_not_silently_removed(agent, monkeypatch, field):
    world = World(approval=True)
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "query" in context and "tools" in context and not context.get("previous_output"):
                (value["items"][0] if field == "constraints" else value)[field] = None
            return value
    client, _ = run(agent, monkeypatch, world, proxy=Proxy)
    assert world.purchases
    assert any("previous_output" in json.loads(p["messages"][-1]["content"]) for p in client.requests)
    assert world.reply_count == 1


def test_unrepaired_null_constraints_never_buy_blue_for_red(agent, monkeypatch):
    world = World(products=[product(color="blue")])
    _, events = run(agent, monkeypatch, world, lambda c: c["items"][0].update(constraints=None))
    assert not world.purchases
    assert any(e.get("event") == "episode" and e.get("outcome") == "unresolved" for e in events)


@pytest.mark.parametrize("declared,allowed", [(True, True), (False, False)])
def test_error_no_order_contract_precedes_uncertainty_latch(agent, monkeypatch, declared, allowed):
    class ErrorWorld(CartWorld):
        def respond(self, envelope):
            result = super().respond(envelope)
            if isinstance(result.get("observation"), dict) and result["observation"].get("error"):
                result["observation"].pop("recoverable", None)
                self.observations[-1] = copy.deepcopy(result["observation"])
                self.results[-1] = copy.deepcopy(result)
            return result
    world = ErrorWorld("purchase_rejection")
    text = "The error field means no order was placed."
    if declared:
        next(t["function"] for t in world.tools if t["function"]["name"] == "Finish")["description"] += " "+text
    def mutate(c):
        cart_contract("single_precision", world, c)
        next(t for t in c["tools"] if t["role"] == "buy")["result_contract"] = {"quote": text, "refusal_path": ["error"]}
    run(agent, monkeypatch, world, mutate, StockProxy)
    assert bool(world.successful_orders) is allowed
    assert len(world.failed_orders) == 1
    if allowed:
        assert world.successful_orders[-1][0]["id"] == "b" and world.reply_count == 2


@pytest.mark.parametrize("description", ["Order a single exact listing.", "Order exactly 1 unit.", "Order this listing; quantity is always 1."])
def test_single_unit_equivalent_order_wordings(agent, monkeypatch, description):
    world = World()
    f = next(t["function"] for t in world.tools if t["function"]["name"] == "Finish")
    f["description"] = description
    for key in ("quantity", "lines"):
        f["parameters"]["properties"].pop(key)
    def mutate(c):
        next(t for t in c["tools"] if t["role"] == "buy")["paths"] = {"id": ["id"], "sku": ["sku"]}
    run(agent, monkeypatch, world, mutate)
    assert world.purchases


@pytest.mark.parametrize("description,effect", [("Respond to the shopper.", "message"), ("Contact the merchant.", "read"), ("Search products to add to the cart.", "read"), ("Get product details. Check these before you add an item to the cart.", "read"), ("Search products and add the chosen one to the cart.", "cart"), ("Search products. Add them to the cart.", "cart"), ("Search products and buy the selected one.", "terminal")])
def test_truthful_capability_effect_over_incidental_words(agent, monkeypatch, description, effect):
    monkeypatch.setattr(agent, "ProxyClient", lambda **kw: None)
    m = agent.VerificationFSM(World().episode(), agent.InferenceModelPolicy(), [])
    m.schemas["neutral"] = {"description": description}
    assert m.effect("neutral", {"message": "Question?"}) == effect


@pytest.mark.parametrize("description,allowed", [("Read one product's current full attributes and purchasable variants.", True), ("Read one product's current full attributes and purchasable variants; the event invalidates these values.", False)])
def test_repeated_notice_requires_actual_freshness_not_blanket_same_step(agent, monkeypatch, description, allowed):
    class EventWorld(World):
        def respond(self, envelope):
            result = super().respond(envelope)
            if envelope["action"]["name"] == "ReadItem":
                result["observation"]["event"] = "Current prices or stock changed." if allowed else "This event invalidates these values."
                self.observations[-1] = copy.deepcopy(result["observation"])
                self.results[-1] = copy.deepcopy(result)
            return result
    world = EventWorld()
    world.tools[1]["function"]["description"] = description
    run(agent, monkeypatch, world)
    assert bool(world.purchases) is allowed
    if allowed:
        assert world.read_counts["a"] <= 3


@pytest.mark.parametrize("values,allowed", [([12], True), ([12, 12], True), ([12, 20], False)])
def test_reference_variants_need_agreement_or_an_exact_sku(agent, monkeypatch, values, allowed):
    row = product("ref", kind="reference")
    row["variants"] = [{"sku": str(i), "attributes": {"capacity": v}, "price": 30, "currency": "credits", "in_stock": True} for i, v in enumerate(values)]
    phrase = "Match the reference capacity."
    world = World(products=[product(), row], constraints=[{"id": "capacity", "field": "capacity", "op": "eq", "value": 12, "hard": True, "unit": "", "quote": phrase, "reference": {"id": "ref", "field": "capacity"}}], query_extra=phrase)
    run(agent, monkeypatch, world)
    assert bool(world.purchases) is allowed
    assert world.read_counts["ref"] <= 2


@pytest.mark.parametrize("description", ["Returns all matching products.", "Returns every matching item."])
def test_matching_scope_enumeration_is_supported(agent, monkeypatch, description):
    world = World(products=[product(price=150)])
    world.tools[0]["function"]["description"] = description
    run(agent, monkeypatch, world)
    assert world.finished and not world.purchases


def test_empty_pinned_route_is_diagnostic_not_index_error(agent, monkeypatch):
    monkeypatch.setenv("ORO_MINER_MODEL_PIN", agent.InferenceModelPolicy.LIGHT)
    p = agent.InferenceModelPolicy()
    p.quarantined.add(p.LIGHT)
    events = []
    assert p.extract(None, "single.request", {"query": "x"}, agent.time.monotonic()+50, lambda event, **kw: events.append((event, kw))) is None
    assert p.calls == 0 and events[0][1]["reason"] == "no_approved_model_route"


@pytest.mark.parametrize("operator", ["<", ">=", "|", "&", "+", "-"])
def test_uncovered_operator_is_not_harmless_punctuation(agent, monkeypatch, operator):
    world = World()
    world.query += " Preserve capacity "+operator+" 8."
    start = world.query.index(operator)
    def mutate(c):
        c["clauses"] = [{"span": [0, start], "quote": world.query[:start], "kind": "hard", "targets": ["1", "color", "budget"]}, {"span": [start+len(operator), len(world.query)], "quote": world.query[start+len(operator):], "kind": "hard", "targets": ["1"]}]
    run(agent, monkeypatch, world, mutate)
    assert not world.calls


@pytest.mark.parametrize("quantity,allowed", [(1, True), (2, False)])
def test_no_quantity_cart_requires_single_unit_and_actual_cart_reconciliation(agent, monkeypatch, quantity, allowed):
    class UnitWorld(CartWorld):
        def respond(self, envelope):
            if envelope["action"]["name"] == "AddToCart":
                args = envelope["action"]["args"]
                assert "quantity" not in args
                self.cart_lines = [{"id": args["id"], "sku": args.get("sku", ""), "quantity": 1}]
                return self.record_custom(envelope, {"lines": [{"id": args["id"], "sku": args.get("sku", "")}], "changed": True})
            result = super().respond(envelope)
            if envelope["action"]["name"] == "ReadCart":
                for row in result["observation"]["lines"]:
                    row.pop("quantity", None)
                self.observations[-1] = copy.deepcopy(result["observation"])
                self.results[-1] = copy.deepcopy(result)
            return result
    world = UnitWorld("stable")
    world.quantity = quantity
    world.query = world.query.replace("one red widget", str(quantity)+" red widgets")
    add = next(t["function"] for t in world.tools if t["function"]["name"] == "AddToCart")
    add["description"] = "Add a specific variant to the cart."
    add["parameters"]["properties"].pop("quantity")
    add["parameters"]["required"].remove("quantity")
    def mutate(c):
        cart_contract("single_precision", world, c)
        next(t for t in c["tools"] if t["role"] == "cart_add")["paths"].pop("quantity")
    run(agent, monkeypatch, world, mutate, StockProxy)
    assert bool(world.successful_orders) is allowed
    if allowed:
        assert sum(a["name"] == "ReadCart" for a in world.calls) >= 2
    else:
        assert not any(a["name"] == "AddToCart" for a in world.calls)


def test_hidden_need_beyond_two_decoy_fields_can_use_remaining_question(agent, monkeypatch):
    rows = [product("a"), product("b", color="blue")]
    rows[0]["attributes"].update(ports=2, wifi_standard=5)
    rows[1]["attributes"].update(ports=4, wifi_standard=6)
    world = World(products=rows, constraints=[])
    world.query = "Buy one widget within 100 credits. Use at most three questions."
    world.shopper = lambda message: "I require wifi_standard 6." if "wifi_standard" in message else "No preference."
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "question" in context and "reply" in context and context["question"].get("field"):
                field = context["question"]["field"]
                changes = [{"action": "add", "target": "new:1:wifi_standard", "field": "wifi_standard", "op": "eq", "value": 6, "hard": True, "unit": "", "quote": "I require wifi_standard 6."}] if field == "wifi_standard" else []
                return {"answers": [], "changes": changes, "conditions": [], "no_preference": field != "wifi_standard"}
            return value
    run(agent, monkeypatch, world, lambda c: c["rules"].update(questions_limit=3), Proxy)
    assert world.purchases[0]["lines"][0]["id"] == "b"
    assert world.reply_count == 3


def test_message_wrapper_is_not_replayed_as_nested_revision_after_price_change(agent, monkeypatch):
    class WrapperWorld(World):
        def respond(self, envelope):
            value = super().respond(envelope)
            if envelope["action"]["name"] == "AskShopper":
                value["observation"] = {"reply": "Yes."}
                self.observations[-1] = copy.deepcopy(value["observation"])
                self.results[-1] = copy.deepcopy(value)
                if self.reply_count == 1:
                    self.products[0]["price"] = 31
            return value
    world = WrapperWorld(approval=True)
    world.query = world.query.replace("four questions", "two questions")
    quote = "The reply field contains the fresh statement from the actual shopper."
    world.tools[2]["function"]["description"] += " "+quote
    def mutate(c):
        c["rules"]["questions_limit"] = 2
        next(t for t in c["tools"] if t["role"] == "message")["result_contract"] = {"quote": quote, "shopper_quote": quote, "shopper_path": ["reply"]}
    run(agent, monkeypatch, world, mutate)
    assert world.purchases and world.reply_count == 2


@pytest.mark.parametrize("declared,allowed", [(True, True), (False, False)])
def test_only_declared_invariant_parent_fact_reaches_variant(agent, monkeypatch, declared, allowed):
    row = product()
    row["attributes"]["model"] = "M"
    row["variants"] = [{"sku": "R", "attributes": {"color": "red", "capacity": 12}, "price": 30, "currency": "credits", "in_stock": True}]
    world = World(products=[row], constraints=[{"id": "model", "field": "model", "op": "eq", "value": "M", "unit": "", "hard": True, "exact": True, "quote": "model M"}], query_extra="Require model M.")
    quote = "The model field is invariant across all variants."
    if declared:
        world.tools[1]["function"]["description"] += " "+quote
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "tool" in context and "observation" in context:
                for binding in value.get("records", []):
                    binding["shared_attributes"] = {"model": {"path": ["attributes", "model"], "quote": quote}}
            return value
    run(agent, monkeypatch, world, proxy=Proxy)
    assert bool(world.purchases) is allowed


def test_withdrawn_condition_can_be_explicitly_restored_through_reply(agent, monkeypatch):
    withdraw, restore = "I withdraw my red condition.", "Require red again."
    world = World(approval=True, replies=[withdraw, restore, "Yes."], reply_changes={withdraw: [{"action": "withdraw", "target": "color", "quote": withdraw}], restore: [{"action": "replace", "target": "color", "value": "red", "unit": "", "quote": restore}]})
    run(agent, monkeypatch, world)
    assert world.purchases and world.reply_count == 3


def test_unique_field_target_is_confirmed_before_stable_id_update(agent, monkeypatch):
    text = "Change color to blue."
    constraint = {"id": "shade", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red"}
    world = World(products=[product("a"), product("b", color="blue")], approval=True, constraints=[constraint], replies=[text, "Yes.", "Yes."], reply_changes={text: [{"action": "replace", "target": "color", "value": "blue", "unit": "", "quote": text}]})
    run(agent, monkeypatch, world)
    assert world.purchases[0]["lines"][0]["id"] == "b"
    assert world.reply_count == 3
    messages = [a["args"]["message"] for a in world.calls if a["name"] == "AskShopper"]
    assert "color" in messages[1] and "red" in messages[1] and "blue" in messages[1]


@pytest.mark.parametrize("phrase,allowed", [("After the searches widget and red widget, decline if every observed candidate fails.", True), ("Nothing found? Just say so.", False), ("Never decline after the searches widget and red widget.", False)])
def test_bounded_decline_needs_explicit_finite_authority(agent, monkeypatch, phrase, allowed):
    world = World(products=[product(price=150)], complete=False, query_extra=phrase)
    queries = [{"item": "1", "tool": "FindItems", "args": {"query": q}} for q in ("widget", "red widget")]
    def mutate(c):
        c["decline_scope"] = {"quote": phrase, "queries": queries, "stop": "all_listed_queries_and_candidates_checked"}
    run(agent, monkeypatch, world, mutate)
    assert world.finished is allowed and not world.purchases
    if allowed:
        assert {a["args"]["query"] for a in world.calls if a["name"] == "FindItems"} >= {"widget", "red widget"}
