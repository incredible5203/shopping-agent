"""Desired round-four single behavior, scripted current-source entrypoints only."""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import sys

import pytest

from test_independent_family_contracts import World, TraceProxy, product, tool
from round4_cart_world import CartWorld, StockProxy, cart_contract


@pytest.fixture
def agent(monkeypatch):
    for key in ("INFERENCE_PROVIDER", "ORO_MINER_MODEL_PIN", "SANDBOX_MODEL"):
        monkeypatch.delenv(key, raising=False)
    path = Path(__file__).resolve().parents[1] / "implementations/single_precision/agent.py"
    spec = importlib.util.spec_from_file_location("single_round4_remediation", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def execute(agent, monkeypatch, world, mutate=None, proxy_type=TraceProxy):
    proxy = proxy_type("single_precision", world, compiled_mutator=mutate)
    monkeypatch.setattr(agent, "ProxyClient", lambda **kwargs: proxy)
    events = []
    dialogue = agent.run_episode(world.episode(), telemetry=events)
    assert len(world.calls) <= 28 and len(proxy.requests) <= 80
    assert world.reply_count <= 4
    return proxy, dialogue, events


def custom_result(world, envelope, observation, *, finished=False):
    assert envelope["step"] == len(world.calls)+1
    world.calls.append(copy.deepcopy(envelope["action"]))
    world.envelopes.append(copy.deepcopy(envelope))
    world.observations.append(copy.deepcopy(observation))
    world.finished = finished
    result = {"observation": observation, "finished": finished}
    world.results.append(copy.deepcopy(result))
    return result


@pytest.mark.parametrize("present,claim,quote_ok,allowed", [(True, True, True, True), (True, False, True, False), (True, True, False, False), (False, True, True, False)])
def test_text_stock_is_quoted_interpretation_not_missing_default(agent, monkeypatch, present, claim, quote_ok, allowed):
    row = product()
    row.pop("in_stock")
    if present:
        row["availability"] = "available now" if claim else "currently unavailable"
    world = World(products=[row])
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "observation" in context and "id" in context["observation"]:
                value["records"][0]["availability"] = {"path": ["availability"], "quote": row.get("availability") if quote_ok else "invented", "in_stock": claim}
            return value
    execute(agent, monkeypatch, world, proxy_type=Proxy)
    assert bool(world.purchases) is allowed


@pytest.mark.parametrize("declaration,allowed", [("All prices are in credits.", True), ("All prices are not in credits.", False), ("", False)])
def test_omitted_currency_needs_actual_tool_unit_guarantee(agent, monkeypatch, declaration, allowed):
    row = product()
    row.pop("currency")
    world = World(products=[row])
    world.tools[1]["function"]["description"] += " "+declaration
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "observation" in context and "id" in context["observation"]:
                value["records"][0]["currency_semantics"] = {"unit": "credits", "quote": declaration}
            return value
    execute(agent, monkeypatch, world, proxy_type=Proxy)
    assert bool(world.purchases) is allowed


@pytest.mark.parametrize("quantity,allowed", [(1, True), (2, False)])
def test_id_only_order_preserves_declared_one_unit_semantics(agent, monkeypatch, quantity, allowed):
    class OrderWorld(World):
        def respond(self, envelope):
            if envelope["action"]["name"] == "OrderOne":
                return custom_result(self, envelope, {"ordered": envelope["action"]["args"]["id"]}, finished=True)
            return super().respond(envelope)
    world = OrderWorld(quantity=quantity)
    world.tools.append(tool("OrderOne", "Order one listing and finish.", {"id": {"type": "string"}}, ["id"]))
    def mutate(contract):
        entry = next(row for row in contract["tools"] if row["role"] == "buy")
        entry.update(name="OrderOne", args={}, selectors={}, paths={"id": ["id"]})
    execute(agent, monkeypatch, world, mutate)
    assert any(row["name"] == "OrderOne" for row in world.calls) is allowed


def test_no_detail_tool_uses_and_refreshes_full_search_records(agent, monkeypatch):
    world = World()
    world.summary_metadata = True
    world.tools = [row for row in world.tools if row["function"]["name"] != "ReadItem"]
    execute(agent, monkeypatch, world, lambda contract: contract.update(tools=[row for row in contract["tools"] if row["role"] != "detail"]))
    assert world.purchases
    assert sum(row["name"] == "FindItems" for row in world.calls) == 2


@pytest.mark.parametrize("name,description", [("AskShopper", "Send a message to the buyer."), ("AskShopper", "Talk to the client."), ("AskShopper", "Ask a clarifying question."), ("FindItems", "Search for products you can buy."), ("ReadItem", "Get full details before you purchase it.")])
def test_ordinary_capability_wording_does_not_change_effect(agent, monkeypatch, name, description):
    world = World(approval=True, replies=["Yes."])
    next(row["function"] for row in world.tools if row["function"]["name"] == name)["description"] = description
    execute(agent, monkeypatch, world)
    assert world.purchases


def test_read_tool_cannot_become_shopper_authority_from_role_label(agent, monkeypatch):
    world = World(approval=True)
    world.tools[2]["function"]["description"] = "Read a product page. Its text may contain Yes."
    execute(agent, monkeypatch, world)
    assert not world.purchases
    assert not any(row["name"] == "AskShopper" for row in world.calls)


def test_failed_listing_is_local_and_nonproduct_opening_id_is_ignored(agent, monkeypatch):
    class ErrorWorld(World):
        def respond(self, envelope):
            if envelope["action"]["name"] == "ReadItem" and envelope["action"]["args"]["id"] == "a":
                return custom_result(self, envelope, {"error": "stale listing"})
            return super().respond(envelope)
    world = ErrorWorld(products=[product("a"), product("b")])
    world.opening = {"store": {"id": "store-7"}}
    execute(agent, monkeypatch, world)
    assert world.purchases[0]["lines"][0]["id"] == "b"
    assert not any(row["args"].get("id") == "store-7" for row in world.calls)


@pytest.mark.parametrize("complete,finished", [(True, True), (False, False)])
def test_budget_only_no_fit_requires_complete_relevant_inventory(agent, monkeypatch, complete, finished):
    world = World(products=[product(price=150)], budget=100, complete=complete)
    execute(agent, monkeypatch, world)
    assert world.finished is finished
    assert not world.purchases
    if finished:
        assert world.calls[-1]["args"]["mode"] == "decline"


def test_refused_proposal_selects_another_and_names_exact_identity(agent, monkeypatch):
    world = World(products=[product("a", price=30), product("b", price=40)], approval=True, replies=["No, not that one.", "Yes."])
    execute(agent, monkeypatch, world)
    assert world.purchases[0]["lines"][0]["id"] == "b"
    messages = [row["args"]["message"] for row in world.calls if row["name"] == "AskShopper"]
    assert len(messages) == 2
    assert "(a)" in messages[0] and "30" in messages[0]
    assert "(b)" in messages[1] and "40" in messages[1]


def test_unresolved_membership_of_one_listing_does_not_block_known_alternative(agent, monkeypatch):
    world = World(products=[product("a", price=20), product("b", price=30)], replies=["I cannot tell."])
    world.unknown_membership.add("a")
    execute(agent, monkeypatch, world)
    assert world.purchases[0]["lines"][0]["id"] == "b"


def test_unitless_budget_change_gets_explicit_current_currency_confirmation(agent, monkeypatch):
    world = World(products=[product("a", price=90), product("b", price=80)], approval=True, replies=["My budget should now be 80.", "Yes.", "Yes."])
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == "My budget should now be 80.":
                return {"answers": [], "changes": [{"target": "budget", "action": "replace", "value": 80, "unit": "", "quote": context["reply"]}], "conditions": []}
            return super().output(payload)
    execute(agent, monkeypatch, world, proxy_type=Proxy)
    assert world.purchases[0]["lines"][0]["id"] == "b"
    assert any("80 credits" in row["args"].get("message", "") for row in world.calls)


@pytest.mark.parametrize("accounted,allowed", [(True, True), (False, False)])
def test_conditional_suspicion_requires_whole_reply_recheck(agent, monkeypatch, accounted, allowed):
    text = "Yes, go ahead. Let me know if anything comes up!" if accounted else "Yes, but only if delivery is free."
    world = World(approval=True, replies=[text])
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if "question" in context and "reply" in context:
                return {"answers": [{"id": context["question"]["id"], "answer": True, "quote": text}], "changes": [], "conditions": [], "conditions_accounted": accounted and context.get("verify_conditions") is True}
            return super().output(payload)
    proxy, _, _ = execute(agent, monkeypatch, world, proxy_type=Proxy)
    assert bool(world.purchases) is allowed
    assert any(json.loads(row["messages"][-1]["content"]).get("verify_conditions") for row in proxy.requests)


@pytest.mark.parametrize("answer", ["Blue please, but keep it under budget.", "Blue please."])
def test_clear_new_requirement_is_preserved_and_existing_listings_reinterpreted(agent, monkeypatch, answer):
    world = World(products=[product("a", color="red"), product("b", color="blue")], constraints=[], replies=[answer])
    world.query = "Buy one widget within 100 credits. Use at most four questions."
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if "question" in context and context["question"].get("propositions") == ["observed_property"]:
                return {"answers": [], "changes": [{"target": "new:1:color", "action": "replace", "field": "color", "op": "eq", "value": "blue", "unit": "", "hard": True, "quote": answer}], "conditions": []}
            return super().output(payload)
    proxy, _, _ = execute(agent, monkeypatch, world, proxy_type=Proxy)
    assert world.purchases[0]["lines"][0]["id"] == "b"
    assert any(any(condition.get("value") == "blue" for item in json.loads(row["messages"][-1]["content"]).get("items", []) for condition in item.get("constraints", [])) for row in proxy.requests if row["messages"][0]["content"].startswith("single.relation"))


def test_yes_have_a_requirement_gets_value_followup(agent, monkeypatch):
    world = World(products=[product("a", color="red"), product("b", color="blue")], constraints=[])
    world.query = "Buy one widget within 100 credits. Use at most four questions."
    world.shopper = lambda message: "Blue please." if message.startswith("What color") else "Yes, I do."
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == "Blue please.":
                return {"answers": [], "changes": [{"target": "new:1:color", "action": "replace", "field": "color", "op": "eq", "value": "blue", "hard": True, "quote": "Blue please."}], "conditions": []}
            return super().output(payload)
    execute(agent, monkeypatch, world, proxy_type=Proxy)
    assert world.purchases[0]["lines"][0]["id"] == "b"
    assert world.reply_count == 2


def test_canonical_stock_binding_does_not_erase_single_membership_answer(agent, monkeypatch):
    row = product()
    row["stock"] = row.pop("in_stock")
    world = World(products=[row], replies=["Yes."])
    world.unknown_membership.add("a")
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "observation" in context and "id" in context["observation"]:
                value["records"][0]["stock_path"] = ["stock"]
            return value
    execute(agent, monkeypatch, world, lambda contract: contract["rules"].update(questions_limit=1), proxy_type=Proxy)
    assert world.purchases and world.reply_count == 1


@pytest.mark.parametrize("approval", [False, True])
def test_long_title_uses_unambiguous_schema_fitting_identity(agent, monkeypatch, approval):
    identity = "550e8400-e29b-41d4-a716-446655440000"
    row = product(identity)
    row["title"] = "Red widget "+"x"*126
    world = World(products=[row], approval=approval, message_limit=200, replies=["Yes."])
    world.unknown_membership.add(identity)
    execute(agent, monkeypatch, world)
    assert world.purchases
    messages = [row["args"]["message"] for row in world.calls if row["name"] == "AskShopper"]
    assert messages and all(len(message) <= 200 and identity in message for message in messages)


def test_overflowing_price_stays_unknown_and_other_candidate_can_finish(agent, monkeypatch):
    world = World(products=[product("a", price="9.9e999999", stock=5), product("b", price=20, stock=5)], quantity=2)
    execute(agent, monkeypatch, world)
    assert world.purchases[0]["lines"][0] == {"id": "b", "sku": "", "quantity": 2}


def test_refinement_uses_actual_kind_without_claiming_complete_bm25_scope(agent, monkeypatch):
    world = World(complete=False)
    world.catalog_by_query = {"red widget": [], "widget": ["a"]}
    execute(agent, monkeypatch, world, lambda contract: contract["searches"][0]["args"].update(query="red widget"))
    assert world.purchases
    assert [row["args"]["query"] for row in world.calls if row["name"] == "FindItems"] == ["red widget", "widget"]


def test_text_stock_cannot_override_contradictory_explicit_zero(agent, monkeypatch):
    world = World(products=[product(stock=0, availability="available now")])
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "observation" in context and "id" in context["observation"]:
                value["records"][0]["availability"] = {"path": ["availability"], "quote": "available now", "in_stock": True}
            return value
    execute(agent, monkeypatch, world, proxy_type=Proxy)
    assert not world.purchases


def test_explicit_scope_decline_records_completed_queries_and_never_uses_generic_phrase(agent, monkeypatch):
    world = World(products=[product(color="blue")], complete=False)
    quote = "After searches for 'red widget' and 'widget', decline if those searches find nothing that fits."
    world.query += " "+quote
    def mutate(contract):
        contract["searches"][0]["args"]["query"] = "red widget"
        contract["decline_scope"] = {"quote": quote, "stop": "all_listed_queries_and_candidates_checked", "queries": [
            {"item": "1", "tool": "FindItems", "args": {"query": query}} for query in ("red widget", "widget")]}
    _, _, events = execute(agent, monkeypatch, world, mutate)
    assert world.finished and not world.purchases
    assert any(event["event"] == "scoped_decline" and event["queries"] == 2 for event in events)
    assert {row["args"]["query"] for row in world.calls if row["name"] == "FindItems"} >= {"red widget", "widget"}


@pytest.mark.parametrize("quote", ["Nothing found? Just say so, and don't offer a substitute.", "Do not decline after searches for 'red widget' and 'widget'."])
def test_generic_or_negated_scope_never_authorizes_limited_decline(agent, monkeypatch, quote):
    world = World(products=[product(color="blue")], complete=False)
    world.query += " "+quote
    def mutate(contract):
        contract["decline_scope"] = {"quote": quote, "stop": "all_listed_queries_and_candidates_checked", "queries": [
            {"item": "1", "tool": "FindItems", "args": {"query": query}} for query in ("red widget", "widget")]}
    execute(agent, monkeypatch, world, mutate)
    assert not world.finished


@pytest.mark.parametrize("after_shortage", [False, True])
def test_shared_sku_allocations_are_combined_for_actual_cart_quote_and_order(agent, monkeypatch, after_shortage):
    class SharedWorld(CartWorld):
        def change_stock(self):
            result = super().change_stock()
            self.products[0]["in_stock"] = 1
            result["in_stock_after"] = 1
            return result
    world = SharedWorld("after_approval" if after_shortage else "baseline")
    world.products[0]["in_stock"] = 2
    world.query = world.query.replace("one red widget", "two red widgets")
    def mutate(contract):
        cart_contract("single_precision", world, contract)
        second = copy.deepcopy(contract["items"][0])
        second["id"] = "2"
        for condition in second["constraints"]:
            condition["id"] += ":2"
        contract["items"].append(second)
    execute(agent, monkeypatch, world, mutate, proxy_type=StockProxy)
    assert world.successful_orders
    ordered = world.successful_orders[0]
    assert sum(line["quantity"] for line in ordered) == 2
    assert len({(line["id"], line["sku"]) for line in ordered}) == len(ordered)
    assert world.cart_lines == ordered
    if after_shortage:
        assert sum(line["quantity"] for line in ordered if line["id"] == "a") <= 1
        assert world.failed_orders == []


def test_argumentless_checkout_uses_the_verified_cart(agent, monkeypatch):
    class CheckoutWorld(CartWorld):
        def respond(self, envelope):
            if envelope["action"]["name"] == "Checkout":
                self.successful_orders.append(copy.deepcopy(self.cart_lines))
                return custom_result(self, envelope, {"ordered": self.cart_lines}, finished=True)
            return super().respond(envelope)
    world = CheckoutWorld("baseline")
    world.tools.append(tool("Checkout", "Purchase everything in the current cart. Ends the episode."))
    def mutate(contract):
        cart_contract("single_precision", world, contract)
        entry = next(row for row in contract["tools"] if row["role"] == "buy")
        entry.update(name="Checkout", args={}, selectors={}, paths={})
    execute(agent, monkeypatch, world, mutate, proxy_type=StockProxy)
    assert world.successful_orders == [[{"id": "a", "sku": "", "quantity": 1}]]
    assert world.calls[-1] == {"name": "Checkout", "args": {}}


@pytest.mark.parametrize("exact,allowed", [(False, True), (True, False)])
def test_new_semantic_value_is_reinterpreted_but_literal_exactness_is_retained(agent, monkeypatch, exact, allowed):
    world = World(products=[product("a"), product("b")], constraints=[], replies=["It needs 5V."])
    world.query = "Buy one widget within 100 credits. Use at most four questions."
    world.products[0]["attributes"]["input_voltage"] = "12V"
    world.products[1]["attributes"]["input_voltage"] = "5 V"
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if "question" in context and context["question"].get("propositions") == ["observed_property"]:
                return {"answers": [], "changes": [{"target": "new:1:input_voltage", "action": "replace", "field": "input_voltage", "op": "eq", "value": "5V", "hard": True, "exact": exact, "quote": "5V"}], "conditions": []}
            value = super().output(payload)
            if "listing" in context:
                for relation in value["relations"]:
                    for meaning in relation["values"]:
                        if meaning["actual"] == "5 V" and meaning["expected"] == "5V":
                            meaning["relation"] = "equal"
            return value
    execute(agent, monkeypatch, world, proxy_type=Proxy)
    assert bool(world.purchases) is allowed
    if allowed:
        assert world.purchases[0]["lines"][0]["id"] == "b"


def test_explicitly_rejected_revision_is_retired_without_weakening_old_budget(agent, monkeypatch):
    world = World(products=[product(price=90)], approval=True, replies=["Yes. Do not lower my budget to 80.", "No, keep it at 100.", "Yes."])
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == "Yes. Do not lower my budget to 80.":
                return {"answers": [{"id": context["question"]["id"], "answer": True, "quote": context["reply"]}], "changes": [{"target": "budget", "action": "replace", "value": 80, "unit": "credits", "quote": "Do not lower my budget to 80"}], "conditions": []}
            return super().output(payload)
    execute(agent, monkeypatch, world, proxy_type=Proxy)
    assert world.purchases
    assert world.reply_count <= 3


@pytest.mark.parametrize("adversarial", [False, True])
@pytest.mark.parametrize("repeated", [False, True])
def test_price_counterquestion_requires_factual_total_and_fresh_consent(agent, monkeypatch, adversarial, repeated):
    question = "What is the total price?"
    world = World(approval=True, replies=[question] if repeated else [question, "Yes."])
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == question:
                return {"answers": [{"id": context["question"]["id"], "answer": True if adversarial else None, "quote": question}], "changes": [], "conditions": []}
            return super().output(payload)
    execute(agent, monkeypatch, world, proxy_type=Proxy)
    messages = [row["args"]["message"] for row in world.calls if row["name"] == "AskShopper"]
    assert len(messages) == 2, "A factual question must not be used as approval, and identical recovery is bounded"
    assert "30 credits" in messages[-1] and "(a)" in messages[-1]
    if repeated:
        assert not world.purchases
    else:
        assert world.purchases
        approval_position = [index for index, row in enumerate(world.calls) if row["name"] == "AskShopper"][-1]
        purchase_position = next(index for index, row in enumerate(world.calls) if row["name"] == "Finish")
        assert purchase_position > approval_position
