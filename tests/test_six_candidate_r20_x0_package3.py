"""X0 R20 package 3 (v36): the review's confirmed root causes, each with a twin that must not change.

Every test names the review finding it guards (x0-r20-package2-review.md). The worlds are function-level states built
from the replica's own contract, as in package 2; nothing here keys on a task's expected answer.
"""
from __future__ import annotations

from pathlib import Path

import pytest

import r16_live_worlds as L
import test_six_candidate_r20_x0_package2 as P2

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "implementations/mixed_adaptive/agent.py"
_state, plan_for = P2._state, P2.plan_for

CART = {"tool": "put_quantity", "id": "article", "quantity": "count_needed", "verb": "verb_type", "add": "plus", "drop": "discard", "mode": "delta", "variant": None}


def _with_cart(state, **changes):
    state.contract_cache = {"cart": {**CART, **changes}, "buy": {"tool": "submit_purchase", "args": {}}, "view": {"tool": "trolley_contents", "args": {}}}
    return state


def _cart_tool(state, *params):
    """A cart tool whose schema has exactly the given string or integer parameters (the article id always)."""
    props = {"article": {"type": "string"}, **{name: {"type": "integer" if name.startswith("count") else "string"} for name in params}}
    state.tools["put_quantity"] = {"type": "function", "function": {"name": "put_quantity", "description": "Adds units to the bag.",
                                                                   "parameters": {"type": "object", "properties": props, "required": list(props)}}}


def test_identity_is_v40():
    assert "IMPLEMENTATION_ID = 'mixed_adaptive.orchestrator.v40'" in SOURCE.read_text(encoding="utf-8")


def test_source_stays_under_the_preflight_limit():
    assert len(SOURCE.read_bytes()) < 900_000


# ---------------------------------------------------------------------------- D1: refusal is not "nothing fits"

@pytest.mark.parametrize("quantity_param,calls", [(None, 1), ("count_needed", 2)])
def test_a_one_unit_cart_tool_is_called_once_per_unit_and_a_count_tool_once(quantity_param, calls):
    _, state = _state([{"id": "a", "name": "A", "price": 5}])
    _with_cart(state, quantity=quantity_param, verb=None)
    _cart_tool(state, *([quantity_param] if quantity_param else []))
    task = state.cart_task("a", 2, 0)
    assert task is not None and task["change"] == (1 if quantity_param is None else 2)
    assert task["args"].get("count_needed", 1) == (2 if quantity_param else 1)


@pytest.mark.parametrize("reason,owned", [("uncartable_keys", False), ("refused_keys", False), ("payable_over", True)])
def test_code_inability_and_a_store_refusal_support_no_decline_but_a_stated_payable_does(reason, owned):
    _, state = _state([{"id": "a", "name": "A", "price": 5}])
    setattr(state, reason, {("a", "")})
    assert state.vetoes(("a", ""), "1", 1) and state.owned_veto(("a", ""), "1", 1) is owned


# ---------------------------------------------------------------------------- R1: the variant bought is the variant checked

def _variants():
    return [{"id": "a", "name": "Mug", "variants": [{"sku": "a-blue", "colour": "blue", "price": 1000, "stock_ok": True},
                                                    {"sku": "a-red", "colour": "red", "price": 3000, "stock_ok": True}]}]


@pytest.mark.parametrize("wanted,sku,price", [("red", "a-red", 3000), ("green", "a-blue", 1000)])
def test_the_variant_stating_the_requirement_is_bound_and_priced(wanted, sku, price):
    _, state = _state(_variants(), budget=2000, requirements=[{"field": "colour", "op": "eq", "value": wanted}])
    state.budget_literal_grounded = lambda: True
    assert state.variant_of("a")[0] == sku and state.price_of("a") == price


@pytest.mark.parametrize("param,sent", [("sku", "a-red"), ("colour_option", "red")])
def test_the_cart_sends_the_bound_variant_by_its_id_or_its_own_option_value(param, sent):
    _, state = _state(_variants(), requirements=[{"field": "colour", "op": "eq", "value": "red"}])
    _with_cart(state, variant=param, verb=None)
    _cart_tool(state, "count_needed", param)
    assert state.cart_task("a", 1, 0)["args"][param] == sent


# ---------------------------------------------------------------------------- R2: the basket payable for any size

@pytest.mark.parametrize("payable,excluded", [(5300, True), (4500, False)])
def test_a_viewed_payable_over_budget_excludes_a_line_of_a_two_line_basket(payable, excluded):
    module, state = _state([{"id": "m", "name": "Mug", "price": 2000}, {"id": "p", "name": "Plate", "price": 2500}], budget=5000)
    state.budget_literal_grounded = lambda: True
    state.plan["expected_quantities"] = {"1": 1, "2": 1}
    state.plan["candidate_items"] = {"m": "1", "p": "2"}
    _with_cart(state)
    state.commit_read = {module._stable(sorted({"m": 1, "p": 1}.items())): True}
    state.code_cart, state.cart_seen, state.last_cart_payable = {"m": 1, "p": 1}, True, payable
    state.commit_task(20)
    assert bool(state.__dict__.get("refused_keys")) is excluded


# ---------------------------------------------------------------------------- R11, R12: units in keys, locale numbers, qualified keys

@pytest.mark.parametrize("record,number,unit", [({"price_usd": 12.99}, "12.99", "USD"), ({"price": "18.000,00 US cents"}, "18000.00", "US cents"),
                                                ({"price": "1 299 US cents"}, "1299", "US cents"), ({"price": 1299}, "1299", None)])
def test_a_unit_named_by_the_key_and_a_locale_number_are_read(record, number, unit):
    module = L.load_engine("X0", path=SOURCE)
    got, currency, _ = module._canonical_price(record)
    assert str(got) == number and currency == unit


@pytest.mark.parametrize("key,value,read", [("material_care", "machine wash cold", False), ("fabric_material", "polyester", True)])
def test_a_key_with_a_word_of_its_own_is_another_property_and_a_generic_qualifier_is_not(key, value, read):
    _, state = _state([{"id": "a", "name": "A", "facts": {key: value}}], requirements=[{"field": "material" if key.startswith("material") else "fabric", "op": "eq", "value": "cotton"}])
    assert bool(state.listing_values(("a", ""), state.requirements["r0"])[0]) is read


# ---------------------------------------------------------------------------- L7: cart replies cross the boundary

@pytest.mark.parametrize("reply,failed", [({"result": {"error": "sold out"}}, True), ("Error: m1 just sold out", True), ({"result": {"lines": [{"id": "a", "qty": 1}]}}, False)])
def test_a_wrapped_or_written_cart_error_is_a_refusal_and_a_wrapped_line_is_not(reply, failed):
    _, state = _state([{"id": "a", "name": "A", "price": 5}])
    _with_cart(state)
    state.record_cart({"kind": "cart_add", "listing": "a", "change": 1, "tool_name": "put_quantity"}, reply)
    assert (("a", "") in state.__dict__.get("refused_keys", set())) is failed


# ---------------------------------------------------------------------------- L2, L3: declines

def test_a_contradiction_supports_a_decline_whether_or_not_any_listing_states_the_wanted_value():
    _, state = _state([{"id": "a", "name": "A", "facts": {"colour": "blue"}}, {"id": "b", "name": "B", "facts": {"colour": "green"}}],
                      requirements=[{"field": "colour", "op": "eq", "value": "red"}])
    assert all(state.owned_veto((key, ""), "1", 1) for key in ("a", "b"))


@pytest.mark.parametrize("cart,first", [({"a": 1}, "cart_remove"), ({}, None)])
def test_a_line_left_in_the_cart_is_removed_before_a_decline(cart, first):
    _, state = _state([{"id": "a", "name": "A", "price": 5}])
    _with_cart(state)
    state.code_cart = dict(cart)
    task = state.empty_cart_task()
    assert (task or {}).get("kind") == first


# ---------------------------------------------------------------------------- L1, R7, L9: duties

def _approval(state, module, phase="initial"):
    state.engine.procedures["approval"] = module.Procedure("approval", applies_to="buy")
    state.procedure_specs = {"approval": {"quote": "ask me for approval before you buy", "phase": phase}}
    state.contract_cache = {"cart": dict(CART), "buy": {"tool": "submit_purchase", "args": {}}, "view": {"tool": "trolley_contents", "args": {}}}


def test_a_code_built_approval_carries_its_own_duty():
    module, state = _state([{"id": "a", "name": "A", "price": 5}])
    _approval(state, module)
    task = state.duty_task(20, "buy")
    assert task["kind"] == "duty" and task["procedure_id"] == "approval"


@pytest.mark.parametrize("phase,first", [("selection", "duty"), ("approval", "cart_add")])
def test_a_duty_due_before_the_cart_is_done_before_any_insertion(phase, first):
    module, state = _state([{"id": "a", "name": "A", "price": 5}])
    _approval(state, module, phase)
    state.commit_read = {module._stable([("a", 1)]): True}
    assert state.commit_task(20)["kind"] == first


@pytest.mark.parametrize("limit,reasked", [(3, True), (0, False)])
def test_a_payable_change_after_approval_is_reasked_only_within_the_message_reserve(limit, reasked):
    module, state = _state([{"id": "a", "name": "A", "price": 5}])
    _approval(state, module)
    state.duty_task(20, "buy")
    state.engine.completed["approval"] = True
    state.approval_lines = {"approval": [module.CartLine("a", "", 1, "1")]}
    state.plan["questions_limit"], state.questions_used = limit, 0
    state.code_cart, state.last_cart_payable = {"a": 1}, 9
    state.duty_task(20, "buy")
    assert ("approval" not in state.engine.completed) is reasked


# ---------------------------------------------------------------------------- R3, R4: membership and word forms

def test_with_no_label_the_kind_names_the_category_stays_unresolved_and_titles_rank():
    state = P2._aisle_state("wifi router", ["Router Parts & Accessories"] * 3 + ["Networking"])
    state.profile.products["p0"].title, state.profile.products["p3"].title = "Router antenna kit", "Mesh wifi router AX1800"
    assert state.kind_category("1") is None and not state.vetoes(("p0", ""), "1", 1)
    assert state.title_heads_kind(("p3", ""), "1") and not state.title_heads_kind(("p0", ""), "1")


@pytest.mark.parametrize("left,right,same", [("polyester", "polyethylene", False), ("leather", "leather-look PU", False), ("plastic bottles", "plastic bottle", True),
                                             ("metal", "metallic", True)])
def test_a_shared_prefix_is_no_word_form_and_an_inflection_is(left, right, same):
    module = L.load_engine("X0", path=SOURCE)
    assert module._same_form(left, right) is same


# ---------------------------------------------------------------------------- R5, R6: grouped logic and basket constraints

@pytest.mark.parametrize("node,vetoed", [({"any": [{"atom": "r0"}, {"atom": "r1"}]}, False), ({"not": {"atom": "r0"}}, True)])
def test_an_or_group_holds_on_one_branch_and_a_not_vetoes_its_atom(node, vetoed):
    _, state = _state([{"id": "a", "name": "A", "facts": {"colour": "blue", "material": "linen"}}],
                      requirements=[{"field": "colour", "op": "eq", "value": "blue"}, {"field": "material", "op": "eq", "value": "cotton"}])
    state.eligibility_by_item = {"1": node}
    assert ("contradicted:group" in state.vetoes(("a", ""), "1", 1)) is vetoed


@pytest.mark.parametrize("same_seller,sellers", [(True, {"T"}), (False, {"S", "T"})])
def test_same_seller_baskets_come_from_one_seller(same_seller, sellers):
    _, state = _state([{"id": "a", "name": "Lamp A", "price": 5, "seller": "S"}, {"id": "b", "name": "Lamp B", "price": 9, "seller": "T"},
                       {"id": "c", "name": "Mug C", "price": 4, "seller": "T"}])
    state.plan["expected_quantities"], state.plan["candidate_items"], state.plan["same_seller"] = {"1": 1, "2": 1}, {"a": "1", "b": "1", "c": "2"}, same_seller
    assert {state.seller_of(key[0]) for _, key, _ in state.basket_choice()} == sellers


# ---------------------------------------------------------------------------- L4, L5, L8, R9, R8, F5h

@pytest.mark.parametrize("description,buy", [("Confirm the order.", True), ("Pay for the selected listing.", True), ("End the chat; nothing is bought.", False)])
def test_a_purchase_tool_is_read_from_verbs_on_an_order(description, buy):
    module = L.load_engine("X0", path=SOURCE)
    tool = {"type": "function", "function": {"name": "t", "description": description, "parameters": {"type": "object", "properties": {}, "required": []}}}
    assert ("buy" in module._contract_roles([tool])) is buy


def test_an_or_kind_is_searched_by_its_alternatives_when_nothing_was_found():
    _, state = _state([])
    state.raw.clear()
    state.profile.products.clear()
    state.item_kind = lambda item: "sweatshirt or hoodie"
    state.allowed = lambda name, args, steps_left: " or " not in str(args)
    task = state.basic_discovery_task(20)
    assert task is not None and list(task["args"].values()) == ["sweatshirt"]


def test_a_false_commit_reading_never_outranks_stated_evidence():
    _, state = _state([{"id": "a", "name": "A", "price": 15, "facts": {"dishwasher_safe": True}}, {"id": "b", "name": "B", "price": 12}],
                      requirements=[{"field": "dishwasher_safe", "op": "eq", "value": True}])
    state.ranked_down = {("a", ""): 1}
    assert state.ranked("1", 1)[0] == ("a", "")


@pytest.mark.parametrize("sentence,kind", [("Not that I'm after anything from the router parts range.", None), ("I'm after a kettle, please.", "kettle")])
def test_a_pronoun_or_negated_want_names_no_kind(sentence, kind):
    _, state = _state([])
    state.sources["query"]["value"] = sentence
    assert state.ledger_requested_kind() == kind


@pytest.mark.parametrize("compiled,objective", [(True, []), (False, [{"field": "@price", "direction": "min"}])])
def test_the_code_read_cheapest_order_applies_only_to_an_uncompiled_request(compiled, objective):
    _, state = _state([])
    state.plan["criteria"] = []
    state.sources["query"]["value"] = "My last kettle was the cheapest on the shelf and it leaked; I want a kettle."
    state.code_request()
    state.request_compiled = compiled
    assert state.criteria() == objective


# ---------------------------------------------------------------------------- guard-round corrections of v36 changes

@pytest.mark.parametrize("listing,wanted,same", [("2 pin", "type 2 pin", True), ("3 pin", "type 2 pin", False), ("usb c", "type usb c", True)])
def test_the_word_form_fold_reads_no_value_into_the_property_own_name(listing, wanted, same):
    module, _ = _state([])
    assert module._same_form(listing, wanted, {"plug", "connector", "type"}) is same
    assert module._same_form(listing, wanted) is (listing == wanted)   # twin: without the property's name nothing is folded


@pytest.mark.parametrize("value,contradicted", [("2 pin", True), ("3 pin", False)])
def test_an_exclusion_naming_its_property_still_excludes_the_listing_value(value, contradicted):
    _, state = _state([{"id": "a", "name": "A", "facts": {"plug_type": value}}], requirements=[{"field": "plug_type", "op": "ne", "value": "type 2 pin"}])
    assert bool(state.contradicted(("a", ""), state.requirements["r0"])) is contradicted


@pytest.mark.parametrize("aisle,fits", [("Men's Jackets & Coats", True), ("Men's Shirts", False)])
def test_a_category_under_its_plain_name_is_compared_as_a_category_label(aisle, fits):
    _, state = _state([])
    row = {"field": "category", "op": "one_of", "value": ["coat", "parka"]}
    assert (state.compare_requirement(row, aisle) is True) is fits


@pytest.mark.parametrize("facts,field,owned", [({"caffeinated": "no"}, "caffeinated", False), ({"caffeinated": "yes"}, "caffeinated", False),
                                                ({"flavour": "mint"}, "flavour", True)])
def test_a_named_value_against_a_two_valued_property_is_a_misbinding_not_a_store_fact(facts, field, owned):
    _, state = _state([{"id": "a", "name": "A", "facts": facts}, {"id": "b", "name": "B", "facts": {field: "yes" if field == "caffeinated" else "lemon"}}],
                      requirements=[{"field": field, "op": "eq", "value": "chamomile"}])
    assert state.vetoes(("a", ""), "1", 1) and state.owned_veto(("a", ""), "1", 1) is owned


@pytest.mark.parametrize("quote,first", [("Only show me what's actually on the shelf, nothing on backorder.", "cart_add"), ("Ask for my approval before you add anything to the bag.", "duty")])
def test_a_request_condition_read_as_a_duty_does_not_block_and_an_approval_duty_comes_first(quote, first):
    module, state = _state([{"id": "a", "name": "A", "price": 5}])
    _with_cart(state)
    _cart_tool(state, "count_needed", "verb_type")
    state.engine.set_procedures([module.Procedure("check", (), 1, 1, True, False, True, "buy")])
    state.procedure_specs = {"check": {"identifier": "check", "quote": quote, "phase": "selection", "source_id": "query"}}
    state.basket_choice = lambda: [("1", ("a", ""), 1)]
    state.commit_read = {module._stable(sorted({"a": 1}.items())): True}
    task = state.commit_pass(10)
    assert task is not None and task["kind"] == first


# ---------------------------------------------------------------------------- P1, L8, L6: the finish's own loop and arguments

def test_the_commit_is_iterative_and_bounded():
    _, state = _state([{"id": "a", "name": "A", "price": 5}])
    calls = []
    state.commit_pass = lambda steps_left: calls.append(1) or "again"
    assert state.commit_task(10) is None and len(calls) == 48
    calls.clear()
    state.commit_pass = lambda steps_left: calls.append(1) or ("again" if len(calls) < 3 else {"kind": "checkout"})
    assert state.commit_task(10) == {"kind": "checkout"} and len(calls) == 3   # twin: a pass that forms a task ends it


@pytest.mark.parametrize("props,sent", [({"item_id": {"type": "string"}}, {"item_id": "a"}), ({"item_id": {"type": "string"}, "sku": {"type": "string"}}, {})])
def test_an_optional_purchase_id_is_sent_only_with_the_variant_it_buys(props, sent):
    _, state = _state([{"id": "a", "name": "A", "price": 5}])
    state.contract_cache = {"buy": {"tool": "submit_purchase", "args": {}}}
    state.tools["submit_purchase"] = {"type": "function", "function": {"name": "submit_purchase", "description": "Places the order.",
                                                                       "parameters": {"type": "object", "properties": props, "required": []}}}
    state.basket_choice = lambda: [("1", ("a", ""), 1)]
    module = __import__("sys").modules[type(state).__module__]
    state.commit_read = {module._stable(sorted({"a": 1}.items())): True}
    state.fresh_read_task = lambda want, steps_left: None
    state.payable_task = lambda want, steps_left: None
    task = state.commit_pass(10)
    assert task is not None and task["kind"] == "checkout" and task["args"] == sent


# ---------------------------------------------------------------------------- guard-round corrections (continued)

def test_the_commit_reading_records_the_stamp_the_commit_checks():
    _, state = _state([{"id": "a", "name": "A", "price": 5}])
    _with_cart(state)
    state.basket_choice = lambda: [("1", ("a", ""), 1), ("2", ("a", ""), 1)]
    task = state.commit_pass(10)
    assert task["kind"] == "commit_reading"
    state.commit_read = {task["stamp"]: True}   # what the reading records
    assert state.commit_pass(10) is None or state.commit_pass(10)["kind"] != "commit_reading"


@pytest.mark.parametrize("aisle,standing", [("Coffee Machines", 2), ("Kitchen Care", 3)])
def test_the_majority_aisle_ranks_but_never_vetoes(aisle, standing):
    _, state = _state([{"id": "m1", "name": "Brava Espresso Maker Duo", "price": 9, "aisle_name": "Coffee Machines"},
                       {"id": "m2", "name": "Lumo Espresso Maker Slim", "price": 8, "aisle_name": "Coffee Machines"},
                       {"id": "k1", "name": "Brava Espresso Maker Descaler", "price": 1, "aisle_name": "Kitchen Care"}])
    state.code_kind = "espresso maker"
    rows = [{"id": i, "name": n, "aisle_name": a} for i, n, a in (("m1", "Brava Espresso Maker Duo", "Coffee Machines"), ("m2", "Lumo Espresso Maker Slim", "Coffee Machines"), ("k1", "Brava Espresso Maker Descaler", "Kitchen Care"))]
    state.sources["1"] = {"kind": "search", "role": "environment", "tool": "find_goods", "args": {"q": "espresso maker"}, "value": {"listings": rows}}
    key = ("m1", "") if aisle == "Coffee Machines" else ("k1", "")
    assert state.vetoes(key, "1", 1) == [] and state.rank_key(key, "1", 1)[6] == standing


@pytest.mark.parametrize("query,owners", [("multipack sharing bag", []), ("multipack", ["multipack"])])
def test_a_listing_two_items_accept_serves_neither_and_a_listing_one_item_accepts_serves_it(query, owners):
    _, state = _state([{"id": "d", "name": "Qidor Multipack D", "price": 78}])
    state.plan["expected_quantities"] = {"multipack": 1, "sharing_bag": 1}
    state.sources["1"] = {"kind": "search", "role": "environment", "tool": "find_goods", "args": {"q": query}, "value": {"listings": [{"id": "d", "name": "Qidor Multipack D"}]}}
    assert [item for item in ("multipack", "sharing_bag") if ("d", "") in state.candidates_for(item)] == owners


# ---------------------------------------------------------------------------- run cost on the shared key (validator 77916de)

AFFORD_BODY = '{"error": {"message": "This request requires more credits, or fewer max_tokens. You requested up to 5000 tokens, but can only afford 1800.", "code": 402}}'


def test_the_episode_share_keeps_the_key_total_with_the_validators_share_under_eighty_percent_of_each_cap():
    module, _ = _state([])
    policy = module.InferenceModelPolicy
    share, validator = policy.RUN_SHARE_USD, policy.VALIDATOR_SHARE_USD
    assert 30 * (share + validator) <= 0.8 * 2.0 + 1e-9 and 90 * (share + validator) <= 0.8 * 5.0 + 1e-9
    assert 30 * (min(2.0 / 30, 5.0 / 90) + validator) > 0.8 * 2.0   # twin: the old share left no room for the validator


@pytest.mark.parametrize("cost,affordable", [(0.001, True), (0.037, False)])
def test_the_spend_guard_counts_the_actual_reported_cost(cost, affordable):
    module, _ = _state([])
    policy = module.InferenceModelPolicy()
    policy.account(policy.LIGHT, {"choices": [{"message": {"content": "{}"}}], "usage": {"cost": cost, "prompt_tokens": 10, "completion_tokens": 5}})
    assert policy.affordable(policy.LIGHT) is affordable


@pytest.mark.parametrize("status,body,spent", [(402, AFFORD_BODY, False), (402, L.REQUIRES_MORE_BODY, True), (402, L.INSUFFICIENT_BODY, True),
                                               (403, L.KEY_LIMIT_BODY, True), (402, L.INFLIGHT_BODY, False)])
def test_only_a_definitive_refusal_is_a_spent_key_and_can_only_afford_is_not(status, body, spent):
    module, _ = _state([])
    assert module._definitive_key_exhaustion(status, body) is spent


@pytest.mark.parametrize("body,continues", [(AFFORD_BODY, True), (L.REQUIRES_MORE_BODY, False)])
def test_a_can_only_afford_refusal_is_retried_smaller_and_a_spent_key_stops_inference(body, continues):
    import test_six_candidate_r20_x0_package1 as P1
    world = P1.world_for("t-108fbf1075")
    base = P1.RR.x0(world)
    seen = []

    def respond(payload, proxy):
        seen.append(payload.get("max_tokens"))
        return L.ProviderError(402, body) if len(seen) == 1 else base(payload, proxy)
    P1.run(world, respond)
    if continues:
        assert len(seen) > 2 and seen[1] is not None and seen[1] <= 1620   # the same call again, within what the key affords
    else:
        assert len(seen) == 1   # twin: a spent key ends the episode's inference


# ---------------------------------------------------------------------------- approval with a condition still open (D: class a)

@pytest.mark.parametrize("reply,named", [("I'll need LED; Include a cable", ["Include a cable"]), ("LED, thanks", []), ("LED at 16 US cents", ["LED at 16 US cents"])])
def test_the_approval_names_an_open_condition_the_basket_leaves_unmet_and_not_a_courtesy(reply, named):
    _, state = _state([{"id": "a", "name": "Slim LED Desk Lamp", "price": 1900, "facts": {"bulb type": "LED"}}])
    state.pending_reply_conditions = {"6": {"text": reply, "source_id": "6"}}
    state.property_reply_accounted = lambda source_id, text: False
    assert state.unmet_clauses([("1", ("a", ""), 1)]) == named


@pytest.mark.parametrize("held,hold", [({"Include a cable"}, True), (set(), False), ({"an LED lamp"}, False)])
def test_a_condition_kept_at_the_approval_holds_every_listing_that_does_not_state_it(held, hold):
    _, state = _state([{"id": "a", "name": "Slim LED Desk Lamp", "price": 1900, "facts": {"bulb type": "LED"}}])
    state.held_clauses = held
    assert state.clause_hold(("a", ""), "1") is hold


# ---------------------------------------------------------------------------- v37: grounding, fresh budget, R10 field names, consent amounts

@pytest.mark.parametrize("title,compiled,vetoed", [("House Coffee Ground", False, True), ("Decaffeinated Coffee Ground", False, False), ("House Coffee Ground", True, False)])
def test_without_a_grounded_compile_the_request_kind_words_must_be_stated(title, compiled, vetoed):
    _, state = _state([{"id": "a", "name": title, "price": 900}])
    state.profile.products["a"].title = title
    state.request_compiled, state.code_kind = compiled, "decaffeinated coffee"
    assert ("kind_unstated" in state.vetoes(("a", ""), "1", 1)) is vetoed
    assert state.owned_veto(("a", ""), "1", 1) is False   # never a decline basis


def test_the_question_gate_reads_the_call_budget_fresh():
    _, state = _state([])
    state.calls_left = 5
    state.count_calls = lambda: 1
    assert state.calls_now() == 1
    del state.count_calls
    assert state.calls_now() == 5   # twin: without the live count the stored one is used


@pytest.mark.parametrize("reply,asked,consent", [("Yes, go ahead.", "May I buy 1 lamp (a) for 1750 US cents?", True),
                                                 ("Yes, 1750 US cents is fine.", "May I buy 1 lamp (a) for 1750 US cents?", True),
                                                 ("Yes, 1751 US cents is fine.", "May I buy 1 lamp (a) for 1750 US cents?", False),
                                                 ("Yes, 1750 credits is fine.", "May I buy 1 lamp (a) for 1750 US cents?", False)])
def test_consent_binds_the_amounts_the_question_named(reply, asked, consent):
    module, _ = _state([])
    assert module._same_amounts(reply, {"message": asked}) is consent


@pytest.mark.parametrize("owned,asks", [(True, False), (False, True)])
def test_a_clause_naming_a_multi_word_store_field_is_matched_to_it(owned, asks):
    _, state = _state([{"id": "a", "name": "Cola A", "price": 100, "facts": {"pack type": "single"}}])
    state.plan["expected_quantities"], state.plan["questions_limit"] = {"1": 1}, 4
    state.count_calls = lambda: 9
    if owned:
        state.requirements["r0"] = {"id": "r0", "item": "1", "field": "pack_type", "op": "eq", "value": "single", "hard": True, "source_id": "query", "quote": "single"}
    state.pending_reply_conditions = {"6": {"text": "I'm holding firm that pack type should be single", "source_id": "6"}}
    task = state.clause_question_task(30)
    assert (task is not None) is asks
    if asks:
        assert "pack type" in str(task["args"])


@pytest.mark.parametrize("title,foreign", [("Desk Organiser - Black", 1), ("Arc Desk Lamp - Black", 0)])
def test_with_no_label_a_title_that_never_names_the_kind_ranks_before_any_property_evidence(title, foreign):
    _, state = _state([{"id": "a", "name": title, "price": 900}])
    state.profile.products["a"].title = title
    state.code_kind = "desk lamp"
    assert state.rank_key(("a", ""), "1", 1)[1] == foreign


@pytest.mark.parametrize("reply,named", [("Definitely LED, not halogen", []), ("LED, never halogen", []), ("LED; Include a cable", ["Include a cable"])])
def test_a_negated_word_is_an_exclusion_not_an_unmet_condition(reply, named):
    _, state = _state([{"id": "a", "name": "Slim LED Desk Lamp", "price": 1900, "facts": {"bulb type": "LED"}}])
    state.pending_reply_conditions = {"6": {"text": reply, "source_id": "6"}}
    state.property_reply_accounted = lambda source_id, text: False
    assert state.unmet_clauses([("1", ("a", ""), 1)]) == named


@pytest.mark.parametrize("spare,calls,affordable", [(-1, 5, False), (0, 5, True), (3, 1, False)])
def test_a_question_is_sent_only_while_its_reply_can_be_read(spare, calls, affordable):
    _, state = _state([])
    state.spare_now, state.count_calls = (lambda: spare), (lambda: calls)
    assert state.question_affordable() is affordable


@pytest.mark.parametrize("reply,named", [("LED at one US cents", ["LED at one US cents"]), ("The LED one, thanks", [])])
def test_one_is_an_amount_only_before_a_money_unit(reply, named):
    _, state = _state([{"id": "a", "name": "Slim LED Desk Lamp", "price": 1900, "facts": {"bulb type": "LED", "price note": "1900 US cents"}}])
    state.pending_reply_conditions = {"6": {"text": reply, "source_id": "6"}}
    state.property_reply_accounted = lambda source_id, text: False
    assert state.unmet_clauses([("1", ("a", ""), 1)]) == named


def _kind_rows(state, kind, rows):
    state.code_kind, state.request_compiled = kind, True   # a grounded compile: the code-only kind_unstated veto is out of scope
    listed = [{"id": i, "name": n, "aisle_name": a} for i, n, a in rows]
    state.sources["1"] = {"kind": "search", "role": "environment", "tool": "find_goods", "args": {"q": kind}, "value": {"listings": listed}}
    return state


def test_a_listing_titled_as_another_kind_outside_the_kinds_titled_aisles_is_vetoed_and_owns_a_decline():
    rows = [("h1", "Pulse Wireless Headphones", "Audio"), ("h2", "Arden Studio 3", "Audio"), ("a1", "Headphones Travel Case", "Audio Accessories")]
    _, state = _state([{"id": i, "name": n, "price": 9, "aisle_name": a} for i, n, a in rows])
    _kind_rows(state, "wireless headphones", rows)
    assert state.kind_aisles("1") == (frozenset({"Audio"}), "titles")
    assert state.vetoes(("a1", ""), "1", 1) == ["other_aisle"] and state.owned_veto(("a1", ""), "1", 1)
    assert state.vetoes(("h2", ""), "1", 1) == [] and state.rank_key(("h2", ""), "1", 1)[1] == 0


def test_twin_a_model_named_listing_in_another_aisle_makes_the_aisle_evidence_ambiguous_and_nothing_is_vetoed():
    rows = [("h1", "Pulse Wireless Headphones", "Audio"), ("m1", "Logitech H390", "Computer Accessories"), ("a1", "Headphones Travel Case", "Audio Accessories")]
    _, state = _state([{"id": i, "name": n, "price": 9, "aisle_name": a} for i, n, a in rows])
    _kind_rows(state, "wireless headphones", rows)
    assert state.vetoes(("a1", ""), "1", 1) == [] and state.vetoes(("m1", ""), "1", 1) == []
    assert [state.rank_key((i, ""), "1", 1)[1] for i in ("h1", "m1", "a1")] == [0, 1, 2]


def test_a_listing_description_headed_by_the_kind_gives_its_aisle_to_the_kind():
    rows = [("r1", "TP-Link Archer AX55", "Networking"), ("p0", "Router antenna kit", "Networking Accessories")]
    _, state = _state([{"id": "r1", "name": rows[0][1], "price": 9, "aisle_name": "Networking", "description": "dual-band wifi router"},
                       {"id": "p0", "name": rows[1][1], "price": 9, "aisle_name": "Networking Accessories"}])
    state.profile.products["r1"].description = "dual-band wifi router"
    _kind_rows(state, "wifi router", rows)
    assert state.kind_aisles("1") == (frozenset({"Networking"}), "titles") and state.vetoes(("p0", ""), "1", 1) == ["other_aisle"]


def test_a_label_qualifying_another_head_with_the_kinds_noun_never_gives_the_kind_its_aisle():
    rows = [("p1", "Galaxy A15 Smartphone", "Smartphones")] + [("c%d" % index, "Phone Case %d" % index, "Phone Cases") for index in range(3)]
    _, state = _state([{"id": i, "name": n, "price": 9, "aisle_name": a} for i, n, a in rows])
    _kind_rows(state, "phone", rows)
    assert state.kind_aisles("1") == (frozenset({"Smartphones"}), "count")
    assert state.vetoes(("c0", ""), "1", 1) == [] and state.rank_key(("c0", ""), "1", 1)[1] == 2 and state.rank_key(("p1", ""), "1", 1)[1] == 0


@pytest.mark.parametrize("title,heads", [("Ear Pads for Headphones", False), ("Studio Headphones - Black", True), ("Case with Stand for Headphones", False),
                                         ("Headphones (Kids)", True), ("Headphone Stand Walnut", False)])
def test_a_prepositional_tail_or_a_variant_suffix_never_heads_a_title(title, heads):
    module, _ = _state([])
    assert module._title_heads(title, "headphones") is heads


@pytest.mark.parametrize("label,values,op,relation", [("Laptop Bags", ["laptop", "notebook"], "one_of", None), ("Men's Jackets & Coats", ["coat", "parka"], "one_of", True),
                                                      ("Men's Sneakers", "men", "contains", True), ("Shoes for Men", ["shoe", "boot"], "one_of", True),
                                                      ("Kettles - Electric", ["kettle"], "one_of", True), ("Running Shoes (Men)", ["shoe"], "one_of", True)])
def test_a_kind_alternative_proves_a_label_only_as_its_head(label, values, op, relation):
    module, _ = _state([])
    assert module._category_relation(label, values, op) is relation


def test_before_a_decline_resting_on_unread_listings_each_is_read_while_the_decline_steps_remain():
    _, state = _state([{"id": "a", "name": "Plastic Bottle", "price": 9, "facts": {"material": "plastic"}}, {"id": "b", "name": "Steel Bottle", "price": 9}],
                      requirements=[{"field": "material", "op": "eq", "value": "stainless steel"}])
    state.sources["1"] = {"kind": "search", "role": "environment", "tool": "find_goods", "args": {"free_search_for": "bottle"}, "value": {"rows": []}}
    state.request_compiled, state.plan["decline_scope"] = True, True
    state.profile.products["b"].opened = False
    task = state.decline_probe_task(10)
    assert task is not None and task["kind"] == "code_open" and list(task["args"].values()) == ["b"]
    assert state.decline_probe_task(2) is None   # only the decline's own steps remain


def test_a_listing_the_commit_reading_rejected_does_not_fit_and_is_chosen_only_when_no_other_remains():
    _, state = _state([{"id": "a", "name": "Cotton Hand Towel", "price": 9, "facts": {"colour": "white"}}, {"id": "b", "name": "Plush Bath Towel", "price": 20, "facts": {"colour": "white"}}],
                      requirements=[{"field": "colour", "op": "eq", "value": "white"}])
    assert state.fits(("a", ""), "1", 1)
    state.ranked_down = {("a", ""): 1}
    assert not state.fits(("a", ""), "1", 1) and state.basket_choice()[0][1] == ("b", "")


@pytest.mark.parametrize("variants,vetoed", [([("red", "L", True), ("blue", "M", True)], "no_matching_variant"), ([("blue", "M", True), ("black", "M", True)], "contradicted:colour"),
                                             ([("red", "M", True), ("red", "L", True)], None)])
def test_a_property_only_the_variants_state_is_checked_and_the_bound_variant_matches(variants, vetoed):
    rows = [{"sku": "s%d" % index, "colour": colour, "size": size, "price": 9, "stock_ok": stock} for index, (colour, size, stock) in enumerate(variants)]
    _, state = _state([{"id": "t", "name": "Tee", "price": 9, "variants": rows}, {"id": "u", "name": "Tee Two", "price": 9, "facts": {"colour": "red"}}],
                      requirements=[{"field": "colour", "op": "eq", "value": "red"}, {"field": "size", "op": "eq", "value": "M"}])
    reasons = state.vetoes(("t", ""), "1", 1)
    assert (vetoed in reasons) if vetoed else not [reason for reason in reasons if reason in {"no_matching_variant", "contradicted:colour"}]
    if vetoed is None:
        assert state.variant_of("t")[0] == "s0"


@pytest.mark.parametrize("key,value,read", [("capacity_l", 1.2, "1.2 litres"), ("capacity (l)", 1.2, "1.2 litres"), ("volume_ml", 1700, "1.7 litres"), ("capacity_litres", 2, "2 litres")])
def test_a_unit_in_an_attribute_key_is_the_value_unit_of_that_property(key, value, read):
    field = "volume" if key.startswith("volume") else "capacity"
    _, state = _state([{"id": "k", "name": "Kettle", "price": 9, "facts": {key: value}}], requirements=[{"field": field, "op": "ge", "value": 1.5, "unit": "litres"}])
    row = next(iter(state.requirements.values()))
    assert state.listing_values(("k", ""), row)[0] == [read]


@pytest.mark.parametrize("record,price", [({"id": "a", "name": "A", "price_usd": 19.99}, 1999), ({"id": "a", "name": "A", "price_us_dollars": 19.99}, 1999),
                                          ({"id": "a", "name": "A", "price_dollars": 19.99}, None), ({"id": "a", "name": "A", "price": "$19.99"}, None),
                                          ({"id": "a", "name": "A", "price_cad": 19.99}, None)])
def test_d36_a_grounded_dollar_price_converts_to_us_cents_by_its_defined_factor_and_a_bare_dollar_never(record, price):
    _, state = _state([record], budget=2500)
    got = state.price_of("a")
    assert (got is None) if price is None else (got is not None and int(round(float(got))) == price)


def test_d36_a_declared_basis_that_disagrees_with_the_definition_converts_nothing():
    _, state = _state([{"id": "a", "name": "A", "price_usd": 19.99}], budget=2500)
    state.sources["opening"] = {"value": "Store note: 1 USD = 90 US cents."}
    assert state.price_of("a") is None


def test_an_all_empty_detail_response_is_no_record_and_the_listing_is_never_bought_on_it():
    module, state = _state([])
    assert module._products({"error": "", "result": None}, full=True, source="2", context_id="b3") == []


@pytest.mark.parametrize("query,phrase", [("Please find a desk lamp under 5000 US cents.", "desk lamp"), ("Get me a desk lamp, budget 5000 US cents.", "desk lamp"),
                                          ("Desk lamp, black finish, max 5000 US cents.", "desk lamp"), ("Could you order a black desk lamp for my study?", "black desk lamp"),
                                          ("I need a desk lamp under 5000 US cents.", "desk lamp"), ("A desk lamp please.", "desk lamp")])
def test_with_no_stated_want_the_code_reading_searches_with_the_requests_own_noun_phrase(query, phrase):
    _, state = _state([])
    state.sources["query"]["value"] = query
    state.code_request()
    assert state.code_kind == phrase


def test_real_model_spellings_are_folded_onto_the_protocol_without_changing_a_claim():
    module, _ = _state([])
    patch = module._protocol_shapes({"budget": "5000", "criteria": None, "requirements": {"id": "c", "field": "capacity", "op": "GE", "value": "1.8", "hard": "true", "quote": "holds at least 1.8 litres"},
                                     "roles": {"tool": "put_quantity", "role": "Cart-Add"}, "expected_quantities": {"1": "1"}}, "A rice cooker that holds at least 1.8 litres.", fill_units=True)
    row = patch["requirements"][0]
    assert patch["budget"] == 5000 and "criteria" not in patch and patch["expected_quantities"] == {"1": 1} and patch["roles"][0]["role"] == "cart_add"
    assert (row["op"], row["value"], row["hard"], row["unit"], row["source_id"]) == ("ge", 1.8, True, "litres", "query")


def test_a_reply_without_a_json_object_is_never_asked_for_again_in_its_own_shape():
    module, _ = _state([])
    brief = module._repair_brief({"error": ValueError("planner reply carries no complete JSON object"), "parsed": None, "content": "I would search first."})
    assert "no complete JSON object" in brief["instruction"] and "previous output with only the cited field" not in brief["instruction"]


@pytest.mark.parametrize("answer", ["I would search for the product and buy it.", {"plan": {"steps": ["search"]}, "requirements": "all"}, "429", "503"])
def test_with_no_usable_plan_the_episode_still_finishes_on_the_code_reading(answer):
    import test_six_candidate_r20_x0_package1 as P1
    world = P1.world_for("t-52bddabbe7")
    def respond(payload, proxy):
        return L.ProviderError(int(answer), "unavailable") if answer in ("429", "503") else answer
    P1.run(world, respond)
    assert world.orders or world.declines, P1.tools_of(world)


def test_the_code_reading_never_carts_past_a_stated_approval():
    _, state = _state([{"id": "a", "name": "Arc Desk Lamp", "price": 9}])
    state.sources["query"]["value"] = "A desk lamp please. Ask me for approval before you buy anything."
    state.request_compiled = False
    assert state.commit_pass(10) is None


S_, I_ = {"type": "string"}, {"type": "integer"}


@pytest.mark.parametrize("schema,slots,args", [
    ({"properties": {"query": {"type": "object", "properties": {"text": S_, "page": I_}, "required": ["text"]}}, "required": ["query"]}, {"text": "desk lamp"}, {"query": {"text": "desk lamp"}}),
    ({"properties": {"mode": {"type": "string", "enum": ["sku", "keyword"]}, "term": S_}, "required": ["mode", "term"], "description": "mode keyword searches names; mode sku looks up a stock code."},
     {"text": "desk lamp"}, {"mode": "keyword", "term": "desk lamp"}),
    ({"properties": {"terms": {"type": "array", "items": S_}}, "required": ["terms"]}, {"text": "desk lamp"}, {"terms": ["desk", "lamp"]}),
    ({"properties": {"items": {"type": "array", "items": {"type": "object", "properties": {"article": S_, "count": I_}, "required": ["article", "count"]}}}, "required": ["items"]},
     {"id": "l1", "count": 2}, {"items": [{"article": "l1", "count": 2}]}),
    ({"properties": {"article_number": I_, "verbose": {"type": "boolean"}}, "required": ["article_number"]}, {"id": "101"}, {"article_number": 101}),
])
def test_call_arguments_are_built_from_the_declared_schema(schema, slots, args):
    module, _ = _state([])
    assert module._schema_args(schema, slots, schema.get("description", "")) == args


@pytest.mark.parametrize("error,args,repaired", [("missing required parameter page", {"q": "lamp"}, {"q": "lamp", "page": 1}),
                                                 ("unknown parameter 'sort'", {"q": "lamp", "sort": "asc"}, {"q": "lamp"})])
def test_a_call_refused_for_its_arguments_is_repaired_once_against_the_schema(error, args, repaired):
    module, _ = _state([])
    schema = {"properties": {"q": S_, "page": I_, "sort": S_}, "required": ["q"]}
    assert module._argument_refusal({"error": error}) == error
    assert module._repaired_args(schema, args, error, {"text": "lamp"}) == repaired

