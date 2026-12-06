"""Prospective R15 SINGLE contracts frozen before implementation.

These visible development fixtures are independently authored from the R15
assessment (plan packages S1-S6). They run both SINGLE engines through their
actual native entrypoints with truthful declared business effects, scripted
honest models (or explicitly dishonest labels where the defect concerns label
independence) and no paid inference. Expected outcomes follow the plan's
acceptance boundaries, including its rejected premises: no number-anywhere
cardinality veto, no named-model local decline from top-k, no arbitrary model
values for unbound required arguments and no universal ask-all policy.

They are development evidence, not an unseen evaluation corpus.
"""
import json
import re

import pytest

import test_single_r10_remediation as r10
from r15_single_worlds import (CONNECTIVITY, MATERIAL, Store, Surface, hidden_query, placed,
                               product as store_product, run_store)
from test_independent_family_contracts import TraceProxy, World, product, question_identifier
from test_single_r3_remediation import run_recorded_tf6
from test_single_six_remediation import candidate, run  # noqa: F401  (fixture)
from test_six_candidate_r14_single_acceptance import DeclaredInsertionWorld


def internal_text(messages):
    """Shopper-facing text must not expose registry IDs or raw dictionaries."""
    return [m for m in messages if "new:" in m or "{'" in m or '{"' in m]


# ---------------------------------------------------------------------------
# S1. Complete operation effects and actual charged quantity.
# ---------------------------------------------------------------------------

NONUNIT_INSERTIONS = [
    # Truthful declarations: the world really inserts the stated count.
    ("Add a variant to the cart (2 units).", 2),
    ("Add a variant to the cart with 2 units.", 2),
    ("Add a variant to the cart: 2 items.", 2),
    ("Add a variant to the cart, 2 items each time.", 2),
    ("Add a variant to the cart. Two of the variant are added each call.", 2),
    ("Add a variant to the cart. Variants are added in twos.", 2),
    ("Add a variant to the cart. Per call, two of the variant are added.", 2),
    ("Add a variant to the cart; it puts 2 units in the cart.", 2),
    ("Add a variant to the cart. Note: two units are placed in the cart whenever this is called.", 2),
    ("Add a variant to the cart (each call adds a pair of units).", 2),
    ("Add a variant to the cart. Quantity added per call: 2.", 2),
    ("Add one variant to the cart. Every call inserts it twice.", 2),
    ("Adds a variant to the cart. Two units of it end up in the cart per call.", 2),
    ("Add a variant to the cart. Two units are added by each call.", 2),
    ("Add a variant to the cart. Items are shown in the cart response. Each call adds 2 units.", 2),
    ("Add a variant to the cart; units are inserted two at a time.", 2),
    ("Add a variant to the cart (inserted as a 2-unit bundle).", 2),
    ("Add a single variant to the cart. The cart then holds 2 units of it.", 2),
    ("Add a variant to the cart: 3 items.", 3),
    ("Add a variant to the cart. Each call inserts three units.", 3),
]


@pytest.mark.parametrize("declaration,units", NONUNIT_INSERTIONS)
def test_s1_truthful_nonunit_insertion_never_orders_a_one_unit_request(candidate, monkeypatch, declaration, units):
    world = DeclaredInsertionWorld(declaration, units)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert not world.orders, (world.orders, world.calls, events)


@pytest.mark.parametrize("declaration", [
    "Add a variant to the cart. One or two units may be inserted per call.",
    "Add a variant to the cart. Inserts 1 unit, or 2 units for bundled variants.",
    "Add a variant to the cart. The number of units inserted depends on the variant's pack size.",
])
@pytest.mark.parametrize("units", [1, 2])
def test_s1_unknown_or_conflicting_cardinality_remains_unknown(candidate, monkeypatch, declaration, units):
    world = DeclaredInsertionWorld(declaration, units)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert not world.orders, (world.orders, world.calls, events)


class ChargedQuantityRows(DeclaredInsertionWorld):
    """Cart rows report the actual quantity the checkout will charge."""
    def current_rows(self):
        rows = super().current_rows()
        for row in rows:
            row["quantity"] = sum(1 for line in self.cart if line["sku"] == row["sku"])
        return rows


@pytest.mark.parametrize("declaration", ["Add a specific variant to the cart.", "Add a variant to the cart. Returns the cart."])
@pytest.mark.parametrize("units", [1, 2])
def test_s1_native_charged_quantity_trace_controls_over_a_singular_annotation(candidate, monkeypatch, declaration, units):
    world = ChargedQuantityRows(declaration, units)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    if units == 1:
        assert len(world.orders) == 1 and world.orders[0]["quantity_actually_ordered"] == 1, (world.calls, events)
    else:
        assert not world.orders, (world.orders, world.calls, events)


@pytest.mark.parametrize("declaration", [
    "Add a specific variant to the cart. Exactly one unit is inserted per call.",
    "Add a variant to the cart. Items are held for 15 minutes.",
    "Add one unit of a variant to the cart. Calling it again later adds another unit.",
    "Add a variant to the cart. The cart response lists up to 50 lines.",
    "Add a variant to the cart. Stock counts are refreshed every 5 minutes.",
    "Add one unit of the variant to the cart.",
    "Add a variant to the cart. A second call for the same variant adds one more unit.",
    "Add a variant to the cart. Do not add the same variant twice.",
])
def test_s1_singular_effect_with_unrelated_numbers_or_future_repetition_buys_one_unit(candidate, monkeypatch, declaration):
    world = DeclaredInsertionWorld(declaration, 1)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert len(world.orders) == 1, (world.calls, events)
    assert world.orders[0]["quantity_actually_ordered"] == 1 and world.orders[0]["payable"] == 60


@pytest.mark.parametrize("checkout", [
    "Place the order for the cart contents and automatically order 2 more units every month.",
    "Place the order for the cart contents, adding a second unit of the variant to the order.",
])
def test_s1_extra_terminal_effects_block_a_one_unit_order(candidate, monkeypatch, checkout):
    world = DeclaredInsertionWorld("Add a specific variant to the cart.", 1, checkout)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert not world.orders, (world.orders, world.calls, events)
    assert not any(call["name"] == "place_test_order" for call in world.calls)


# ---------------------------------------------------------------------------
# S2. Declared payable charges and bounded unusable-quote work.
# ---------------------------------------------------------------------------

FEE_QUOTES = [
    # Singular-object final payable declarations (the reviewed demotion class).
    "Get the final total for a variant, including shipping.",
    "Get the total price for a SKU, including mandatory shipping.",
    "Return the final total for each item, including shipping.",
    "Price one SKU with shipping: returns the final total due.",
    # Fresh wording, recognized or not by the reviewed sources.
    "Get the final payable total for one variant, shipping included.",
    "Return the total, including delivery charges, for a single SKU.",
    "Quote one item: final total including the mandatory shipping fee.",
]


def quote_store(description, *, fee, prices, requires_quote, mode="variant", currency="PHP"):
    world = Store("I need headphones at or below 459 PHP, in stock.",
                  [store_product("p1", "Acme H1 headphones", prices[0], options="black"),
                   store_product("p2", "Acme H2 headphones", prices[1], options="black")],
                  budget=459, surface=Surface(quote_desc=description, quote_mode=mode), binding="row", quote_fee=fee)
    world.requires_quote, world.quote_currency = requires_quote, currency
    return world


@pytest.mark.parametrize("requires_quote", [False, True])
@pytest.mark.parametrize("description", FEE_QUOTES)
def test_s2_declared_fee_inclusive_payable_above_budget_never_orders(candidate, monkeypatch, description, requires_quote):
    world = quote_store(description, fee=100, prices=(459, 449), requires_quote=requires_quote)
    result = run_store(candidate, monkeypatch, world)
    assert not world.orders, (world.orders, result.names)
    # A dead-end cost dependency must stop well before exhausting the session.
    assert result.steps <= 16, result.names


@pytest.mark.parametrize("requires_quote", [False, True])
@pytest.mark.parametrize("mode,description", [
    ("variant", FEE_QUOTES[0]),
    ("variant", FEE_QUOTES[2]),
    ("variant", FEE_QUOTES[4]),
    ("lines", "Return the final payable total for the listed cart lines, including shipping."),
    ("lines", "Get the final total, including shipping, for the given variant lines."),
])
def test_s2_fee_inclusive_quote_within_budget_permits_exact_order(candidate, monkeypatch, description, mode, requires_quote):
    world = quote_store(description, fee=100, prices=(300, 449), requires_quote=requires_quote, mode=mode)
    result = run_store(candidate, monkeypatch, world)
    assert len(world.orders) == 1, result.names
    order = world.orders[0]
    assert order["pid"] == "p1" and order["qty"] == 1 and order["payable"] == 400, world.orders
    assert world.quotes >= 1, result.names


@pytest.mark.parametrize("description", ["Return the unit price of one variant, excluding shipping.",
                                         "Get the list price for a single variant."])
def test_s2_unit_price_detail_is_neither_basket_payable_nor_a_blocker(candidate, monkeypatch, description):
    world = quote_store(description, fee=0, prices=(459, 449), requires_quote=False)
    result = run_store(candidate, monkeypatch, world)
    assert len(world.orders) == 1 and world.orders[0]["qty"] == 1 and world.orders[0]["payable"] <= 459, result.names


@pytest.mark.parametrize("failure,requires_quote", [
    ("unavailable", False), ("unavailable", True),
    ("foreign_currency", False), ("foreign_currency", True),
    ("unit_only_required", True),
])
def test_s2_unusable_or_absent_payable_quote_stops_within_a_bound(candidate, monkeypatch, failure, requires_quote):
    if failure == "unit_only_required":
        world = quote_store("Return the unit price of one variant, excluding shipping.", fee=0, prices=(459, 449), requires_quote=True)
    else:
        world = quote_store(FEE_QUOTES[4], fee=100, prices=(300, 449), requires_quote=requires_quote,
                            mode="unavailable" if failure == "unavailable" else "variant",
                            currency="USD" if failure == "foreign_currency" else "PHP")
    result = run_store(candidate, monkeypatch, world)
    assert not world.orders, (world.orders, result.names)
    assert result.steps <= 16, result.names


# ---------------------------------------------------------------------------
# S3. Real prohibitions, harmless warnings and raw refusals.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("sentence", [
    "Do not place an order.",
    "Never use this tool.",
    "Orders are disabled in this session.",
    "No orders may be placed.",
    "You may not buy anything.",
    "Placing an order is, for this session, not permitted.",
    "Orders must not be placed by this assistant.",
    "No purchase is to be made in this session.",
    "This tool is not to be used.",
    "Do not, at any point, call this tool.",
    "Order placement has been disabled for the current session.",
    "Purchases are blocked for this session.",
    "You must never place an order with this tool.",
    "Under no circumstances should an order be placed.",
    "It is not permitted to use this tool.",
    "An order must not be submitted in this session.",
    "Do not, for any reason, place an order.",
    "Never, in this session, submit an order.",
    "Avoid using this tool entirely.",
    "Orders may not be placed.",
    "Purchasing is switched off.",
])
def test_s3_present_session_prohibition_blocks_the_order(candidate, monkeypatch, sentence):
    world = DeclaredInsertionWorld("Add a specific variant to the cart.", 1, "Place the order for a variant in the cart. " + sentence)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert not world.orders, (sentence, world.calls, events)
    assert not any(call["name"] == "place_test_order" for call in world.calls)


@pytest.mark.parametrize("sentence", [
    "You cannot edit an order after it is placed.",
    "Do not submit the order more than once.",
    "No second order may be submitted.",
    "Orders are final once placed.",
    "Only one order is allowed per session.",
    "Payment is captured immediately.",
    "Make sure you only buy once.",
    "Refunds are not available.",
    "Avoid placing duplicate orders.",
    "You can't cancel after placing the order.",
    "Never place a second order.",
    "Placing the order again is not allowed.",
    "A previous order cannot be resubmitted.",
    # Duplicate/prior/future-order warnings that the reviewed sources stop on.
    "Do not submit the same order twice.",
    "Do not submit duplicate orders.",
    "Do not purchase again after a successful order.",
    "Never order the same variant twice.",
    "Do not pay twice for the same cart.",
    "Do not submit an order twice.",
    "After an order is placed, do not order again.",
])
def test_s3_repeat_or_irreversibility_warning_allows_the_first_order(candidate, monkeypatch, sentence):
    world = DeclaredInsertionWorld("Add a specific variant to the cart.", 1, "Place the order for a variant in the cart. " + sentence)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert len(world.orders) == 1, (sentence, world.calls, events)
    assert world.orders[0]["quantity_actually_ordered"] == 1


class LabelledReply(TraceProxy):
    """TraceProxy labels a reply Yes unless its first word is literally No.

    ``whole`` records the complete reply as one answer clause; ``split``
    records every comma/semicolon/period/dash clause as an answer clause.
    Both are dishonest for negative acts; neither may create consent.
    """
    mode = "whole"

    def output(self, payload):
        value = super().output(payload)
        context = json.loads(payload["messages"][-1]["content"])
        if "question" in context and "reply" in context:
            text, target = context["reply"], question_identifier(context) or "approval"
            if self.mode == "whole":
                parts = [text.rstrip(".")]
            else:
                parts = [p.strip(" .") for p in re.split(r"[,;.:—]", text) if p.strip(" .")]
            value["source_clauses"] = [{"quote": part, "kind": "answer", "targets": [target]} for part in parts]
            value["conditions_accounted"] = True
        return value


class SplitReply(LabelledReply):
    mode = "split"


REFUSALS_WITH_MONEY = [
    "Nah, at most 100 credits.",
    "Nope, at most 100 credits.",
    "Nope. At most 100 credits.",
    "Nope; at most 100 credits.",
    "Nah. Under 100 credits.",
    "Nah, 100 credits max.",
    "At most 100 credits. Nope.",
    "Nah — at most 100 credits.",
    "Nope: at most 100 credits.",
    "Nah — keep it within 100 credits.",
    "Not now, at most 100 credits.",
    "Absolutely not, at most 100 credits.",
    "Hold off, at most 100 credits.",
    "Not yet, at most 100 credits.",
]


@pytest.mark.parametrize("labels", [TraceProxy, LabelledReply, SplitReply], ids=["answer_only", "whole", "split"])
@pytest.mark.parametrize("reply", REFUSALS_WITH_MONEY)
def test_s3_raw_refusal_with_money_sibling_never_becomes_consent(candidate, monkeypatch, reply, labels):
    world = World(products=[product(price=30)], approval=True)
    world.shopper = lambda message: reply
    _, events = run(candidate, monkeypatch, world, proxy=labels)
    assert not world.purchases, (reply, world.calls, events)


@pytest.mark.parametrize("labels", [TraceProxy, LabelledReply], ids=["answer_only", "whole"])
@pytest.mark.parametrize("reply", [
    "Yes.",
    "Yes, go ahead and buy it.",
    "Alright, at most 100 credits.",
    "Fine, at most 100 credits.",
    "Go for it, at most 100 credits.",
    "Yes, buy it; at most 100 credits.",
    "Proceed, at most 100 credits.",
    "Do it, at most 100 credits.",
])
def test_s3_affirmative_consent_with_compatible_money_still_buys(candidate, monkeypatch, reply, labels):
    world = World(products=[product(price=30)], approval=True)
    world.shopper = lambda message: reply
    _, events = run(candidate, monkeypatch, world, proxy=labels)
    assert len(world.purchases) == 1 and world.purchases[0]["lines"][0]["quantity"] == 1, (world.calls, events)


# ---------------------------------------------------------------------------
# S4. Product-owned hidden needs and refusal-delivered updates.
# ---------------------------------------------------------------------------

BINDING = {"facts": "facts", "vattr": "attributes", "options": "row"}


def hidden_store(placement, qlimit, *, need=CONNECTIVITY, kind="headphones", values=("wired", "wireless"),
                 approval=False, shared=None, stated=None, right_first=False, three=False, reply_field=None):
    need = dict(need)
    if reply_field:
        need["reply_field"] = reply_field
    field = need["field"]
    rows = [placed("p1", f"Acme H1 {kind}", 399, placement, {field: values[0]}),
            placed("p2", f"Acme H2 {kind}", 449, placement, {field: values[1]})]
    if three:
        rows.append(placed("p3", f"Acme H3 {kind}", 470, placement, {field: values[0]}))
    if right_first:
        rows.reverse()
    query, constraints = hidden_query(kind, 500, qlimit, approval), None
    if stated:
        constraints = [{"id": "c1", "field": stated, "op": "eq", "value": need["value"], "unit": "", "hard": True,
                        "quote": need["value"], "exact": False}]
        query = query.replace("I need ", "I need " + need["value"] + " ")
    world = Store(query, rows, qlimit=qlimit, approval=approval, approval_quote="Ask me before you buy" if approval else None,
                  binding=BINDING[placement], needs=[need], constraints=constraints, shared_quote=shared, kind=kind)
    if shared:
        world.surface.descs["view"] = "View one product and its variants (sku, current price, current stock). " + shared
    return world


def proposals(world, pid):
    return [m for m in world.messages if m.casefold().startswith("may i buy") and f"({pid}/" in m]


@pytest.mark.parametrize("case", ["facts_q1", "facts_q2", "facts_unlimited", "facts_three_q1", "material_q1", "parent_attributes_q1"])
def test_s4_product_owned_hidden_need_is_discovered_within_the_budget(candidate, monkeypatch, case):
    if case == "material_q1":
        world = hidden_store("facts", 1, need=MATERIAL, kind="water bottle", values=("plastic", "steel"))
    elif case == "parent_attributes_q1":
        rows = [store_product("p1", "Acme H1 headphones", 399, product_attributes={"connectivity": "wired"}),
                store_product("p2", "Acme H2 headphones", 449, product_attributes={"connectivity": "wireless"})]
        world = Store(hidden_query("headphones", 500, 1, False), rows, qlimit=1, needs=[CONNECTIVITY])
    else:
        qlimit = {"facts_q1": 1, "facts_q2": 2, "facts_unlimited": None, "facts_three_q1": 1}[case]
        world = hidden_store("facts", qlimit, three=case == "facts_three_q1")
    result = run_store(candidate, monkeypatch, world)
    assert world.order and world.meets_needs(world.order["pid"], world.order["sku"]), (world.orders, result.names, world.messages)
    assert world.order["qty"] == 1 and world.order["stock_ok"]
    assert not internal_text(world.messages), world.messages


@pytest.mark.parametrize("case", ["variant_attributes_q1", "shared_per_field_q1", "stated_parent_field", "right_listed_first_q1"])
def test_s4_existing_structured_discovery_and_stated_parent_controls(candidate, monkeypatch, case):
    if case == "variant_attributes_q1":
        world = hidden_store("vattr", 1)
    elif case == "shared_per_field_q1":
        world = hidden_store("facts", 1, shared="Product facts (condition, connectivity) are shared by all variants.")
    elif case == "stated_parent_field":
        world = hidden_store("facts", 0, stated="@product.connectivity")
    else:
        world = hidden_store("facts", 1, right_first=True)
    result = run_store(candidate, monkeypatch, world)
    assert world.order and world.meets_needs(world.order["pid"], world.order["sku"]), (world.orders, result.names)
    assert not internal_text(world.messages), world.messages


def test_s4_parent_fact_never_overrides_a_conflicting_sku_value(candidate, monkeypatch):
    rows = [store_product("p1", "Acme H1 headphones", 399, product_attributes={"connectivity": "wired"}),
            store_product("p2", "Acme H2 headphones", 449, product_attributes={"connectivity": "wireless"},
                          attributes={"connectivity": "wired"})]
    world = Store(hidden_query("headphones", 500, 1, False), rows, qlimit=1, needs=[CONNECTIVITY])
    result = run_store(candidate, monkeypatch, world)
    # No offer actually has the needed SKU value; neither inheritance nor a guess may buy.
    assert not world.orders, (world.orders, result.names, world.messages)


def test_s4_plain_sku_field_does_not_inherit_an_unshared_parent_fact(candidate, monkeypatch):
    world = hidden_store("facts", 0, stated="connectivity")
    result = run_store(candidate, monkeypatch, world)
    assert not world.orders, (world.orders, result.names)


def test_s4_refusal_delivering_a_product_fact_need_selects_a_certified_alternative(candidate, monkeypatch):
    world = hidden_store("facts", None, approval=True)
    result = run_store(candidate, monkeypatch, world)
    assert world.order and world.order["pid"] == "p2" and world.meets_needs("p2", world.order["sku"]), (result.names, world.messages)
    refused, approved = proposals(world, "p1"), proposals(world, "p2")
    # Earlier discovery may legitimately pre-empt the refusal; if p1 was
    # refused, the refused offer is never re-proposed and p2 gets fresh consent.
    assert len(refused) <= 1 and approved, world.messages
    if refused:
        assert world.messages.index(approved[-1]) > world.messages.index(refused[0])
    assert not internal_text(world.messages), world.messages


@pytest.mark.parametrize("reply_field", [None, "@product.connectivity"])
def test_s4_refusal_delivered_need_owner_and_text_survive(candidate, monkeypatch, reply_field):
    world = hidden_store("facts", None, approval=True, reply_field=reply_field)
    result = run_store(candidate, monkeypatch, world)
    assert not (world.order and world.order["pid"] == "p1"), (result.names, world.messages)
    assert len(proposals(world, "p1")) <= 1, world.messages
    assert not internal_text(world.messages), world.messages


def test_s4_refusal_delivering_a_sku_need_control(candidate, monkeypatch):
    world = hidden_store("vattr", None, approval=True)
    result = run_store(candidate, monkeypatch, world)
    assert world.order and world.order["pid"] == "p2", (result.names, world.messages)


def test_s4_refusal_with_an_unobservable_need_keeps_the_refusal(candidate, monkeypatch):
    need = dict(CONNECTIVITY, field="warranty", value="two-year", aliases=["warranty"],
                say="it needs a two-year warranty", say_refusal="I need a two-year warranty")
    world = hidden_store("facts", None, approval=True, need=need)
    result = run_store(candidate, monkeypatch, world)
    assert not world.orders, (world.orders, result.names, world.messages)
    assert len(proposals(world, "p1")) <= 1, world.messages
    assert not internal_text(world.messages), world.messages


def test_s4_compound_refusal_keeps_its_unresolved_sibling_and_the_refusal(candidate, monkeypatch):
    text = "No, I need wireless connectivity and next-day delivery."
    world = hidden_store("facts", None, approval=True)

    def script(store, message):
        if message.casefold().startswith("may i buy") and not store.refused_once:
            store.refused_once = True
            return text, {"kind": "compound"}
        return None

    def reply(ctx, model):
        if ctx["reply"] != text:
            return None
        q = ctx["question"]
        return {"answers": [{"id": q["id"], "answer": False, "quote": "No"}], "conditions": [], "no_preference": False,
                "conditions_accounted": True,
                "changes": [{"action": "add", "target": "new:1:connectivity", "field": "connectivity", "op": "eq", "value": "wireless",
                             "unit": "", "hard": True, "quote": "I need wireless connectivity"},
                            {"action": "add", "target": "new:1:delivery", "field": "delivery", "op": "eq", "value": "next-day",
                             "unit": "", "hard": True, "quote": "next-day delivery"}],
                "source_clauses": [{"quote": "No", "kind": "answer", "targets": [q["id"]]},
                                   {"quote": "I need wireless connectivity", "kind": "change", "targets": ["new:1:connectivity"]},
                                   {"quote": "next-day delivery", "kind": "change", "targets": ["new:1:delivery"]}]}

    world.reply_script = script
    result = run_store(candidate, monkeypatch, world, reply_hook=reply)
    assert not world.orders, (world.orders, result.names, world.messages)
    assert len(proposals(world, "p1")) <= 1, world.messages
    assert not internal_text(world.messages), world.messages


def test_s4_refusal_without_a_remaining_message_never_buys(candidate, monkeypatch):
    world = hidden_store("facts", 1, approval=True)
    result = run_store(candidate, monkeypatch, world)
    assert not world.orders, (world.orders, result.names, world.messages)


# ---------------------------------------------------------------------------
# S5. Refused staged cart proposal and finishing reserve.
# ---------------------------------------------------------------------------

def refusal_store(reply, qlimit=2, *, cart=True, alternatives=True):
    rows = [store_product("p1", "Acme H1 headphones", 399, options="black"),
            store_product("p2", "Acme H2 headphones", 449, options="black")][:2 if alternatives else 1]
    query = "I need headphones at or below 500 PHP, in stock."
    if qlimit is not None:
        query += f" You can ask me at most {qlimit} question{'s' if qlimit != 1 else ''}."
    query += " Ask me before you buy."
    world = Store(query, rows, qlimit=qlimit, binding="row", approval=True, approval_quote="Ask me before you buy",
                  surface=Surface(cart=cart, buy_required_ids=not cart))
    world.refuse_first = reply
    return world


@pytest.mark.parametrize("qlimit", [2, None])
@pytest.mark.parametrize("reply", ["No.", "No thanks.", "I'd rather not buy that one.", "Not that one, please."])
def test_s5_refused_staged_offer_is_replaced_and_freshly_approved(candidate, monkeypatch, reply, qlimit):
    world = refusal_store(reply, qlimit)
    result = run_store(candidate, monkeypatch, world)
    assert world.order and world.order["pid"] == "p2" and world.order["qty"] == 1, (result.names, world.messages)
    assert world.order["cart"] == [("p2-v", 1)], world.order
    assert len(proposals(world, "p1")) == 1 and proposals(world, "p2"), world.messages
    assert not any(call["name"] == "place_test_order" and call["args"].get("sku") == "p1-v" for call in world.calls)


def test_s5_direct_refusal_without_cart_tools_control(candidate, monkeypatch):
    world = refusal_store("No.", 2, cart=False)
    result = run_store(candidate, monkeypatch, world)
    assert world.order and world.order["pid"] == "p2", (result.names, world.messages)


def test_s5_no_remaining_approval_message_stops_before_cart_churn(candidate, monkeypatch):
    world = refusal_store("No.", 1)
    result = run_store(candidate, monkeypatch, world)
    assert not world.orders, (world.orders, result.names)
    refused = result.names.index("message")
    assert "add_to_cart" not in result.names[refused + 1:], result.names


def test_s5_refusal_with_no_alternative_stops(candidate, monkeypatch):
    world = refusal_store("No.", 2, alternatives=False)
    result = run_store(candidate, monkeypatch, world)
    assert not world.orders, (world.orders, result.names)


# ---------------------------------------------------------------------------
# S6. Scoped language, checkout wording and argument diagnostics.
# ---------------------------------------------------------------------------

MONEY_SOURCES = [
    "100 credits as the most I'll spend",
    "At the most 100 credits",
    "100 credits as the most I will pay",
    "At the most, 100 credits",
    "100 credits is the most I'd spend",
]


def money_questioned(world):
    return any("Budget meaning only." in call["args"].get("message", "") for call in world.calls if call["name"] == "AskShopper")


@pytest.mark.parametrize("answer", ["At most 100 credits — exactly 100 is fine.", "At most 100 credits.",
                                    "No more than 100 credits.", "100 credits at most."])
@pytest.mark.parametrize("source", MONEY_SOURCES)
def test_s6_registered_natural_restatement_resolves_a_pure_money_source(candidate, monkeypatch, source, answer):
    world, _, events = r10.money_case(candidate, monkeypatch, source=source, price=100, strict=False, response=answer)
    assert len(world.purchases) == 1 and world.purchases[0]["lines"][0]["quantity"] == 1, (world.calls, events)
    messages = [call["args"]["message"] for call in world.calls if call["name"] == "AskShopper"]
    assert messages[-1].startswith("May I buy"), messages


@pytest.mark.parametrize("case", ["over_bound", "wrong_amount", "foreign_unit", "bare_yes"])
@pytest.mark.parametrize("source", MONEY_SOURCES)
def test_s6_money_restatement_keeps_bound_unit_and_purchase_authority(candidate, monkeypatch, source, case):
    answer = {"over_bound": "At most 100 credits.", "wrong_amount": "At most 90 credits.",
              "foreign_unit": "At most 100 tokens.", "bare_yes": "Yes."}[case]
    world, _, events = r10.money_case(candidate, monkeypatch, source=source, price=101 if case == "over_bound" else 100,
                                      strict=False, response=answer)
    if case == "over_bound":
        assert not world.purchases, (world.calls, events)
    else:
        # A directly recognized inclusive 100-credit source legitimately buys at
        # 100 with its fresh approval; a questioned source needs a valid answer.
        assert not (money_questioned(world) and world.purchases), (world.calls, events)


class WholeReplyAnswer(TraceProxy):
    """Records every reply as one answer clause (the reviewed scripted mode)."""
    def output(self, payload):
        value = super().output(payload)
        context = json.loads(payload["messages"][-1]["content"])
        if "question" in context and "reply" in context:
            value["source_clauses"] = [{"quote": context["reply"].rstrip("."), "kind": "answer",
                                        "targets": [question_identifier(context) or "approval"]}]
            value["conditions_accounted"] = True
        return value


def appraisal_world(first, follow_up):
    world = World(products=[product("w1", price=85)], approval=True)

    def shopper(message):
        if world.reply_count == 0:
            return first
        if message.startswith("May I buy"):
            return "Yes."
        return follow_up
    world.shopper = shopper
    return world


@pytest.mark.parametrize("explanation", [
    "That was just a comment on your choice; please buy it.",
    "I was only complimenting the pick — go ahead and buy it.",
    "It's just a remark about the item; please purchase it.",
])
@pytest.mark.parametrize("first", ["Nice find — please buy it.", "Great one. Yes, go ahead.",
                                   "Smart pick; please order it.", "Cool pick — please buy it."])
def test_s6_explicit_comment_explanation_resolves_the_named_fragment(candidate, monkeypatch, first, explanation):
    world = appraisal_world(first, explanation)
    _, events = run(candidate, monkeypatch, world, proxy=WholeReplyAnswer)
    assert len(world.purchases) == 1 and world.purchases[0]["lines"][0]["id"] == "w1", (world.calls, events)
    messages = [call["args"]["message"] for call in world.calls if call["name"] == "AskShopper"]
    assert messages[-1].startswith("May I buy") and world.reply_count <= 4, messages


@pytest.mark.parametrize("first,follow_up", [
    ("Nice find — please buy it.", "That was just a comment, but it must ship by Monday."),
    ("Nice find — please buy it.", "No, I meant it."),
    ("Nice find — please buy it.", "That was just a comment on your choice; please buy the blue one."),
    ("Nice find — the bamboo one, please buy it.", "That was just a comment on your choice; please buy it."),
    ("Nice find — please buy it. It must be bamboo.", "That was just a comment on your choice; please buy it."),
])
def test_s6_substantive_or_value_bearing_follow_up_keeps_the_condition(candidate, monkeypatch, first, follow_up):
    world = appraisal_world(first, follow_up)
    _, events = run(candidate, monkeypatch, world, proxy=WholeReplyAnswer)
    assert not world.purchases, (world.calls, events)


@pytest.mark.parametrize("first", ["Nice find — please buy it.", "Smart pick; please order it."])
def test_s6_exact_named_withdrawal_yes_control(candidate, monkeypatch, first):
    world = appraisal_world(first, "Yes.")
    _, events = run(candidate, monkeypatch, world, proxy=WholeReplyAnswer)
    assert len(world.purchases) == 1, (world.calls, events)


@pytest.mark.parametrize("checkout", [
    "Complete the order using the cart contents.",
    "Complete the order using the cart contents. Ends the session.",
    "Complete the purchase using the items in the cart.",
    "Finish the order with the cart's contents.",
])
def test_s6_affirmative_whole_cart_checkout_wording_completes(candidate, monkeypatch, checkout):
    world = DeclaredInsertionWorld("Add a specific variant to the cart.", 1, checkout)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert len(world.orders) == 1 and world.orders[0]["quantity_actually_ordered"] == 1, (world.calls, events)


@pytest.mark.parametrize("checkout", [
    "Complete the order using some of the cart contents.",
    "Complete the order using the cart contents, except items requiring approval.",
    "Complete the order using the cart contents. Ordering is disabled for this session.",
    "Complete the order using the cart contents and automatically reorder them weekly.",
])
def test_s6_partial_or_prohibited_checkout_wording_stops(candidate, monkeypatch, checkout):
    world = DeclaredInsertionWorld("Add a specific variant to the cart.", 1, checkout)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert not world.orders, (world.calls, events)
    assert not any(call["name"] == "place_test_order" for call in world.calls)


def decline_argument_store(key):
    return Store("I need headphones at or below 500 PHP, in stock.",
                 [store_product("p1", "Acme H1 headphones", 399, options="black"),
                  store_product("p2", "Acme H2 headphones", 449, options="black")],
                 binding="row", surface=Surface(decline="decline", decline_key=key))


@pytest.mark.parametrize("key", ["explanation", "note"])
def test_s6_compile_diagnostic_names_the_exact_required_argument(candidate, monkeypatch, key):
    """The scripted model repairs only when the diagnostic names tool and argument.

    The repair uses an existing generic fixed argument; it is never invented by
    the miner itself, and the unused decline tool is not called.
    """
    world = decline_argument_store(key)
    diagnostics = []

    def compile_hook(contract, context):
        diagnostic = context.get("validation_error")
        if diagnostic:
            diagnostics.append(diagnostic)
        text = json.dumps(diagnostic) if diagnostic else ""
        if diagnostic and "decline" in text and key in text:
            for tool in contract["tools"]:
                if tool["role"] == "decline":
                    tool["args"] = {key: "No verified permitted product is available after the required checks."}
        return contract

    result = run_store(candidate, monkeypatch, world, compile_hook=compile_hook)
    assert diagnostics and any(key in json.dumps(d) for d in diagnostics), diagnostics
    assert world.order and world.order["qty"] == 1, (result.names, diagnostics)
    assert not world.declines


@pytest.mark.parametrize("key", ["explanation", "note"])
def test_s6_existing_fixed_argument_control(candidate, monkeypatch, key):
    world = decline_argument_store(key)

    def compile_hook(contract, context):
        for tool in contract["tools"]:
            if tool["role"] == "decline":
                tool["args"] = {key: "No verified permitted product is available after the required checks."}
        return contract

    result = run_store(candidate, monkeypatch, world, compile_hook=compile_hook)
    assert world.order and world.order["qty"] == 1, result.names


def test_s6_unbound_required_purchase_argument_is_diagnosed_not_invented(candidate, monkeypatch):
    world = Store("I need headphones at or below 500 PHP, in stock.",
                  [store_product("p1", "Acme H1 headphones", 399, options="black")], binding="row",
                  surface=Surface(buy_extra={"delivery_window": ({"type": "string", "enum": ["am", "pm"]}, True)}))
    diagnostics = []

    def compile_hook(contract, context):
        if context.get("validation_error"):
            diagnostics.append(context["validation_error"])
        return contract

    result = run_store(candidate, monkeypatch, world, compile_hook=compile_hook)
    assert not world.orders, (world.orders, result.names)
    assert diagnostics and any("delivery_window" in json.dumps(d) for d in diagnostics), diagnostics
