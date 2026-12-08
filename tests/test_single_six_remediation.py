"""Entrypoint regressions for independently repaired single precision candidates.

The scripted extractors are evidence adapters, not external-world authorities.
Both sources run identical worlds; ORO_PARITY_ARTIFACTS=1 checks built filenames.
"""
import copy
import importlib.util
import json
from os import getenv
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest
from test_independent_family_contracts import World, TraceProxy, product
from round4_cart_world import CartWorld, StockProxy, cart_contract

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(params=["primary", "alternate"])
def candidate(request, monkeypatch):
    for key in ("ORO_MINER_MODEL_PIN", "INFERENCE_PROVIDER"):
        monkeypatch.delenv(key, raising=False)
    name = request.param
    if getenv("ORO_PARITY_ARTIFACTS") == "1":
        path = ROOT / "miners/01_single_precision" / ("agent.py" if name == "primary" else "agent_v1.py")
    else:
        path = ROOT / "implementations/single_precision" / ("agent.py" if name == "primary" else "alternate.py")
    spec = importlib.util.spec_from_file_location("single_six_remediation_"+name, path)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    return module


def run(candidate, monkeypatch, world, mutate=None, proxy=TraceProxy, limit=28):
    client = proxy("single_precision", world, compiled_mutator=mutate)
    monkeypatch.setattr(candidate, "ProxyClient", lambda **kw: client)
    episode = world.episode()
    episode["environment"]["policy_view"]["max_steps"] = limit
    events = []
    candidate.run_episode(episode, telemetry=events)
    assert len(world.calls) <= limit and len(client.requests) <= 80
    assert sum(r["model"] == candidate.InferenceModelPolicy.SPECIALIST for r in client.requests) <= 2
    assert not any(e.get("error_class") in {"TypeError", "AttributeError", "IndexError"} for e in events)
    return client, events


def chosen(world):
    return world.purchases[-1]["lines"][0] if world.purchases else None


@pytest.mark.parametrize("mode", ["missing", "actual", "no_parent", "declared", "negated_declaration", "contradictory_variant"])
def test_parent_context_never_becomes_an_undeclared_sku_fact(candidate, monkeypatch, mode):
    parent = product("p")
    parent["color"] = "red"
    parent["variants"] = [
        {"sku": "blue-1", "color": "blue", "attributes": {}, "price": 20, "currency": "credits", "in_stock": True},
        {"sku": "red-2", "color": "red", "attributes": {"color": "red"}, "price": 30, "currency": "credits", "in_stock": True},
    ]
    if mode == "actual":
        parent["variants"][0]["attributes"]["color"] = "blue"
    if mode == "contradictory_variant":
        parent["variants"][0]["attributes"]["color"] = "red"
    if mode == "no_parent":
        parent.pop("color")
    if mode in {"declared", "negated_declaration"}:
        # A truly declared field, not a conflict, is the positive control.
        parent["variants"] = [{"sku": "one", "attributes": {}, "price": 20, "currency": "credits", "in_stock": True}]
    world = World(products=[parent])
    declaration = "The field color is invariant across all variants." if mode == "declared" else "The field color is not shared across variants."
    if mode in {"declared", "negated_declaration"}:
        world.tools[1]["function"]["description"] += " "+declaration
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if mode in {"declared", "negated_declaration"} and "observation" in context:
                for record in value.get("records", []):
                    record["shared_attributes"] = {"color": {"path": ["color"], "quote": declaration}}
            return value
    run(candidate, monkeypatch, world, proxy=Proxy)
    if mode == "negated_declaration":
        assert not world.purchases
    else:
        assert chosen(world)["sku"] == ("one" if mode == "declared" else "red-2")


@pytest.mark.parametrize("text", ["Not blue.", "I said red, not blue.", "Blue? No, red.", "Keep red."])
def test_contradictory_positive_revision_requires_scoped_authority(candidate, monkeypatch, text):
    # Deliberately inconsistent model output must not turn a rejected value into
    # a shopper instruction. A later generic approval does not repair that quote.
    world = World(products=[product("a"), product("b", color="blue")], approval=True)
    world.reply_changes[text] = [{"action": "replace", "target": "color", "value": "blue", "unit": "", "quote": text}]
    world.shopper = lambda message: text if world.reply_count == 0 else "No." if "change" in message.lower() or "replace" in message.lower() else "Yes."
    run(candidate, monkeypatch, world)
    assert not world.purchases or chosen(world)["id"] == "a"
    assert world.reply_count >= 2


@pytest.mark.parametrize("explicit", [True, False])
def test_fresh_exact_change_confirmation_can_legitimately_change_the_request(candidate, monkeypatch, explicit):
    text = "Blue, please." if explicit else "Not blue."
    world = World(products=[product("a"), product("b", color="blue")], approval=True, replies=[text, "Yes.", "Yes."])
    world.reply_changes[text] = [{"action": "replace", "target": "color", "value": "blue", "unit": "", "quote": text}]
    run(candidate, monkeypatch, world)
    assert chosen(world)["id"] == "b"
    assert world.reply_count == (2 if explicit else 3)


def test_a_valid_direct_negative_condition_is_preserved(candidate, monkeypatch):
    phrase = "Not blue."
    world = World(products=[product("a"), product("b", color="blue")], constraints=[], approval=True)
    world.query = "Buy one widget within 100 credits. Ask for approval before buying. Use at most four questions."
    world.shopper = lambda message: phrase if "observed property" in message else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if "question" in context and context.get("reply") == phrase:
                return {"changes": [{"action": "add", "target": "new:1:color", "field": "color", "op": "ne", "value": "blue", "unit": "", "hard": True, "quote": phrase}], "answers": [], "conditions": []}
            return super().output(payload)
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert chosen(world)["id"] == "a"


@pytest.mark.parametrize("withdraw", [True, False])
def test_live_conditional_approval_survives_generic_reapproval(candidate, monkeypatch, withdraw):
    world = World(approval=True)
    text = "Yes, as long as it arrives this week."
    world.shopper = lambda message: text if world.reply_count == 0 else ("Yes." if withdraw else "No, keep that arrival condition.") if "withdraw" in message.lower() else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == text:
                value.update(changes=[], conditions=[{"quote": "as long as it arrives this week"}])
            return value
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert bool(world.purchases) is withdraw
    assert any("withdraw" in str(a["args"]).lower() for a in world.calls if a["name"] == "AskShopper")


@pytest.mark.parametrize("actual,answer,expect_buy", [("crimson", "Yes, that is red.", False), ("mauve", "No, that is not red.", True)])
def test_negated_natural_atom_needs_meaning_and_records_both_answer_polarities(candidate, monkeypatch, actual, answer, expect_buy):
    predicate = {"id": "red_atom", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red"}
    world = World(products=[product(color=actual)], constraints=[predicate], replies=[answer])
    world.query = "Buy one widget within 100 credits, anything but red. Use at most four questions."
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "listing" in context:
                for relation in value["relations"]:
                    relation["values"] = []
            return value
    run(candidate, monkeypatch, world, lambda c: c["items"][0].update(requirement={"not": {"atom": "red_atom"}}), Proxy)
    assert bool(world.purchases) is expect_buy and world.finished
    assert world.reply_count >= 1


class CartViewWorld(CartWorld):
    """Current envelope, explicitly price-only; insertion price is not current."""
    def __init__(self, total=False, row_key="cart", unit_only=True, quote_mode=None):
        super().__init__("stable")
        self.quote = bool(quote_mode)
        self.total_present, self.row_key, self.unit_only, self.quote_mode = total, row_key, unit_only, quote_mode
        if not quote_mode:
            self.tools = [t for t in self.tools if t["function"]["name"] != "QuoteCart"]
            self.query = self.query.replace(" Obtain the final payable total including every mandatory charge before buying.", "")
        if quote_mode == "argumentless":
            quote = next(t["function"] for t in self.tools if t["function"]["name"] == "QuoteCart")
            quote["description"] = "Inspect the current cart's final payable total including every mandatory charge. The returned lines and total describe exactly the current cart."
            quote["parameters"] = {"type": "object", "properties": {}, "required": [], "additionalProperties": False}
        if unit_only:
            add = next(t["function"] for t in self.tools if t["function"]["name"] == "AddToCart")
            add["description"] = "Add a specific variant to the cart."
            add["parameters"]["properties"].pop("quantity")
            add["parameters"]["required"].remove("quantity")
        view = next(t["function"] for t in self.tools if t["function"]["name"] == "ReadCart")
        view["description"] = "Inspect the current cart before placing the order. The cart is empty initially. No additional fees apply; current offer prices determine the payable amount."

    def respond(self, envelope):
        name, args = envelope["action"]["name"], envelope["action"]["args"]
        if name == "QuoteCart" and self.quote_mode == "argumentless":
            assert args == {}
            total = self.final_total if self.final_total is not None else sum(next(p for p in self.products if p["id"] == row["id"])["price"]*row["quantity"] for row in self.cart_lines)
            return self.record_custom(envelope, {"lines": copy.deepcopy(self.cart_lines), "total": total, "currency": "credits", "mandatory_charges": [], "complete": True})
        if name == "AddToCart" and self.unit_only:
            assert "quantity" not in args
            self.cart_lines = [{"id": args["id"], "sku": args.get("sku", ""), "quantity": 1}]
            return self.record_custom(envelope, {self.row_key: [{"id": args["id"], "sku": args.get("sku", "")}], "changed": True})
        if name == "ReadCart":
            rows = copy.deepcopy(self.cart_lines)
            if self.unit_only:
                for row in rows:
                    row.pop("quantity", None)
            observation = {self.row_key: rows, "complete": True, "currency": "credits", "mandatory_charges": []}
            if self.total_present:
                observation["total"] = sum(next(p for p in self.products if p["id"] == line["id"])["price"]*line["quantity"] for line in self.cart_lines)
            return self.record_custom(envelope, observation)
        return super().respond(envelope)


def cart_mutator(world):
    def mutate(c):
        cart_contract("single_precision", world, c)
        if world.unit_only:
            next(t for t in c["tools"] if t["role"] == "cart_add")["paths"].pop("quantity")
        if world.quote_mode == "argumentless":
            next(t for t in c["tools"] if t["role"] == "quote")["paths"] = {}
    return mutate


class CartProxy(StockProxy):
    def output(self, payload):
        value = super().output(payload)
        context = json.loads(payload["messages"][-1]["content"])
        if "observation" in context and "tool" in context and self.world.observations and isinstance(self.world.observations[-1], dict) and self.world.row_key in self.world.observations[-1]:
            value["cost"] = {"lines_path": [self.world.row_key], "id_path": ["id"], "sku_path": ["sku"], "quantity_path": ["quantity"], "total_path": ["total"], "unit_path": ["currency"], "charges_path": ["mandatory_charges"]}
        return value


@pytest.mark.parametrize("total,row_key,unit_only,quote_mode", [(False, "cart", True, None), (False, "lines", True, None), (True, "lines", True, None), (True, "lines", False, None), (False, "cart", True, "argumentless"), (False, "lines", False, "argumentless")])
def test_cart_identity_cost_and_quote_have_separate_dependencies(candidate, monkeypatch, total, row_key, unit_only, quote_mode):
    world = CartViewWorld(total, row_key, unit_only, quote_mode)
    run(candidate, monkeypatch, world, cart_mutator(world), CartProxy, 36)
    assert world.successful_orders and chosen(world)["id"] == "a"
    names = [a["name"] for a in world.calls]
    assert names.index("AddToCart") < names.index("Finish") and names.count("ReadCart") <= 3
    if quote_mode:
        assert names.index("AddToCart") < names.index("QuoteCart") < names.index("AskShopper")


@pytest.mark.parametrize("membership", [False, True])
def test_negative_membership_and_unbindable_reads_do_not_starve_other_candidates(candidate, monkeypatch, membership):
    class WorldWithUnbindable(World):
        def respond(self, envelope):
            result = super().respond(envelope)
            if not membership and envelope["action"]["name"] == "ReadItem" and envelope["action"]["args"]["id"] == "a":
                result["observation"] = {"note": "This read did not return a product record."}
                self.observations[-1] = copy.deepcopy(result["observation"])
                self.results[-1] = copy.deepcopy(result)
            return result
    world = WorldWithUnbindable(products=[product("a", price=20), product("b", price=30)], optimize=membership, replies=["No.", "Yes."])
    if membership:
        world.products[0]["title"] = "Red widget holder"
        world.unknown_membership.add("a")
    run(candidate, monkeypatch, world)
    assert chosen(world)["id"] == "b"
    assert world.read_counts["a"] <= 3


def test_same_property_nonanswer_has_a_persistent_bounded_followup(candidate, monkeypatch):
    world = World(products=[product("a"), product("b", color="blue")], constraints=[], replies=["What does that mean?"])
    world.query = "Buy one widget within 100 credits."
    run(candidate, monkeypatch, world, lambda c: c["rules"].update(questions_limit=None))
    assert not world.purchases and world.reply_count <= 2


@pytest.mark.parametrize("budget", [None, 100])
def test_no_budget_and_inactive_objective_scope_have_safe_unit_handling(candidate, monkeypatch, budget):
    world = World()
    if budget is None:
        world.query = "Buy one red widget. Use at most four questions."
    def mutate(c):
        c["objective"]["scope"] = None
        if budget is None:
            c["rules"].update(budget=None, money_unit="")
    run(candidate, monkeypatch, world, mutate)
    assert chosen(world)["id"] == "a"


@pytest.mark.parametrize("task,key", [("observe", "events"), ("observe", "conversions"), ("observe", "number_formats"), ("relation", "values"), ("relation", "bindings"), ("request", "clarifications"), ("request", "money_unit")])
@pytest.mark.parametrize("repaired", [False, True])
def test_null_output_is_typed_repaired_or_retained_unknown(candidate, monkeypatch, task, key, repaired):
    world = World()
    class Proxy(TraceProxy):
        def output(self, payload):
            result = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            matches = "observation" in context and "tool" in context if task == "observe" else "listing" in context if task == "relation" else "query" in context and "tools" in context
            if matches and not (repaired and (context.get("previous_output") is not None or context.get("previous_contract") is not None)):
                if task == "relation":
                    for row in result.get("relations", []):
                        row[key] = None
                else:
                    (result["rules"] if key == "money_unit" else result)[key] = None
            return result
    client, events = run(candidate, monkeypatch, world, proxy=Proxy)
    assert bool(world.purchases) is repaired
    assert any("previous_output" in json.loads(p["messages"][-1]["content"]) for p in client.requests)
    if not repaired:
        assert any(e.get("outcome") == "unresolved" for e in events)


def test_required_decline_reason_is_grounded_after_actual_no_fit_proof(candidate, monkeypatch):
    world = World(products=[product(price=150)])
    finish = next(t["function"] for t in world.tools if t["function"]["name"] == "Finish")
    finish["parameters"]["properties"]["reason"] = {"type": "string"}
    finish["parameters"]["required"].append("reason")
    run(candidate, monkeypatch, world)
    assert world.finished and not world.purchases
    assert world.calls[-1]["args"]["reason"] and world.calls[-1]["args"]["mode"] == "decline"


def test_restored_tuple_confirmation_uses_preserved_scope(candidate, monkeypatch):
    withdraw, restore = "I withdraw my red condition.", "I do need it red after all."
    world = World(approval=True, replies=[withdraw, restore, "Yes.", "Yes."], reply_changes={withdraw: [{"action": "withdraw", "target": "color", "quote": withdraw}], restore: [{"action": "replace", "target": "color", "value": "red", "unit": "", "quote": restore}]})
    run(candidate, monkeypatch, world)
    assert chosen(world)["id"] == "a"


@pytest.mark.parametrize("failure", [400, 429, "fenced"])
def test_actual_receipt_rejection_or_known_cost_parse_failure_is_not_unknown_dispatch(candidate, monkeypatch, failure):
    world = World(approval=True, replies=["Certainly, please proceed."])
    class Proxy(TraceProxy):
        def post_verbose(self, path, *, json_data):
            # R18 plan section 5 (user decision): reply interpretation is Haiku first and Sonnet a bounded fallback.
            # One zero-billed failure of the Haiku interpretation of the shopper reply makes that fallback visible:
            # the specialist may follow a known-cost failure (fenced) and never an unpriced rejection (400/429).
            if path == "/inference/chat/completions" and getattr(self, "injected", False) and not getattr(self, "reply_failed", False) \
                    and json_data["model"] == "anthropic/claude-haiku-5.5" and "Certainly, please proceed." in json.dumps(json_data["messages"]):
                self.reply_failed = True
                self.requests.append(copy.deepcopy(json_data))
                return SimpleNamespace(data={"error": {"code": 503, "message": "temporary unavailable"}, "usage": {"cost": 0}}, error=None)
            if path == "/inference/chat/completions" and not getattr(self, "injected", False):
                self.injected = True
                self.requests.append(copy.deepcopy(json_data))
                if failure == "fenced":
                    return SimpleNamespace(data={"model": json_data["model"], "usage": {"cost": 0}, "choices": [{"finish_reason": "stop", "message": {"content": "```json\n{}\n```"}}]}, error=None)
                return SimpleNamespace(data=None, error={"status": failure, "message": "Definite request rejection."})
            return super().post_verbose(path, json_data=json_data)
    client, events = run(candidate, monkeypatch, world, proxy=Proxy)
    assert world.purchases
    inference = [e for e in events if e.get("event") == "inference"]
    assert inference[0]["outcome"] in {"explicit_rejection", "rejected", "invalid_json"}
    assert not inference[0].get("transport_cost_unknown") and not inference[0].get("indeterminate_dispatches")
    specialists = sum(p["model"] == candidate.InferenceModelPolicy.SPECIALIST for p in client.requests)
    assert bool(specialists) is (failure == "fenced")
    if failure != "fenced":
        assert inference[0].get("rejected_missing_cost", inference[0].get("unpriced_receipt", 0)) > 0


@pytest.mark.parametrize("persistent", [True, False])
def test_retry_of_a_delivered_read_error_is_bounded_and_distinct_from_unknown_dispatch(candidate, monkeypatch, persistent):
    class ReadFailureWorld(World):
        def respond(self, envelope):
            result = super().respond(envelope)
            if envelope["action"]["name"] == "FindItems" and (persistent or not getattr(self, "failed", False)):
                self.failed = True
                result["observation"] = {"error": {"code": "temporary_read_failure"}}
                self.observations[-1] = copy.deepcopy(result["observation"])
                self.results[-1] = copy.deepcopy(result)
            return result
    class Proxy(TraceProxy):
        def output(self, payload):
            if payload["messages"][0]["content"].startswith("single.search"):
                return {"searches": []}
            return super().output(payload)
    world = ReadFailureWorld()
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert bool(world.purchases) is not persistent
    assert sum(a["name"] == "FindItems" for a in world.calls) <= 2


@pytest.mark.parametrize("reverse", [False, True])
def test_observed_question_priority_is_stable_and_uses_actual_hints(candidate, monkeypatch, reverse):
    rows = [product("a", price=20), product("b", price=30)]
    for n, row in enumerate(rows):
        fields = {"color": "red", "ports": 2+n, "wifi_standard": "WiFi5" if n == 0 else "WiFi6"}
        row["attributes"] = dict(reversed(list(fields.items()))) if reverse else fields
    world = World(products=rows, approval=True, optimize=True)
    world.query += " Ask about wireless requirements."
    world.shopper = lambda message: "I require Wi-Fi 6." if "observed property wifi standard" in message else "No preference." if "observed property" in message else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("question", {}).get("field") == "wifi_standard":
                return {"changes": [{"action": "add", "target": "new:1:wifi_standard", "field": "wifi_standard", "op": "eq", "value": "Wi-Fi 6", "unit": "", "hard": True, "quote": "I require Wi-Fi 6."}], "answers": [], "conditions": []}
            if "listing" in context:
                for relation in value["relations"]:
                    for meaning in relation.get("values", []):
                        normalize = lambda v: "".join(c.lower() for c in str(v) if c.isalnum())
                        meaning["relation"] = "equal" if normalize(meaning.get("actual")) == normalize(meaning.get("expected")) else "different"
            return value
    def mutate(c):
        c["objective"]["global"] = False
        c["rules"]["questions_limit"] = 3
        c["clarifications"] = [{"item": "1", "field": "wifi_standard", "hint_quote": "wireless"}]
    run(candidate, monkeypatch, world, mutate, Proxy)
    assert chosen(world)["id"] == "b"
    first = next(a for a in world.calls if a["name"] == "AskShopper")
    assert "wifi standard" in first["args"]["message"]
    assert "wifi_standard" not in first["args"]["message"]


def test_literal_numeric_one_unit_order_is_reachable(candidate, monkeypatch):
    world = World()
    finish = next(t["function"] for t in world.tools if t["function"]["name"] == "Finish")
    finish["description"] = "Buy 1 of the item."
    for key in ("quantity", "lines"):
        finish["parameters"]["properties"].pop(key)
    run(candidate, monkeypatch, world, lambda c: next(t for t in c["tools"] if t["role"] == "buy").update(paths={"id": ["id"], "sku": ["sku"]}))
    assert world.purchases


@pytest.mark.parametrize("mode", ["cart_stockout", "cart_quantity_shortage", "after_approval", "purchase_rejection"])
def test_repaired_cart_dependencies_preserve_full_stockout_recovery(candidate, monkeypatch, mode):
    world = CartWorld(mode)
    run(candidate, monkeypatch, world, lambda c: cart_contract("single_precision", world, c), StockProxy)
    assert world.successful_orders[-1][0]["id"] == "b"
    assert len(world.failed_orders) <= 1
    assert any(a["name"] == "RemoveFromCart" for a in world.calls)
    if mode in {"after_approval", "purchase_rejection"}:
        assert world.reply_count == 2


@pytest.mark.parametrize("mode", ["unknown_fee", "fee_without_total", "negative_fee", "wrong_unit", "known_fee", "stale_insertion_price"])
def test_cart_payable_facts_cannot_fall_back_past_declared_unknown_costs(candidate, monkeypatch, mode):
    class CostWorld(CartViewWorld):
        def respond(self, envelope):
            value = super().respond(envelope)
            if envelope["action"]["name"] == "ReadCart" and self.cart_lines:
                observed = value["observation"]
                observed["mandatory_charges"] = [None] if mode == "unknown_fee" else [{"amount": -5, "unit": "credits"}] if mode == "negative_fee" else [{"amount": 5, "unit": "othercredits"}] if mode == "wrong_unit" else [{"amount": 15, "unit": "credits"}] if mode in {"fee_without_total", "known_fee"} else []
                if mode == "known_fee":
                    observed["total"] = 45
                if mode == "stale_insertion_price":
                    for row in observed[self.row_key]:
                        row["price_at_add"] = 30
                    self.products[0]["price"] = 150
                    self.products[1]["price"] = 150
                self.observations[-1] = copy.deepcopy(observed)
                self.results[-1] = copy.deepcopy(value)
            return value
    world = CostWorld(total=mode != "fee_without_total", row_key="cart")
    run(candidate, monkeypatch, world, cart_mutator(world), CartProxy, 36)
    assert bool(world.successful_orders) is (mode == "known_fee")
    if mode != "known_fee":
        assert len(world.failed_orders) == 0


@pytest.mark.parametrize("final_total", [30, 150])
def test_cart_view_can_itself_supply_required_current_total_without_a_separate_quote(candidate, monkeypatch, final_total):
    class TotalWorld(CartViewWorld):
        def respond(self, envelope):
            result = super().respond(envelope)
            if envelope["action"]["name"] == "ReadCart" and self.cart_lines:
                result["observation"]["total"] = final_total
                self.observations[-1] = copy.deepcopy(result["observation"])
                self.results[-1] = copy.deepcopy(result)
            return result
    world = TotalWorld(total=True)
    world.query += " Obtain the final payable total including every mandatory charge before buying."
    def mutate(c):
        cart_mutator(world)(c)
        c["rules"]["requires_quote"] = True
    run(candidate, monkeypatch, world, mutate, CartProxy, 36)
    assert bool(world.successful_orders) is (final_total == 30)


def test_a_long_product_title_still_allows_an_exact_bounded_question(candidate, monkeypatch):
    world = World(products=[product("a", price=20), product("b", price=30)], optimize=True, replies=["No.", "Yes."], message_limit=200)
    world.products[0]["title"] = "Red widget holder "+"x"*148
    world.unknown_membership.add("a")
    run(candidate, monkeypatch, world)
    assert chosen(world)["id"] == "b"
    assert all(len(a["args"]["message"]) <= 200 for a in world.calls if a["name"] == "AskShopper")


@pytest.mark.parametrize("other_unit", ["credits", "tokens"])
def test_budget_free_price_objective_uses_actual_comparable_money_units(candidate, monkeypatch, other_unit):
    world = World(products=[product("a", price=30), product("b", price=20)], optimize=True)
    world.products[1]["currency"] = other_unit
    world.query = "Buy one red widget. Choose the cheapest unit price. Use at most four questions."
    run(candidate, monkeypatch, world, lambda c: c["rules"].update(budget=None, money_unit=""))
    if other_unit == "credits":
        assert chosen(world)["id"] == "b"
    else:
        assert not world.purchases


@pytest.mark.parametrize("billing", ["unknown_rejection", "unknown_delivery", "known_zero"])
def test_explicit_sonnet_pin_rechecks_billing_before_every_dispatch(candidate, monkeypatch, billing):
    monkeypatch.setenv("ORO_MINER_MODEL_PIN", candidate.InferenceModelPolicy.SPECIALIST)
    world = World()
    class Proxy(TraceProxy):
        def post_verbose(self, path, *, json_data):
            if path == "/inference/chat/completions" and not getattr(self, "injected", False):
                self.injected = True
                self.requests.append(copy.deepcopy(json_data))
                if billing == "known_zero":
                    return SimpleNamespace(data={"error": {"code": 429}, "usage": {"cost": 0}}, error=None)
                return SimpleNamespace(data=None, error={"status": 429} if billing == "unknown_rejection" else None)
            return super().post_verbose(path, json_data=json_data)
    client, events = run(candidate, monkeypatch, world, proxy=Proxy)
    assert len(client.requests) == (2 if billing == "known_zero" else 1)
    assert all(p["model"] == candidate.InferenceModelPolicy.SPECIALIST for p in client.requests)
    assert not world.purchases



def test_a_valid_change_does_not_consume_a_separate_live_approval_condition(candidate, monkeypatch):
    world = World(approval=True)
    text = "Make the budget 90 credits, but only if it arrives this week."
    world.shopper = lambda message: text if world.reply_count == 0 else "No, keep that arrival condition." if "withdraw" in message.lower() else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == text:
                return {"changes": [{"action": "replace", "target": "budget", "value": 90, "unit": "credits", "quote": "Make the budget 90 credits"}], "answers": [], "conditions": [{"quote": "only if it arrives this week"}]}
            return super().output(payload)
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert not world.purchases



@pytest.mark.parametrize("cue", ["only if", "as long as", "on condition that", "only when"])
@pytest.mark.parametrize("change_budget", [False, True])
@pytest.mark.parametrize("claimed_accounted", [False, True])
def test_model_omission_cannot_erase_a_visible_conditional_tail(candidate, monkeypatch, cue, change_budget, claimed_accounted):
    world = World(approval=True)
    lead = "Make the budget 90 credits, but " if change_budget else "Yes, "
    text = lead+cue+" it arrives this week."
    world.shopper = lambda message: text if world.reply_count == 0 else "No, keep that arrival condition." if "withdraw" in message.lower() else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == text:
                changes = [{"action": "replace", "target": "budget", "value": 90, "unit": "credits", "quote": "Make the budget 90 credits"}] if change_budget else []
                return {"changes": changes, "answers": [{"id": context["question"]["id"], "answer": True, "quote": text}], "conditions": [], "conditions_accounted": claimed_accounted}
            return super().output(payload)
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert not world.purchases
    assert any("withdraw" in str(a["args"]).lower() for a in world.calls if a["name"] == "AskShopper")


@pytest.mark.parametrize("change_budget", [False, True])
def test_explicit_scoped_withdrawal_can_resolve_a_model_omitted_condition(candidate, monkeypatch, change_budget):
    world = World(approval=True)
    text = ("Make the budget 90 credits, but " if change_budget else "Yes, ")+"as long as it arrives this week."
    world.shopper = lambda message: text if world.reply_count == 0 else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == text:
                return {"changes": [{"action": "replace", "target": "budget", "value": 90, "unit": "credits", "quote": "Make the budget 90 credits"}] if change_budget else [], "answers": [], "conditions": [], "conditions_accounted": True}
            return super().output(payload)
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert world.purchases
    assert any("withdraw" in str(a["args"]).lower() for a in world.calls if a["name"] == "AskShopper")


@pytest.mark.parametrize("available", ["this week", "next week"])
def test_a_condition_installed_as_an_actual_predicate_is_rechecked_before_fresh_approval(candidate, monkeypatch, available):
    row = product("a");row["attributes"]["arrival_window"] = available
    world = World(products=[row], approval=True)
    text = "Make the budget 90 credits, but only if it arrives this week."
    world.shopper = lambda message: text if world.reply_count == 0 else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == text:
                return {"changes": [{"action": "replace", "target": "budget", "value": 90, "unit": "credits", "quote": "Make the budget 90 credits"}, {"action": "add", "target": "new:1:arrival_window", "field": "arrival_window", "op": "eq", "value": "this week", "unit": "", "hard": True, "quote": "it arrives this week"}], "answers": [], "conditions": [], "conditions_accounted": True}
            return super().output(payload)
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert bool(world.purchases) is (available == "this week")
    assert not any("withdraw" in str(a["args"]).lower() for a in world.calls if a["name"] == "AskShopper")


@pytest.mark.parametrize("bound", ["under", "at most"])
@pytest.mark.parametrize("price", [30, 90])
def test_a_represented_conditional_price_bound_keeps_its_strictness(candidate, monkeypatch, bound, price):
    world = World(products=[product("a", price=price)], approval=True)
    text = "Make the budget 90 credits, but only if it costs "+bound+" 90 credits."
    world.shopper = lambda message: text if world.reply_count == 0 else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == text:
                return {"changes": [{"action": "replace", "target": "budget", "value": 90, "unit": "credits", "quote": "Make the budget 90 credits"}], "answers": [], "conditions": [], "conditions_accounted": True}
            return super().output(payload)
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert bool(world.purchases) is (price < 90 or bound == "at most")
    if world.purchases:
        assert world.reply_count == 2



@pytest.mark.parametrize("tail", ["Delivery this week is required.", "The recipient needs it before Friday.", "Have the seller confirm the delivery date."])
def test_a_valid_budget_update_does_not_consume_other_unrepresented_source_sentences(candidate, monkeypatch, tail):
    world = World(approval=True)
    text = "Make the budget 90 credits. "+tail
    world.shopper = lambda message: text if world.reply_count == 0 else "No, keep that additional requirement." if "withdraw" in message.lower() else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == text:
                return {"changes": [{"action": "replace", "target": "budget", "value": 90, "unit": "credits", "quote": "Make the budget 90 credits"}], "answers": [], "conditions": [], "conditions_accounted": True}
            return super().output(payload)
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert not world.purchases
    questions = [a["args"]["message"] for a in world.calls if a["name"] == "AskShopper"]
    assert any("withdraw" in message.lower() and tail.rstrip(".") in message for message in questions)



@pytest.mark.parametrize("tail", ["Delivery this week is required.", "The recipient needs it before Friday."])
def test_a_bare_approval_prefix_does_not_cover_a_new_unrepresented_sentence(candidate, monkeypatch, tail):
    world = World(approval=True)
    text = "Yes. "+tail
    world.shopper = lambda message: text if world.reply_count == 0 else "No, keep that additional requirement." if "withdraw" in message.lower() else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == text:
                return {"changes": [], "answers": [{"id": context["question"]["id"], "answer": True, "quote": text}], "conditions": [], "conditions_accounted": True}
            return super().output(payload)
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert not world.purchases


@pytest.mark.parametrize("channel", ["detail", "refusal"])
@pytest.mark.parametrize("path", [["shopper_statement"], ["notice", "statement"], ["notice", "text"]])
@pytest.mark.parametrize("omitted_condition", [False, True])
def test_actual_declared_nested_shopper_paths_preserve_unrepresented_source(candidate, monkeypatch, channel, path, omitted_condition):
    # These are existing string-at-declared-path contracts. A generic object
    # containing a statement is not promoted to shopper authority.
    clean = "Make the budget 90 credits"
    text = clean+(", but only if it arrives this week." if omitted_condition else ".")
    authority = "The "+" ".join(path)+" field is a fresh statement from the actual shopper."
    refusal_contract = "A refusal list means no order was placed."
    class NestedWorld(World):
        def respond(self, envelope):
            action = envelope["action"]
            trigger = not getattr(self, "notice_sent", False) and ((channel == "detail" and action["name"] == "ReadItem") or (channel == "refusal" and action["name"] == "Finish" and action["args"].get("mode") == "buy"))
            if trigger and channel == "refusal":
                self.calls.append(copy.deepcopy(action)); self.envelopes.append(copy.deepcopy(envelope))
                result = {"observation": {"refusal": ["Reconcile my fresh budget before ordering."]}, "finished": False}
                self.observations.append({}); self.results.append({})
            else:
                result = super().respond(envelope)
            if trigger:
                self.notice_sent = True
                cursor = result["observation"]
                for part in path[:-1]:
                    cursor = cursor.setdefault(part, {})
                cursor[path[-1]] = text
                self.observations[-1] = copy.deepcopy(result["observation"])
                self.results[-1] = copy.deepcopy(result)
            return result
    world = NestedWorld(approval=True)
    world.shopper = lambda message: "No, keep that arrival condition." if "withdraw" in message.lower() else "Yes."
    tool = next(t["function"] for t in world.tools if t["function"]["name"] == ("ReadItem" if channel == "detail" else "Finish"))
    tool["description"] += " "+authority+(" "+refusal_contract if channel == "refusal" else "")
    def mutate(contract):
        descriptor = next(t for t in contract["tools"] if t["role"] == ("detail" if channel == "detail" else "buy"))
        descriptor["result_contract"] = {"quote": authority+(" "+refusal_contract if channel == "refusal" else ""), "shopper_quote": authority, "shopper_path": path}
        if channel == "refusal":
            descriptor["result_contract"]["refusal_path"] = ["refusal"]
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("authority") and context.get("reply") == text:
                return {"changes": [{"action": "replace", "target": "budget", "value": 90, "unit": "credits", "quote": clean}], "answers": [], "conditions": [], "conditions_accounted": True}
            return super().output(payload)
    run(candidate, monkeypatch, world, mutate, Proxy)
    assert world.notice_sent
    assert world.finished is (not omitted_condition)
    assert len(world.purchases) == (int(channel == "refusal")+int(not omitted_condition))
    assert world.reply_count >= (2 if channel == "refusal" and not omitted_condition else 1)


def test_exact_proposal_refusal_is_distinct_from_an_omitted_new_requirement(candidate, monkeypatch):
    world = World(products=[product("a", price=30), product("b", price=40)], approval=True, replies=["No, not that one.", "Yes."])
    run(candidate, monkeypatch, world)
    assert chosen(world)["id"] == "b"
    assert world.reply_count == 2
