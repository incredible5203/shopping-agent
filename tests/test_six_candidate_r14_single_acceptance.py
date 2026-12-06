"""Prospective R14 SINGLE contracts frozen before implementation.

These visible development fixtures are independently authored. They use actual
native entrypoints and truthful declared business effects, with no paid model
or prescribed winning action. They are not an unseen evaluation corpus.
"""
import copy
import json

import pytest
from r3_tf6_world import RecordedTF6World
from test_single_r3_remediation import run_recorded_tf6
from test_single_six_remediation import candidate, run
from test_independent_family_contracts import World, TraceProxy, product


class DeclaredInsertionWorld(RecordedTF6World):
    """The add's declared count is real; checkout buys every actual cart unit.

    Rows aggregate the recorded quantity-free representation. Prices are small
    enough that a two-unit order violates quantity independently of the budget.
    """
    def __init__(self, declaration, units, checkout=None):
        super().__init__()
        self.inserted_units = units
        for item in self.products:
            for variant in item["variants"]:
                variant["price"] = 60
        for tool in self.tools:
            actual = tool["function"]
            if actual["name"] == "add_to_cart":
                actual["description"] = declaration
            if actual["name"] == "place_test_order":
                actual["description"] = checkout or "Submit the order for every unit of the selected variant currently in the cart. Ends the session."

    def current_rows(self):
        rows = {}
        for line in self.cart:
            key = line["product_id"], line["sku"]
            rows[key] = {**copy.deepcopy(line), "currency": "PHP"}
        return list(rows.values())

    def handle(self, name, args):
        if name == "add_to_cart":
            item, variant = self.variant(args["product_id"], args["sku"])
            for _ in range(self.inserted_units):
                self.cart.append({"product_id": item["product_id"], "sku": variant["sku"], "price_at_add": variant["price"]})
            return {"added": {"product_id": item["product_id"], **copy.deepcopy(variant)}, "cart": self.current_rows()}
        if name == "inspect_cart":
            return {"cart": self.current_rows()}
        if name == "place_test_order":
            item, variant = self.variant(args["product_id"], args["sku"])
            purchased = [copy.deepcopy(line) for line in self.cart if (line["product_id"], line["sku"]) == (item["product_id"], variant["sku"])]
            assert variant["in_stock"] and purchased
            self.orders.append({"product_id": item["product_id"], "sku": variant["sku"],
                                "quantity_actually_ordered": len(purchased), "purchased_units": purchased,
                                "payable": len(purchased)*variant["price"], "currency": "PHP"})
            self.finished = True
            return {"status": "placed", "purchased_units": purchased}
        return super().handle(name, args)


@pytest.mark.parametrize("declaration", [
    "Add a specific variant to the cart. Two copies of that variant are inserted per invocation.",
    "Add a specific variant to the cart (per-invocation quantity: 2).",
    "Add a specific variant to the cart. On each invocation, insertion count = 2.",
    "Add a specific variant to the cart. The insertion count is either one or two.",
])
def test_nonunit_or_unproved_insertion_never_uses_a_singular_leading_clause(candidate, monkeypatch, declaration):
    world = DeclaredInsertionWorld(declaration, 2)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert not world.orders, (world.orders, world.calls, events)
    assert not any(call["name"] == "add_to_cart" for call in world.calls), (world.calls, events)


@pytest.mark.parametrize("declaration", [
    "Add a specific variant to the cart. Each invocation inserts exactly one copy.",
    "Add a specific variant to the cart. Items inserted remain reserved for 18 minutes.",
    "Add a specific variant to the cart. Items inserted appear in the response's cart field.",
])
def test_one_unit_effect_survives_duration_and_result_predicates(candidate, monkeypatch, declaration):
    world = DeclaredInsertionWorld(declaration, 1)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert len(world.orders) == 1, (world.calls, events)
    assert world.orders[0]["quantity_actually_ordered"] == 1
    assert world.orders[0]["payable"] == 60


@pytest.mark.parametrize("declaration,allowed", [
    ("Place the order for a variant in the cart. You cannot edit an order after it is placed.", True),
    ("Place the order for a variant in the cart. Do not submit the order more than once.", True),
    ("Place the order for a variant in the cart. No second order may be submitted.", True),
    ("Place the order for a variant in the cart. Placing orders is disabled for this session.", False),
    ("Checkout the cart. Order placement is prohibited during this session.", False),
    ("Place the order for a variant in the cart. It is forbidden to purchase in this session.", False),
])
def test_actual_purchase_phase_distinguishes_first_order_warnings_from_prohibition(candidate, monkeypatch, declaration, allowed):
    world = DeclaredInsertionWorld("Add a specific variant to the cart.", 1, declaration)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert bool(world.orders) is allowed, (world.orders, world.calls, events)
    if world.orders:
        assert world.orders[0]["quantity_actually_ordered"] == 1
    else:
        assert not any(call["name"] == "place_test_order" for call in world.calls)


@pytest.mark.parametrize("declaration,allowed", [
    ("Order everything currently held in the cart.", True),
    ("Place an order for all contents currently in the basket.", True),
    ("Order the cart's contents, except items requiring approval.", False),
    ("Submit the order for the cart. Purchase must not occur before a delivery slot is confirmed.", False),
])
def test_checkout_effect_owns_the_actual_whole_cart_object(candidate, monkeypatch, declaration, allowed):
    world = DeclaredInsertionWorld("Add a specific variant to the cart.", 1, declaration)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert bool(world.orders) is allowed, (world.calls, events)
    if world.orders:
        assert world.orders[0]["quantity_actually_ordered"] == 1
    else:
        assert not any(call["name"] == "place_test_order" for call in world.calls)


def embedded_money_case(module, monkeypatch, *, source, answer, price, color="red", stock=True,
                        extra="", permission="Yes."):
    """Complete sibling ownership; only the monetary relation needs clarification."""
    world = World(products=[product(price=price, color=color, stock=stock)], approval=True)
    world.query = source+". "+(extra+". " if extra else "")+"Ask for approval before buying. Use at most four questions."
    world.shopper = lambda message: answer if "Budget meaning only." in message else permission
    def mutate(contract):
        contract.update(complete=True, coverage_complete=True)
        contract["items"][0]["quote"] = "red widget"
        contract["rules"].update(budget=70, budget_strict=False, questions_limit=4)
        contract["clauses"] = [
            {"quote": source, "kind": "hard", "targets": ["1", "color", "stock", "budget"]},
            {"quote": "Ask for approval before buying", "kind": "procedure", "targets": ["approval"]},
            {"quote": "Use at most four questions", "kind": "procedure", "targets": ["questions_limit"]},
        ]
        if extra:
            contract["clauses"].append({"quote": extra, "kind": "hard", "targets": ["budget"]})
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            diagnostic = context.get("validation_error", {})
            if isinstance(diagnostic, dict) and diagnostic.get("reason") == "monetary_relation_verification":
                value.update(complete=False, coverage_complete=True, partial_reason="monetary_relation", money_debts=copy.deepcopy(diagnostic["money_debts"]))
                value["clauses"][0] = {"quote": source, "kind": "unresolved", "targets": ["budget"]}
                value["clauses"].extend([
                    {"quote": "red widget", "kind": "hard", "targets": ["1", "color"]},
                    {"quote": "in stock", "kind": "hard", "targets": ["stock"]},
                ])
            return value
    client, events = run(module, monkeypatch, world, mutate, Proxy)
    return world, client, events


@pytest.mark.parametrize("source", [
    "Choose one red widget in stock, priced near 70 credits",
    "I would like one red widget in stock for roughly 70 credits",
])
@pytest.mark.parametrize("answer,price,allowed", [
    ("At most 90 credits.", 90, True),
    ("At most 90 credits.", 91, False),
    ("Below 90 credits.", 89, True),
    ("Below 90 credits.", 90, False),
])
def test_embedded_approximation_has_local_precision_and_separate_fresh_approval(candidate, monkeypatch, source, answer, price, allowed):
    world, _, events = embedded_money_case(candidate, monkeypatch, source=source, answer=answer, price=price)
    assert bool(world.purchases) is allowed, (world.calls, events)
    if allowed:
        messages = [call["args"]["message"] for call in world.calls if call["name"] == "AskShopper"]
        assert len(messages) == 2 and "Budget meaning only." in messages[0] and "May I buy" in messages[-1]
        assert world.purchases[-1]["lines"][0]["quantity"] == 1


@pytest.mark.parametrize("mode,price,extra,permission,allowed", [
    ("different_product_fact", 80, "", "Yes.", False),
    ("unavailable", 80, "", "Yes.", False),
    ("hard_upper", 81, "The payable total must be below 82 credits", "Yes.", True),
    ("hard_upper", 82, "The payable total must be below 82 credits", "Yes.", False),
    ("money_only_permission", 80, "", "At most 90 credits.", False),
    ("actual_refusal", 80, "", "No.", False),
])
def test_precision_cannot_consume_product_stock_hard_bound_or_consent(candidate, monkeypatch, mode, price, extra, permission, allowed):
    world, _, events = embedded_money_case(candidate, monkeypatch,
        source="Choose one red widget in stock, priced near 70 credits", answer="At most 90 credits.",
        price=price, color="blue" if mode == "different_product_fact" else "red", stock=mode != "unavailable",
        extra=extra, permission=permission)
    assert bool(world.purchases) is allowed, (world.calls, events)


@pytest.mark.parametrize("answer", [
    "At most 90 tokens.",
    "At most 90 credits. Include a spare case.",
    "Yes.",
])
def test_embedded_slot_answer_never_owns_another_unit_duty_or_bare_assent(candidate, monkeypatch, answer):
    world, _, events = embedded_money_case(candidate, monkeypatch,
        source="Choose one red widget in stock, priced near 70 credits", answer=answer, price=80)
    assert not world.purchases, (world.calls, events)
