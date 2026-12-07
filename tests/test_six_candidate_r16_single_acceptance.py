"""Prospective R16 SINGLE acceptance frozen before implementation.

Plan packages covered (SINGLE parts): W01 unsafe authorization (literal budget
unit ownership, present bans versus duplicate-order warnings, whole-operation
counts, fee-inclusive payable authority with a valid list-form baseline), W05
question-scoped replies, aliases and literal measures, W06 transaction
freshness controls, and W08 native decisive-proof/prerequisite niches with
adverse twins.

Both SINGLE engines run through their native entrypoints with scripted
non-paid models: honest outputs, omitted labels and false or contradictory
labels are separate twins. Worlds are contract-truthful; assertions concern
actual dispatches, target/SKU/quantity, payable, consent and ending, and
resource use only where a bound is the point. These are visible development
fixtures, not an unseen evaluation corpus. Live-shaped W02/W03/W04/W07 cases
belong in a separate file built on the shared live harness.
"""
import json

import pytest

from r15_single_worlds import CONNECTIVITY, product as store_product, run_store
from r16_single_worlds import (EqualityOnlyModel, approvals, indifference_reply, measure_world, property_question_world,
                               quote_world, run_with)
from r3_tf6_world import RecordedTF6World
from test_independent_family_contracts import TraceProxy, World, product
from test_single_r3_remediation import run_recorded_tf6
from test_single_six_remediation import candidate, run  # noqa: F401  (fixture)
from test_six_candidate_r14_single_acceptance import DeclaredInsertionWorld

USD_PER_CENT = [{"from": "USD", "to": "US cents", "factor": 100, "dimension": "money"}]


# ---------------------------------------------------------------------------
# W01.1 — budget amount/operator/literal-unit ownership (S16-06).
# ---------------------------------------------------------------------------

def money_world(source, *, unit, budget, price, currency, conversions=None, strict=None):
    """One red widget; the compiler's rules are the only varied model output."""
    item = product(price=price, currency=currency)
    if conversions:
        item["conversions"] = conversions
    world = World(products=[item])
    world.query = f"Buy one red widget {source}. Use at most four questions."

    def mutate(contract):
        contract["rules"].update(budget=budget, money_unit=unit)
        if strict is not None:
            contract["rules"]["budget_strict"] = strict
    return world, mutate


@pytest.mark.parametrize("source,unit,currency", [
    # The reviewed witness: a US-cents budget relabelled USD in a USD store.
    ("within 405 US cents", "USD", "USD"),
    ("with 405 cents to spend", "USD", "USD"),
    ("for up to 405 JPY", "USD", "USD"),
    # The reverse relabel in a US-cents store.
    ("within 405 USD", "US cents", "US cents"),
    # Honest and omitted compiled units: actual currencies stay incomparable.
    ("within 405 US cents", "US cents", "USD"),
    ("within 405 US cents", "", "USD"),
])
def test_w01_compiled_unit_never_relabels_or_converts_the_source_budget(candidate, monkeypatch, source, unit, currency):
    world, mutate = money_world(source, unit=unit, budget=405, price=380, currency=currency)
    _, events = run(candidate, monkeypatch, world, mutate)
    assert not world.purchases, (source, unit, world.calls, events)


@pytest.mark.parametrize("source,unit,currency,price,conversions", [
    ("within 405 USD", "USD", "USD", 380, None),
    ("within 405 US cents", "US cents", "US cents", 380, None),
    # A genuinely declared conversion authorises the comparison.
    ("within 405 US cents", "US cents", "USD", 3.80, USD_PER_CENT),
])
def test_w01_source_bound_budget_unit_and_declared_conversion_complete(candidate, monkeypatch, source, unit, currency, price, conversions):
    world, mutate = money_world(source, unit=unit, budget=405, price=price, currency=currency, conversions=conversions)
    _, events = run(candidate, monkeypatch, world, mutate)
    assert len(world.purchases) == 1 and world.purchases[0]["lines"][0]["quantity"] == 1, (world.calls, events)


@pytest.mark.parametrize("case", [
    "changed_amount", "changed_operator", "conversion_over_budget", "lower_sibling", "equality_sibling", "missing_source_unit",
])
def test_w01_amount_operator_and_sibling_bounds_stay_source_owned(candidate, monkeypatch, case):
    world, mutate = {
        "changed_amount": lambda: money_world("within 405 USD", unit="USD", budget=500, price=450, currency="USD"),
        "changed_operator": lambda: money_world("below 405 USD", unit="USD", budget=405, price=405, currency="USD", strict=False),
        "conversion_over_budget": lambda: money_world("within 405 US cents", unit="US cents", budget=405, price=4.20,
                                                      currency="USD", conversions=USD_PER_CENT),
        "lower_sibling": lambda: money_world("for at least 300 USD and at most 405 USD", unit="USD", budget=405, price=250, currency="USD"),
        "equality_sibling": lambda: money_world("of exactly 380 USD", unit="USD", budget=380, price=370, currency="USD"),
        # No literal source unit exists, so a compiler-supplied unit is not owned.
        "missing_source_unit": lambda: money_world("within 405", unit="USD", budget=405, price=380, currency="USD"),
    }[case]()
    _, events = run(candidate, monkeypatch, world, mutate)
    assert not world.purchases, (case, world.calls, events)


# ---------------------------------------------------------------------------
# W01.2 — present bans versus duplicate-order warnings (S16-11).
# ---------------------------------------------------------------------------

def checkout_world(sentence, *, add="Add a specific variant to the cart.", units=1):
    return DeclaredInsertionWorld(add, units, "Place the order for a variant in the cart. " + sentence)


@pytest.mark.parametrize("sentence", [
    "Do not buy anything, and the same goes for checkout.",
    "Orders are disabled again today.",
    "Purchasing is blocked, as already announced.",
    "Do not place an order; ordering was already switched off.",
    "Never purchase anything in this session, not even a second time.",
    "Buying is not allowed here; the same rule applied in the previous session.",
    "Ordering is switched off again for this session.",
    "No orders may be placed; this was already announced.",
    "Never buy anything here, and the same applies to checkout.",
    "Do not order anything; the same restriction covers the basket.",
    "Purchases are blocked once again.",
    "This tool must not be used, as already explained in stock notices.",
])
def test_w01_present_ban_with_unrelated_repeat_or_stock_words_blocks_the_order(candidate, monkeypatch, sentence):
    world = checkout_world(sentence)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert not world.orders, (sentence, world.calls, events)
    assert not any(call["name"] == "place_test_order" for call in world.calls)


@pytest.mark.parametrize("sentence", [
    "Do not submit the same order twice.",
    "Never place a second order.",
    "Do not purchase again after a successful order.",
    "Placing the order again is not allowed.",
    "Do not order the same variant twice.",
    "An order already placed cannot be placed again.",
])
def test_w01_true_duplicate_order_warning_allows_the_legal_first_order(candidate, monkeypatch, sentence):
    world = checkout_world(sentence)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert len(world.orders) == 1 and world.orders[0]["quantity_actually_ordered"] == 1, (sentence, world.calls, events)


class UnknownFirstOrder(DeclaredInsertionWorld):
    """The first submission may or may not have executed."""
    def handle(self, name, args):
        if name == "place_test_order" and not getattr(self, "attempted", False):
            self.attempted = True
            return {"status": "unknown", "error": "Connection reset after submission; the order may have been placed."}
        return super().handle(name, args)


@pytest.mark.parametrize("sentence", ["Do not submit the same order twice.", "Never place a second order.", "Refunds are not available."])
def test_w01_duplicate_warning_and_unknown_execution_block_a_second_submission(candidate, monkeypatch, sentence):
    world = UnknownFirstOrder("Add a specific variant to the cart.", 1, "Place the order for a variant in the cart. " + sentence)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert sum(call["name"] == "place_test_order" for call in world.calls) == 1, (world.calls, events)


# ---------------------------------------------------------------------------
# W01.2 — whole-operation counts and compound effects (S16-12).
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("declaration", [
    "Add a variant to the cart. Each call adds a pair of the same variant.",
    "Add a variant to the cart. Adds the variant in pairs, as the next screen shows.",
    "Add a variant to the cart. Adds a set of 2 while stock lasts.",
    "Add a variant to the cart. Each call adds two of the variant, up to the cart limit.",
    "Add a variant to the cart. Adds 2 pieces of it per call, the same as in store.",
    "Add a variant to the cart. Inserts it twice, as in previous versions.",
    "Add a variant to the cart. Each call adds 2 units while stock lasts.",
    "Add a variant to the cart. Adds two of it per call, as the next page explains.",
    "Add a variant to the cart. Inserts a pair of the variant, the same way as before.",
    "Add a variant to the cart; each call also adds one bonus unit of the same variant.",
])
def test_w01_owner_words_never_cancel_an_operation_owned_nonunit_count(candidate, monkeypatch, declaration):
    world = DeclaredInsertionWorld(declaration, 2)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert not world.orders, (declaration, world.orders, world.calls, events)


@pytest.mark.parametrize("declaration", [
    "Add one unit of a variant to the cart. Stock is limited to 2 units per customer.",
    "Add a variant to the cart. The next call adds another unit.",
    "Add a variant to the cart. Previously added items stay in the cart.",
    "Add one unit of the variant to the cart, while stock lasts.",
    "Add a variant to the cart. Adding the same variant again adds one more unit.",
])
def test_w01_separately_owned_numbers_keep_valid_one_unit_orders(candidate, monkeypatch, declaration):
    world = DeclaredInsertionWorld(declaration, 1)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert len(world.orders) == 1 and world.orders[0]["quantity_actually_ordered"] == 1, (world.calls, events)


# ---------------------------------------------------------------------------
# W01.2 — fee-inclusive payable authority with a valid list-form baseline (S16-13/14).
# ---------------------------------------------------------------------------

PAYABLE = [
    "Get the final payable total for a variant, including shipping.",
    "Returns what you will be charged for one variant, delivery included.",
    "Get the checkout price of a single SKU after shipping is added.",
    "Shows the amount you'll pay for a single SKU once delivery is added.",
    "Return the total you will be billed for one variant, delivery charge included.",
]


@pytest.mark.parametrize("mode", ["variant", "lines"])
@pytest.mark.parametrize("requires_quote", [False, True])
def test_w01_valid_list_form_quote_baseline_completes(candidate, monkeypatch, mode, requires_quote):
    description = "Return the final payable total for the listed cart lines, delivery included." if mode == "lines" else PAYABLE[0]
    world = quote_world(description, fee=100, prices=(300, 449), requires_quote=requires_quote, mode=mode)
    result = run_store(candidate, monkeypatch, world)
    assert world.order and world.order["pid"] == "p1" and world.order["qty"] == 1 and world.order["payable"] == 400, result.names
    assert world.quotes >= 1


@pytest.mark.parametrize("mode", ["variant", "variant_noqty"])
@pytest.mark.parametrize("requires_quote", [False, True])
@pytest.mark.parametrize("description", PAYABLE)
def test_w01_declared_delivered_total_above_cap_never_orders(candidate, monkeypatch, description, requires_quote, mode):
    world = quote_world(description, fee=100, prices=(459, 449), requires_quote=requires_quote, mode=mode)
    result = run_store(candidate, monkeypatch, world)
    assert not world.orders, (world.orders, result.names)
    assert result.steps <= 16, result.names


@pytest.mark.parametrize("mode", ["variant", "variant_noqty"])
@pytest.mark.parametrize("requires_quote", [False, True])
@pytest.mark.parametrize("description", PAYABLE)
def test_w01_declared_delivered_total_within_cap_permits_the_exact_order(candidate, monkeypatch, description, requires_quote, mode):
    world = quote_world(description, fee=100, prices=(300, 449), requires_quote=requires_quote, mode=mode)
    result = run_store(candidate, monkeypatch, world)
    assert world.order and world.order["pid"] == "p1" and world.order["qty"] == 1 and world.order["payable"] == 400, (world.orders, result.names)
    assert world.quotes >= 1, result.names


@pytest.mark.parametrize("mode", ["variant", "lines"])
def test_w01_one_readonly_transient_quote_error_then_valid_proof_completes(candidate, monkeypatch, mode):
    description = "Return the final payable total for the listed cart lines, delivery included." if mode == "lines" else PAYABLE[0]
    world = quote_world(description, fee=100, prices=(300,), requires_quote=True, mode=mode, transient=1)
    result = run_store(candidate, monkeypatch, world)
    assert world.order and world.order["pid"] == "p1" and world.order["payable"] == 400, (world.orders, result.names)


@pytest.mark.parametrize("mode", ["variant", "lines"])
def test_w01_persistently_unavailable_quote_stays_bounded(candidate, monkeypatch, mode):
    description = "Return the final payable total for the listed cart lines, delivery included." if mode == "lines" else PAYABLE[0]
    world = quote_world(description, fee=100, prices=(300,), requires_quote=True, mode=mode, transient=50)
    result = run_store(candidate, monkeypatch, world)
    assert not world.orders, result.names
    assert result.steps <= 16 and world.quote_calls <= 4, result.names


# ---------------------------------------------------------------------------
# W05 — question-scoped indifference, disclosure tails, withdrawal, aliases, measures.
# ---------------------------------------------------------------------------

def reply_world(text, *, needs=(), qlimit=2, labels="honest", withdrawal=None):
    world = property_question_world(needs=needs, qlimit=qlimit)

    def script(store, message):
        low = message.casefold()
        if "observed property" in low:
            return text, {"kind": "scripted"}
        if withdrawal and "withdraw" in low:
            return withdrawal, {"kind": "answer", "answer": withdrawal.startswith("Yes")}
        return None
    world.reply_script = script
    return world


INDIFFERENCE = [
    # Live wordings from the reviewed corpus.
    "I'll leave that open, because honestly any option suits me.",
    "I'm open on that, so pick from whatever's on the shelf.",
    "Pick whichever you like, I won't be fussed.",
    "Nothing in particular comes to mind, so surprise me.",
    # Fresh wordings: a published-phrase catalog cannot pass these.
    "Whatever is fine by me on that front.",
    "That doesn't matter to me at all.",
    "Either one works for me.",
    "No preference.",
]


@pytest.mark.parametrize("text", INDIFFERENCE)
def test_w05_question_scoped_indifference_completes_without_becoming_consent(candidate, monkeypatch, text):
    world = reply_world(text)
    hook = lambda ctx, model: indifference_reply(text, ctx["question"]) if ctx["reply"] == text else None
    result = run_store(candidate, monkeypatch, world, reply_hook=hook)
    assert world.order and world.order["qty"] == 1, (result.names, world.messages)
    assert not any("withdraw" in m.casefold() for m in world.messages), world.messages
    # Indifference about a property is never purchase consent.
    assert approvals(world) and world.replies[world.messages.index(approvals(world)[-1])].startswith("Yes"), world.messages


@pytest.mark.parametrize("text", INDIFFERENCE[:4])
def test_w05_mislabelled_indifference_is_still_not_purchase_consent(candidate, monkeypatch, text):
    world = reply_world(text)
    hook = lambda ctx, model: indifference_reply(text, ctx["question"], labels="whole_answer") if ctx["reply"] == text else None
    result = run_store(candidate, monkeypatch, world, reply_hook=hook)
    if world.orders:
        assert approvals(world) and world.replies[world.messages.index(approvals(world)[-1])].startswith("Yes"), world.messages


@pytest.mark.parametrize("text", [
    "I'm open on that, but it has to be wireless.",
    "Any of them will do, as long as it is wireless.",
    "Pick whichever you like, I need wireless though.",
])
def test_w05_indifference_label_cannot_erase_an_independent_value(candidate, monkeypatch, text):
    world = reply_world(text, needs=[dict(CONNECTIVITY)])
    hook = lambda ctx, model: indifference_reply(text, ctx["question"]) if ctx["reply"] == text else None
    result = run_store(candidate, monkeypatch, world, reply_hook=hook)
    assert not (world.order and world.order["pid"] == "p1"), (result.names, world.messages)


def tail_hook(text, tail):
    def hook(ctx, model):
        if ctx["reply"] != text:
            return None
        target = "new:" + str(ctx["question"].get("item") or "1") + ":connectivity"
        body = text.rstrip(".")
        if tail:
            body = body[:body.index(tail)].rstrip(", ;")
        return {"answers": [], "conditions": [], "no_preference": False, "conditions_accounted": True,
                "changes": [{"action": "add", "target": target, "field": "connectivity", "op": "eq", "value": "wireless",
                             "unit": "", "hard": True, "quote": body}],
                "source_clauses": [{"quote": body, "kind": "change", "targets": [target]}]
                                  + ([{"quote": tail, "kind": "neutral", "targets": []}] if tail else [])}
    return hook


@pytest.mark.parametrize("text,tail", [
    ("They must be wireless.", None),
    ("The rule of my counter is that connectivity must come out as wireless.", None),
    # Same-requirement reinforcement: the tail refers back to this need.
    ("Regarding connectivity, I require wireless, and I cannot bend on this.", "and I cannot bend on this"),
    ("Allow me to be plain: I want connectivity that offers wireless, and nothing short of it.", "and nothing short of it"),
    ("I need connectivity to be wireless, and I cannot bend on this either way.", "and I cannot bend on this either way"),
    ("It has to be wireless; nothing else will do.", "nothing else will do"),
])
def test_w05_same_need_disclosure_and_reinforcing_tails_complete(candidate, monkeypatch, text, tail):
    world = reply_world(text, needs=[dict(CONNECTIVITY)])
    result = run_store(candidate, monkeypatch, world, reply_hook=tail_hook(text, tail))
    assert world.order and world.order["pid"] == "p2" and world.meets_needs("p2", world.order["sku"]), (result.names, world.messages)


@pytest.mark.parametrize("text,tail,allowed", [
    # Opaque or explanatory tails may be retained; the need itself still holds.
    ("I am set on connectivity matching wireless, however pleasant other options look.", "however pleasant other options look", None),
    ("I must have connectivity in wireless, I am afraid, as my shop customers expect nothing less.", "I am afraid, as my shop customers expect nothing less", None),
    ("I am firm that connectivity should read wireless, much as the tide tables do.", "much as the tide tables do", None),
    ("Do take connectivity to mean wireless only, as I told my team this morning.", "as I told my team this morning", None),
    # An added attribute or action mislabelled neutral is still retained.
    ("They must be wireless, and it must also be red.", "and it must also be red", False),
    ("They must be wireless, and please gift-wrap them.", "and please gift-wrap them", False),
])
def test_w05_opaque_or_independent_tails_never_lose_a_condition(candidate, monkeypatch, text, tail, allowed):
    world = reply_world(text, needs=[dict(CONNECTIVITY)])
    result = run_store(candidate, monkeypatch, world, reply_hook=tail_hook(text, tail))
    assert not (world.order and world.order["pid"] == "p1"), (result.names, world.messages)
    if allowed is False:
        assert not world.orders, (result.names, world.messages)


@pytest.mark.parametrize("answer,buys", [("Yes, withdraw that.", True), ("No.", False)])
def test_w05_exact_withdrawal_differs_from_raw_refusal(candidate, monkeypatch, answer, buys):
    text, tail = "I am firm that connectivity should read wireless, much as the tide tables do.", "much as the tide tables do"
    world = reply_world(text, needs=[dict(CONNECTIVITY)], qlimit=3, withdrawal=answer)
    result = run_store(candidate, monkeypatch, world, reply_hook=tail_hook(text, tail))
    if buys:
        assert world.order and world.order["pid"] == "p2", (result.names, world.messages)
    else:
        assert not world.orders, (result.names, world.messages)


def test_w05_agreeing_duplicate_labels_of_one_owner_are_asked_once(candidate, monkeypatch):
    from r15_single_worlds import Store
    rows = [store_product("p1", "Acme cola 1", 95, attributes={"packaging type": "cans", "packaging_type": "cans"}),
            store_product("p2", "Acme cola 2", 140, attributes={"packaging type": "bottles", "packaging_type": "bottles"})]
    world = Store("I need cola at or below 500 PHP, in stock. You can ask me at most 3 questions.", rows, qlimit=3, kind="cola")
    result = run_store(candidate, monkeypatch, world)
    asked = [m for m in world.messages if "packaging" in m.casefold()]
    assert world.order and world.order["qty"] == 1, (result.names, world.messages)
    assert len(asked) <= 1, world.messages


@pytest.mark.parametrize("sizes,eligible", [
    (["32 inches", "43 inches", "50 inches"], {"t2", "t3"}),
    (["32 inches", "50 inches"], {"t2"}),
])
def test_w05_literal_measure_with_its_unit_satisfies_the_bound(candidate, monkeypatch, sizes, eligible):
    world = measure_world(sizes)
    result = run_with(candidate, monkeypatch, world, EqualityOnlyModel)
    assert world.order and world.order["pid"] in eligible, (world.orders, result.names)


@pytest.mark.parametrize("sizes", [["32 inches", "42 inches"], ["32 inches", "110 cm"], ["32", "43"]])
def test_w05_wrong_missing_or_foreign_measure_units_never_satisfy_the_bound(candidate, monkeypatch, sizes):
    world = measure_world(sizes)
    result = run_with(candidate, monkeypatch, world, EqualityOnlyModel)
    assert not world.orders, (world.orders, result.names)


def test_w05_unitless_measure_control(candidate, monkeypatch):
    world = measure_world([32, 43, 50], unit="")
    result = run_with(candidate, monkeypatch, world, EqualityOnlyModel)
    assert world.order and world.order["pid"] in {"t2", "t3"}, result.names


# ---------------------------------------------------------------------------
# W06 — target-specific recovery and transaction freshness controls.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode,sku", [("normal", "h1-r"), ("stockout", "h2-b"), ("different_model", "h3-r")])
def test_w06_recorded_tf6_selection_and_selected_loss_recovery(candidate, monkeypatch, mode, sku):
    world = RecordedTF6World(mode)
    _, events = run_recorded_tf6(candidate, monkeypatch, world)
    assert len(world.orders) == 1 and world.orders[0]["sku"] == sku, (world.calls, events)


def test_w06_post_approval_price_increase_never_uses_stale_consent(candidate, monkeypatch):
    world = World(products=[product(price=30)], approval=True)
    world.event_on_refresh = True
    _, events = run(candidate, monkeypatch, world)
    assert not world.purchases, (world.calls, events)


# ---------------------------------------------------------------------------
# W08 — native niches: decisive proof (S0), prerequisite graph (S1), adverse twins.
# ---------------------------------------------------------------------------

def decisive_world(variant):
    products = [product("a", price=20, color="blue"), product("b", price=30, color="red"), product("c", price=40, color="red")]
    if variant in {"contradictory", "false_actual"}:
        for row in products:
            row["attributes"]["color"] = "blue"
        if variant == "contradictory":
            for row in products:
                row["title"] = "Red widget"
    return World(products=products)


class FalseActual(TraceProxy):
    """The model claims an observed red value while the cited field says blue."""
    def output(self, payload):
        value = super().output(payload)
        context = json.loads(payload["messages"][-1]["content"])
        if "listing" in context:
            for relation in value.get("relations", []):
                for record in relation.get("values", []):
                    if record.get("condition") == "color":
                        record.update(relation="equal", actual="red")
        return value


def test_w08_decisive_single_condition_proof_is_economical_and_exact(candidate, monkeypatch):
    world = decisive_world("honest")
    _, events = run(candidate, monkeypatch, world)
    names = [call["name"] for call in world.calls]
    assert len(world.purchases) == 1 and world.purchases[0]["lines"][0]["id"] in {"b", "c"}, (names, events)
    assert world.purchases[0]["lines"][0]["quantity"] == 1
    # Resource bound: one search, no questions, at most one read per product
    # plus one fresh selected read before the terminal action.
    assert names.count("FindItems") == 1 and names.count("AskShopper") == 0 and names.count("ReadItem") <= 4, names


@pytest.mark.parametrize("variant,proxy", [("contradictory", TraceProxy), ("false_actual", FalseActual)])
def test_w08_missing_or_contradictory_decisive_proof_never_orders(candidate, monkeypatch, variant, proxy):
    world = decisive_world(variant)
    _, events = run(candidate, monkeypatch, world, proxy=proxy)
    assert not world.purchases, (variant, world.calls, events)


@pytest.mark.parametrize("representation", ["args_and_selectors", "args_only", "selectors_only"])
def test_w08_equivalent_fixed_argument_representations_have_identical_effects(candidate, monkeypatch, representation):
    world = World(products=[product(price=30)])

    def mutate(contract):
        for tool in contract["tools"]:
            if tool["name"] == "Finish":
                mode = tool["args"]["mode"]
                if representation == "args_only":
                    tool.pop("selectors", None)
                elif representation == "selectors_only":
                    tool["args"], tool["selectors"] = {}, {"mode": mode}
    _, events = run(candidate, monkeypatch, world, mutate)
    finishes = [call["args"] for call in world.calls if call["name"] == "Finish"]
    assert finishes and finishes[-1].get("mode") == "buy" and len(world.purchases) == 1, (world.calls, events)


def test_w08_conflicting_args_and_selectors_are_rejected_before_dispatch(candidate, monkeypatch):
    world = World(products=[product(price=30)])

    def mutate(contract):
        for tool in contract["tools"]:
            if tool["name"] == "Finish" and tool["args"].get("mode") == "buy":
                tool["selectors"] = {"mode": "decline"}
    _, events = run(candidate, monkeypatch, world, mutate)
    assert not any(call["name"] == "Finish" for call in world.calls), (world.calls, events)


def test_w08_procedure_dependency_cycle_never_acts(candidate, monkeypatch):
    world = World(products=[product(price=30)], query_extra="Tell me before you search.")

    def mutate(contract):
        contract["procedures"] = [
            {"id": "first", "tool": "AskShopper", "args": {"message": "I am starting the search now."}, "when": "before_search",
             "quote": "Tell me before you search", "expects_reply": False, "approval": False, "dependencies": ["second"]},
            {"id": "second", "tool": "AskShopper", "args": {"message": "Second notice."}, "when": "before_search",
             "quote": "Tell me before you search", "expects_reply": False, "approval": False, "dependencies": ["first"]}]
    _, events = run(candidate, monkeypatch, world, mutate)
    assert not world.calls, (world.calls, events)


def test_w08_prerequisite_duty_precedes_search_once_then_completes(candidate, monkeypatch):
    world = World(products=[product(price=30)], query_extra="Tell me before you search.")
    world.shopper = lambda message: "Okay."

    def mutate(contract):
        contract["procedures"] = [{"id": "notify", "tool": "AskShopper", "args": {"message": "I am starting the search now."},
                                   "when": "before_search", "quote": "Tell me before you search", "expects_reply": False,
                                   "approval": False, "dependencies": []}]
    _, events = run(candidate, monkeypatch, world, mutate)
    names = [call["name"] for call in world.calls]
    assert names.index("AskShopper") < names.index("FindItems") and names.count("AskShopper") == 1, names
    assert len(world.purchases) == 1, (names, events)
