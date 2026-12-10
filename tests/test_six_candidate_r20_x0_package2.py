"""X0 R20 package 2 (v35): one controller, the audited decision rule, a normalising boundary with an invariance gate,
the specification checked against its source, and the dialogue twin merge.

Each test names the root cause it guards (RC-1 to RC-5 of the package record) and has a twin that must not change.
The replica (`tests/r20_replica_world.py`) is the development world; nothing here keys on a task's expected answer.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path

import pytest

import r16_live_worlds as L
import r20_replica_world as RW
import test_six_candidate_r20_x0_package1 as P1

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "implementations/mixed_adaptive/agent.py"
TEXT = SOURCE.read_text(encoding="utf-8")
world_for, run, compiling, tools_of, plan_for, stating = P1.world_for, P1.run, P1.compiling, P1.tools_of, P1.plan_for, P1._stating


def failing(world):
    def respond(payload, proxy):
        return L.ProviderError(503, "unavailable")
    return respond


def decisions(world):
    return ([sorted((line["id"], line["how_many"]) for line in order["lines"]) for order in world.orders], len(world.declines))


# ---------------------------------------------------------------------------- RC-1: one controller (E2)

def test_no_model_call_chooses_a_tool():
    world = world_for("t-52bddabbe7", unit=False)
    result = run(world, compiling(world))
    assert world.orders and not [request for request in result.proxy.requests if request.get("tools")]


@pytest.mark.parametrize("variants", [(), ("renamed_contract",), ("race48_contract",)])
def test_the_finish_happens_with_every_model_call_failing(variants):
    world = world_for("t-52bddabbe7", unit=False, variants=variants)
    run(world, failing(world))
    assert world.orders or world.declines, tools_of(world)


def test_twin_a_world_with_no_purchase_tool_never_buys():
    world = world_for("t-52bddabbe7", unit=False)
    world.tools = [tool for tool in world.tools if tool["function"]["name"] != "submit_purchase"]
    run(world, failing(world))
    assert not world.orders


def test_contract_roles_come_from_schema_and_description():
    faithful = RW.ReplicaWorld("t-52bddabbe7")
    renamed = RW.ReplicaWorld("t-52bddabbe7", variants=("renamed_contract",))
    module = L.load_engine("X0", path=SOURCE)
    roles = module._contract_roles(faithful.tools)
    assert roles["buy"]["tool"] == "submit_purchase" and roles["decline"]["tool"] == "decline" and roles["view"]["tool"] == "trolley_contents"
    assert roles["cart"]["tool"] == "put_quantity" and roles["cart"]["mode"] == "delta" and roles["cart"]["add"] and roles["cart"]["drop"]
    roles = module._contract_roles(renamed.tools)
    assert (roles["buy"]["tool"], roles["buy"]["args"]) == ("ConcludeTask", {"KindType": "commit"}) and roles["decline"]["args"] == {"KindType": "no_order"}
    assert roles["cart"]["tool"] == "SetToCart" and roles["cart"]["mode"] == "set" and "view" not in roles


def test_a_basket_of_two_items_is_carted_and_bought_by_code():
    module, state = plan_for()
    state.plan["expected_quantities"] = {"1": 1, "2": 2}
    state.plan["candidate_items"] = {"a": "1", "b": "2"}
    state.contract_cache = {"cart": {"tool": "put_quantity", "id": "article", "quantity": "count_needed", "verb": "verb_type", "add": "plus", "drop": "discard", "mode": "delta", "variant": None},
                            "buy": {"tool": "submit_purchase", "args": {}}, "view": {"tool": "trolley_contents", "args": {}}}
    for identifier in ("a", "b"):
        state.raw[identifier] = {"id": identifier, "name": "Thing " + identifier, "price": 10, "stock_ok": True}
        state.profile.products[identifier] = module.Product(identifier=identifier, title="Thing " + identifier, opened=True)
    assert state.commit_task(20)["kind"] == "commit_reading"   # E4 reads the basket before any cart action
    state.commit_read = {module._stable(sorted([("a", 1), ("b", 2)])): True}
    first = state.commit_task(20)
    assert first["tool_name"] == "put_quantity" and first["args"]["article"] == "a" and first["args"]["count_needed"] == 1
    state.code_cart = {"a": 1}
    second = state.commit_task(20)
    assert second["args"]["article"] == "b" and second["args"]["count_needed"] == 2
    state.code_cart, state.cart_seen = {"a": 1, "b": 2}, True
    assert state.commit_task(20)["tool_name"] == "submit_purchase"


# ---------------------------------------------------------------------------- RC-2: the audited decision rule (E1)

def _state(rows, budget=None, unit="US cents", requirements=()):
    module, state = plan_for()
    state.plan["budget"], state.plan["money_unit"] = budget, unit
    state.sources["query"]["value"] = "I need a thing. I can spend %s %s." % (budget, unit) if budget is not None else "I need a thing."
    for index, row in enumerate(requirements):
        state.requirements["r%d" % index] = {"id": "r%d" % index, "item": "1", "hard": True, "source_id": "query", "quote": "x", **row}
    for row in rows:
        state.raw[row["id"]] = dict(row)
        product = module.Product(identifier=row["id"], title=row.get("name", ""), attributes=row.get("facts", {}), opened=True)
        state.profile.products[row["id"]] = product
        state.engine.upsert_candidate(row["id"], row.get("facts", {}))
    return module, state


def test_v3_over_budget_is_inclusive():
    _, state = _state([{"id": "a", "name": "A", "price": 100}, {"id": "b", "name": "B", "price": 101}], budget=100)
    state.budget_literal_grounded = lambda: True
    assert state.vetoes(("a", ""), "1", 1) == [] and state.vetoes(("b", ""), "1", 1) == ["over_budget"]


def test_v5_out_of_stock_vetoes_and_unknown_stock_does_not():
    _, state = _state([{"id": "a", "name": "A", "stock_ok": False}, {"id": "b", "name": "B"}])
    assert state.vetoes(("a", ""), "1", 1) == ["out_of_stock"] and state.vetoes(("b", ""), "1", 1) == []


@pytest.mark.parametrize("value,expected", [("polyester", True), ("wooden", False), ("polyester, wood", False)])
def test_v2_contradiction_needs_every_value_to_differ_and_word_forms_do_not_count(value, expected):
    _, state = _state([{"id": "a", "name": "A", "facts": {"material": value}}], requirements=[{"field": "material", "op": "eq", "value": "wood"}])
    assert bool(state.contradicted(("a", ""), state.requirements["r0"])) is expected


def test_twin_a_missing_key_is_unknown_never_a_veto():
    _, state = _state([{"id": "a", "name": "A", "facts": {"colour": "red"}}], requirements=[{"field": "material", "op": "eq", "value": "wood"}])
    assert state.vetoes(("a", ""), "1", 1) == []


def test_evidence_ranks_before_price():
    _, state = _state([{"id": "cheap", "name": "C", "price": 5, "facts": {"colour": "red"}}, {"id": "dear", "name": "D", "price": 50, "facts": {"material": "wood"}}],
                      requirements=[{"field": "material", "op": "eq", "value": "wood"}])
    assert state.ranked("1", 1)[0] == ("dear", "")


def test_twin_without_requirements_price_decides_under_a_cheapest_objective():
    _, state = _state([{"id": "cheap", "name": "C", "price": 5}, {"id": "dear", "name": "D", "price": 50}])
    state.plan["criteria"] = [{"field": "@price", "direction": "min"}]
    assert state.ranked("1", 1)[0] == ("cheap", "")


def test_a_variant_list_counts_only_when_the_cart_can_bind_the_variant():
    _, state = _state([{"id": "menu", "name": "M", "price": 5, "facts": {"color": "red, blue", "available colors": "red, blue"}}, {"id": "plain", "name": "P", "price": 50, "facts": {"weight": "1 kg"}}],
                      requirements=[{"field": "color", "op": "eq", "value": "red"}])
    state.contract_cache = {"cart": {"tool": "put_quantity", "id": "article", "quantity": None, "verb": None, "add": None, "drop": None, "mode": "delta", "variant": None}}
    without = state.rank_key(("menu", ""), "1", 1)
    state.contract_cache = {"cart": {**state.contract_cache["cart"], "variant": "colour_choice"}}
    state.ranked_cache = {}
    assert state.rank_key(("menu", ""), "1", 1) < without


def test_the_guaranteed_finish_buys_at_the_reserve_point():
    world = world_for("t-20fcb00ff0", unit=False, max_steps=9)
    run(world, failing(world))
    assert world.orders


def test_d24_declines_only_when_nothing_found_is_allowed_and_nothing_fits_or_states():
    rows = [{"id": "a", "name": "Red Thing", "facts": {"colour": "red"}}, {"id": "b", "name": "Blue Thing", "stock_ok": False, "facts": {"colour": "blue"}}]
    _, state = _state(rows, requirements=[{"field": "colour", "op": "eq", "value": "blue"}])
    state.sources["1"] = {"role": "environment", "kind": "search", "tool": "find_goods", "args": {"q": "thing"}, "value": {"rows": [{"id": "a", "name": "Red Thing"}, {"id": "b", "name": "Blue Thing"}]}}
    assert state.decline_due()   # every listing is vetoed (V2 by a value the store uses, V5)
    _, unstated = _state(rows[:1], requirements=[{"field": "colour", "op": "eq", "value": "blue"}])
    unstated.sources["1"] = state.sources["1"]
    assert not unstated.decline_due()   # a V2 veto by a value no listing states may be a mis-bound requirement: no decline
    _, other = _state([{"id": "a", "name": "Thing", "facts": {"colour": "red, blue"}}], requirements=[{"field": "colour", "op": "eq", "value": "blue"}])
    other.sources["1"] = state.sources["1"]
    assert not other.decline_due()   # a live listing states the value: not declined


# ---------------------------------------------------------------------------- RC-3: the normalising boundary (E3)

@pytest.mark.parametrize("task", ["t-52bddabbe7", "t-4818b794cc", "t-0040fbe66b"])
def test_metamorphic_gate_identical_decisions_under_contract_transforms(task):
    """Renamed keys, tools and arguments, wrapped observations and text records: the same orders and declines."""
    results = []
    for variants in [(), ("text_records",), ("wrapped_observations",), ("renamed_contract",), ("text_records", "wrapped_observations", "renamed_contract")]:
        world = world_for(task, unit=False, variants=variants)
        run(world, compiling(world))
        results.append(decisions(world))
    assert all(result == results[0] for result in results), results


@pytest.mark.parametrize("record,expected", [({"price": 18}, 18), ({"list_price": "89"}, 89), ({"pricing": {"amount": 7, "currency": "US cents"}}, 7), ({"price": "$18"}, 18)])
def test_canonical_price_is_read_from_the_record_key_named_for_price(record, expected):
    module = L.load_engine("X0", path=SOURCE)
    assert module._canonical_price(record)[0] == expected


@pytest.mark.parametrize("written,unit,known", [("$18", "US cents", False), ("$18", "USD", True), ("USD 0.18", "US cents", False), ("18 cents", "US cents", True)])
def test_a_currency_symbol_names_its_money_and_never_agrees_with_another_unit(written, unit, known):
    _, state = _state([{"id": "a", "name": "A", "price": written}], budget=100, unit=unit)
    state.budget_literal_grounded = lambda: True
    assert (state.price_of("a") is not None) is known


def test_a_single_wrapper_key_is_unwrapped_but_an_error_is_kept():
    module = L.load_engine("X0", path=SOURCE)
    assert module._unwrapped({"pefe": {"matches": [1], "next": 2}}) == {"matches": [1], "next": 2}
    assert module._unwrapped({"pefe": {"matches": [1]}}) == module._unwrapped({"matches": [1]})
    assert module._unwrapped({"error": {"code": 1}}) == {"error": {"code": 1}}


def test_ranking_does_not_depend_on_row_order():
    rows = [{"id": "a", "name": "A", "price": 7}, {"id": "b", "name": "B", "price": 7}, {"id": "c", "name": "C", "price": 3}]
    _, forward = _state(rows)
    _, backward = _state(list(reversed(rows)))
    assert forward.ranked("1", 1) == backward.ranked("1", 1)


# ---------------------------------------------------------------------------- RC-4: the specification against its source (E4)

def test_negated_request_terms_no_requirement_owns_are_detected():
    module, state = plan_for()
    state.sources["query"]["value"] = "I'll take slip-on only, no laces, no buckles, no straps. Nothing found? Just say so, and no substitutes. Total of 3 messages, no more."
    assert state.unowned_negations() == ["laces", "buckles", "straps"]


def test_twin_a_negation_owned_by_a_requirement_of_the_same_polarity_is_not_reported():
    module, state = plan_for()
    state.sources["query"]["value"] = "No laces, please."
    state.requirements["r0"] = {"id": "r0", "item": "1", "field": "closure", "op": "ne", "value": "laces", "hard": True}
    assert state.unowned_negations() == []


def test_a_listing_stating_an_unowned_excluded_term_ranks_down():
    _, state = _state([{"id": "lace", "name": "Boot with laces", "price": 1}, {"id": "plain", "name": "Plain boot", "price": 9}])
    state.negated_terms = ("laces",)
    assert state.ranked("1", 1)[0] == ("plain", "")


def test_a_commit_reading_disagreement_never_stops_the_episode():
    world = world_for("t-52bddabbe7", unit=False)
    base = compiling(world)
    read = []

    def respond(payload, proxy):
        if not payload.get("tools") and "Check a purchase decision" in payload["messages"][0]["content"]:
            listing = json.loads(payload["messages"][-1]["content"])["listings"][0]["id"]
            read.append(listing)
            return {"verdicts": [{"id": listing, "fits": False}]}
        return base(payload, proxy)
    result = run(world, respond)
    assert read and world.orders and (read[0], "") in result.state.__dict__.get("ranked_down", {}), (read, tools_of(world))


def test_a_disagreement_ranks_the_listing_below_every_agreeing_one():
    _, state = _state([{"id": "a", "name": "A", "price": 1}, {"id": "b", "name": "B", "price": 2}])
    assert state.ranked("1", 1)[0] == ("a", "")
    state.ranked_down = {("a", ""): 1}
    assert state.ranked("1", 1) == [("b", ""), ("a", "")]


# ---------------------------------------------------------------------------- RC-5: twin spellings in bundles

@pytest.mark.parametrize("left,right,twin", [
    ("max upload speed", "maximum upload speed", True), ("storage type", "storage type gr", True), ("connectivity speed", "connectivity speed ghz", True),
    ("max upload speed", "max download speed", False), ("pack size", "pack type", False), ("material", "clothing material", False)])
def test_abbreviation_and_unit_token_spellings_merge_and_distinct_properties_do_not(left, right, twin):
    module, state = plan_for()
    assert state.twin_property(state.property_words(left), state.property_words(right)) is twin


def test_bundles_never_ask_about_stock_or_price_keys():
    world = world_for("t-3254025544", unit=False)
    run(world, compiling(world))
    assert all("stock" not in text and "price" not in text for text in world.messages), world.messages


# ---------------------------------------------------------------------------- hygiene

def test_identity_is_v35():
    assert "IMPLEMENTATION_ID = 'mixed_adaptive.orchestrator.v35'" in TEXT


def test_source_is_strict_utf8_below_the_preflight_limit():
    assert len(SOURCE.read_bytes()) < 900_000
    SOURCE.read_bytes().decode("utf-8")


def test_no_actor_prompt_or_family_named_heading_remains():
    assert "_ACTOR" not in TEXT and "Mixed v2" not in TEXT and not re.search(r"\bt-[0-9a-f]{10}\b", TEXT)


def test_protected_question_scheduler_and_model_roles_are_unchanged():
    tree = ast.parse(TEXT)
    node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "schedule_observed_question")
    assert hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest().startswith("82c7effb")
    policy = next(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == "InferenceModelPolicy")
    assert hashlib.sha256(ast.dump(policy, include_attributes=False).encode()).hexdigest().startswith("08422cdc")


# ---------------------------------------------------------------------------- v34 review findings (root causes in code v35 keeps)

def _bundle_state(reply):
    module, state = plan_for()
    state.profile.products["p1"] = module.Product(identifier="p1", title="Webcam", attributes={"microphone": "none", "condition": "new"}, opened=True)
    ids = []
    for field in ("microphone", "condition"):
        question = state.clarifications.register("observed:1:" + field, "1", field, [{"microphone": "none", "condition": "new"}], field_label=field, display_evidence=[field])
        state.clarifications.mark_asked(question.identifier)
        ids.append(question.identifier)
    args = {"note_text": "For the webcam, which microphone or condition do you need?"}
    state.bundle_actions = {module._stable(("contact_customer", args)): ids}
    state.sources["5"] = {"role": "shopper", "kind": "message", "tool": "contact_customer", "args": args, "value": reply}
    for identifier in ids:
        state.clarifications.record_response(identifier, "no_preference", "5")
    return state


@pytest.mark.parametrize("reply,free", [("Pick whichever you like, I've got no separate mic.", False), ("Any of those is fine; I only drink it chilled from a metal can.", False),
                                        ("Pick whichever you like, I won't be fussed.", True)])
def test_b2_a_bundle_reply_is_free_only_when_the_whole_reply_reads_as_indifference(reply, free):
    state = _bundle_state(reply)
    assert state.bundle_reply_free("5", reply) is free


def test_u1_a_qualified_key_is_evidence_and_an_erroring_search_is_not_absence():
    rows = [{"id": "p%d" % i, "name": "Shirt %d" % i, "facts": {"fabric_material": "cotton"}} for i in range(3)]
    _, state = _state(rows, requirements=[{"field": "fabric", "op": "eq", "value": "polyester"}])
    state.sources["9"] = {"role": "environment", "kind": "search", "tool": "find_goods", "args": {"q": "polyester shirt"}, "value": {"error": "search failed"}}
    row = state.requirements["r0"]
    assert not state.unverifiable_now(row) and state.contradicted(("p0", ""), row) and "contradicted:fabric" in state.vetoes(("p0", ""), "1", 1)


@pytest.mark.parametrize("where", ["nested", "envelope", "parameter", "opening", "inr"])
def test_v3a_a_unit_stated_where_the_price_is_declared_leaves_the_price_unknown(where):
    _, state = _state([{"id": "a", "name": "A", "price": 18}], budget=100)
    state.budget_literal_grounded = lambda: True
    if where == "nested":
        state.raw["a"]["pricing"] = {"currency": "EUR"}
    elif where == "envelope":
        state.sources["3"] = {"role": "environment", "kind": "search", "tool": "find_goods", "args": {"q": "a"}, "value": {"currency": "EUR", "rows": [{"id": "a", "name": "A", "price": 18}]}}
    elif where == "parameter":
        state.tools["find_goods"]["function"]["parameters"]["properties"]["free_search_for"]["description"] = "Words to search; every price returned is in euros."
    elif where == "opening":
        state.sources["opening"] = {"role": "environment", "kind": "opening", "value": "Every price in this shop is quoted in euros."}
    else:
        state.tools["find_goods"]["function"]["description"] += " Prices are in INR."
    assert state.price_of("a") is None


@pytest.mark.parametrize("sentence", [" Each result shows its price in the store currency.", " Refunds are paid back as store credit.", " Every price is an integer number of US cents."])
def test_v3b_a_money_word_that_binds_no_other_unit_to_prices_keeps_the_price(sentence):
    _, state = _state([{"id": "a", "name": "A", "price": 18}], budget=100)
    state.budget_literal_grounded = lambda: True
    state.tools["find_goods"]["function"]["description"] += sentence
    assert state.price_of("a") == 18


def test_q3_a_title_naming_a_sibling_value_ranks_below_and_is_no_veto():
    rows = [{"id": "dean", "name": "Dean Table Set Wood Metal Legs", "price": 5, "facts": {"table base": "solid"}},
            {"id": "qidor", "name": "Qidor Table Set", "price": 9, "facts": {"table base": "solid"}},
            {"id": "iker", "name": "Iker Table", "price": 7, "facts": {"table base": "legs"}}]
    _, state = _state(rows, requirements=[{"field": "table base", "op": "eq", "value": "solid"}])
    assert state.vetoes(("dean", ""), "1", 1) == [] and state.ranked("1", 1)[0] == ("qidor", "")


@pytest.mark.parametrize("text,expected", [("product_id: 00123 | item_label: Desk Lamp", "00123"), ("sku_code: 0451 | item_label: Bulb", "0451")])
def test_n_zero_padded_identifiers_keep_their_digits(text, expected):
    module = L.load_engine("X0", path=SOURCE)
    record = module._normal_record(text)
    assert expected in record.values()


def test_n_a_title_or_description_shaped_like_a_record_stays_text():
    module = L.load_engine("X0", path=SOURCE)
    record = module._normal_record({"id": "p1", "name": "Shirt Size: M | Color: Red", "description": "Pack: single | Sugar: none"})
    assert record["name"] == "Shirt Size: M | Color: Red" and record["description"] == "Pack: single | Sugar: none"


@pytest.mark.parametrize("hold", [False, True])
def test_open_clause_policy_switch_holds_only_under_h(hold, monkeypatch):
    module, state = _state([{"id": "a", "name": "A", "price": 5, "facts": {"colour": "red"}}])
    state.ledger_unowned = ["It has to be cordless."]
    monkeypatch.setattr(module, "_OPEN_CLAUSES_HOLD", hold)
    assert state.clause_hold(("a", ""), "1") is hold
    assert (state.basket_choice() is None) is hold


# ---------------------------------------------------------------------------- causes found on recorded real output

def test_a_negated_store_value_is_not_a_word_form_of_the_value():
    _, state = _state([{"id": "a", "name": "A", "facts": {"packaging type": "not plastic bottles"}}], requirements=[{"field": "packaging type", "op": "eq", "value": "plastic bottles"}])
    assert "contradicted:packaging type" in state.vetoes(("a", ""), "1", 1)


@pytest.mark.parametrize("row,value,vetoed", [({"field": "halal", "op": "eq", "value": True}, "not halal", True), ({"field": "halal", "op": "eq", "value": True}, "halal", False),
                                              ({"field": "@title", "op": "contains", "value": "bench"}, "not bench seating", True), ({"field": "@title", "op": "contains", "value": "bench"}, "bench seating", False)])
def test_a_wanted_word_the_store_writes_as_a_value_is_evidence_and_its_negation_contradicts(row, value, vetoed):
    _, state = _state([{"id": "a", "name": "A", "facts": {"dietary needs": value}}], requirements=[row])
    assert bool(state.vetoes(("a", ""), "1", 1)) is vetoed


def test_an_at_prefixed_attribute_requirement_is_judged_on_that_attribute():
    _, state = _state([{"id": "a", "name": "A", "facts": {"colour": "not blue"}}], requirements=[{"field": "@colour", "op": "contains", "value": "blue"}])
    assert state.vetoes(("a", ""), "1", 1) == ["contradicted:colour"]


def test_a_dropped_co_clause_word_the_store_writes_ranks_its_listings_first():
    module, state = _state([{"id": "plain", "name": "Shirt A", "price": 9, "facts": {"style": "basic"}}, {"id": "fancy", "name": "Shirt D", "price": 1, "facts": {"style": "not basic"}}],
                           requirements=[{"field": "@title", "op": "contains", "value": "shirt"}])
    state.sources["query"]["value"] = "I want a shirt in a basic style."
    state.request_compiled = True
    assert state.residual_clauses() == ["basic"] and state.ranked("1", 1)[0] == ("plain", "")


# ---------------------------------------------------------------------------- V3 on the payable, cart lines read from the store

def _quote_tool(description):
    return {"type": "function", "function": {"name": "price_check", "description": description,
                                             "parameters": {"type": "object", "properties": {"item_ref": {"type": "string"}, "units_n": {"type": "integer"}}, "required": ["item_ref", "units_n"]}}}


@pytest.mark.parametrize("description,quote", [("Tells you the total due for an item and unit count, fees included.", True),
                                               ("Adds units of an item to the trolley.", False)])
def test_a_quote_tool_is_read_from_its_description_and_a_cart_tool_is_not_a_quote(description, quote):
    module = L.load_engine("X0", path=SOURCE)
    assert ("quote" in module._contract_roles([_quote_tool(description)])) is quote


@pytest.mark.parametrize("due,refused", [(130, True), (100, False)])
def test_v3_holds_on_the_quoted_payable_and_a_payable_within_the_budget_proceeds(due, refused):
    module, state = _state([{"id": "a", "name": "A", "price": 90}], budget=100)
    state.budget_literal_grounded = lambda: True
    state.tools["price_check"] = _quote_tool("Tells you the total due for an item and unit count, fees included.")
    state.contract_cache = {"quote": {"tool": "price_check", "id": "item_ref", "quantity": "units_n"}, "buy": {"tool": "submit_purchase", "args": {}}}
    task = state.payable_task({"a": 1}, 20)
    assert task["tool_name"] == "price_check" and task["args"] == {"item_ref": "a", "units_n": 1}
    state.sources["7"] = {"role": "environment", "kind": "quote", "tool": "price_check", "args": task["args"], "value": {"amount_due": due, "currency": "US cents"}}
    assert (state.payable_task({"a": 1}, 20) == "refused") is refused
    assert (("a", "") in state.__dict__.get("refused_keys", set())) is refused


@pytest.mark.parametrize("written,expected", [("12,400 US cents", "12400"), ("USD 14.50", "14.50"), ("$14.50", "14.50")])
def test_a_price_written_with_its_own_unit_keeps_the_number_and_the_unit(written, expected):
    module = L.load_engine("X0", path=SOURCE)
    number, unit, _ = module._canonical_price({"id": "a", "price": written})
    assert str(number) == expected and unit


def test_twin_a_price_in_another_unit_than_the_budget_is_unknown():
    _, state = _state([{"id": "a", "name": "A", "price": "EUR 14.50"}, {"id": "b", "name": "B", "price": "1,450 US cents"}], budget=2000)
    state.budget_literal_grounded = lambda: True
    assert state.price_of("a") is None and state.price_of("b") == 1450


@pytest.mark.parametrize("row,expected", [({"ref": "x", "units_n": 1, "line_amount": 750}, {"x": 1}), ({"ref": "x", "qty": 2, "line_amount": 750}, {"x": 2}),
                                          ({"ref": "x", "units_n": 3}, {"x": 3})])
def test_a_cart_line_count_is_the_cart_tools_own_count_field_not_a_money_amount(row, expected):
    _, state = _state([{"id": "x", "name": "X"}])
    state.contract_cache = {"cart": {"tool": "stash_item", "id": "pick_ref", "quantity": "units_n", "verb": None, "add": None, "drop": None, "mode": "delta", "variant": None}}
    assert state.cart_rows({"stash_total": 750, "stash_lines": [row], "currency": "US cents"}) == expected


def test_an_unreadable_cart_view_is_made_once_per_cart_change():
    module, state = _state([{"id": "a", "name": "A", "price": 5}])
    state.contract_cache = {"cart": {"tool": "put_quantity", "id": "article", "quantity": "count_needed", "verb": "verb_type", "add": "plus", "drop": "discard", "mode": "delta", "variant": None},
                            "buy": {"tool": "submit_purchase", "args": {}}, "view": {"tool": "trolley_contents", "args": {}}}
    state.commit_read = {module._stable([("a", 1)]): True}
    state.code_cart = {"a": 1}
    assert state.commit_task(20)["kind"] == "cart_view"
    state.record_cart({"kind": "cart_view"}, {"note": "your trolley is ready"})
    assert state.commit_task(20)["tool_name"] == "submit_purchase"


@pytest.mark.parametrize("record,expected", [({"amount": 1200, "currency": "US cents"}, 1200), ({"amount": 2}, None), ({"amount_off": 3, "currency": "US cents"}, None),
                                             ({"price": 5, "amount": 9, "currency": "US cents"}, 5)])
def test_an_amount_the_record_pairs_with_its_currency_is_the_price_and_a_bare_amount_is_not(record, expected):
    module = L.load_engine("X0", path=SOURCE)
    assert module._canonical_price(record)[0] == expected


def test_v3_and_the_cheapest_objective_hold_when_the_store_names_the_price_amount():
    rows = [{"id": "a", "name": "A", "amount": 1200, "currency": "US cents"}, {"id": "b", "name": "B", "amount": 1501, "currency": "US cents"},
            {"id": "c", "name": "C", "amount": 750, "currency": "US cents"}]
    _, state = _state(rows, budget=1500)
    state.budget_literal_grounded = lambda: True
    state.plan["criteria"] = [{"field": "@price", "direction": "min"}]
    assert state.vetoes(("b", ""), "1", 1) == ["over_budget"] and state.ranked("1", 1)[0] == ("c", "")


# ---------------------------------------------------------------------------- a dropped compile: ordering, paging and written values by code

@pytest.mark.parametrize("sentence,ordered", [("Among those that fit, the cheapest one gets the lead role.", True), ("I don't need the cheapest one, just a sturdy one.", False),
                                              ("Price is not a concern.", False)])
def test_a_stated_lowest_price_ordering_is_read_by_code_and_a_negated_one_is_not(sentence, ordered):
    module, state = plan_for()
    state.plan["criteria"] = []
    state.sources["query"]["value"] = "I want a router with a 5V input. " + sentence
    state.code_request()
    assert (state.criteria() == [{"field": "@price", "direction": "min"}]) is ordered


def test_twin_a_compiled_ordering_is_kept_over_the_code_reading():
    module, state = plan_for()
    state.plan["criteria"] = [{"field": "rating", "direction": "max"}]
    state.sources["query"]["value"] = "I want a router; the cheapest one gets the lead role."
    state.code_request()
    assert state.criteria() == [{"field": "rating", "direction": "max"}]


def _paged_state(description, reply):
    module, state = plan_for()
    state.tools["find_goods"]["function"]["description"] = description
    state.tools["find_goods"]["function"]["parameters"]["properties"]["token_token"] = {"type": "string"}
    return state, {"tool": "find_goods", "kind": "search", "role": "environment", "args": {"free_search_for": "Routers"}, "value": reply}


@pytest.mark.parametrize("reply,following", [({"further": "qb1", "listings_set": []}, {"free_search_for": "Routers", "token_token": "qb1"}),
                                             ({"further": None, "listings_set": []}, None)])
def test_a_search_page_follows_the_reply_key_the_description_pairs_with_the_cursor_parameter(reply, following):
    state, source = _paged_state("Keyword search, four per page. To read the next page, call again and pass further as token_token; further is null on the last page.", reply)
    assert state.code_next_page(source) == following


def test_twin_a_reply_key_the_description_does_not_pair_with_the_parameter_is_not_a_cursor():
    state, source = _paged_state("Keyword search over the whole store.", {"further": "qb1", "listings_set": []})
    assert state.code_next_page(source) is None


@pytest.mark.parametrize("value,vetoed,evidence", [("not bench seating", True, False), ("bench seating", False, True)])
def test_a_text_value_under_a_key_the_listing_lacks_is_judged_where_the_store_writes_it(value, vetoed, evidence):
    _, state = _state([{"id": "a", "name": "A", "facts": {"table feature": value}}], requirements=[{"field": "bench seating", "op": "contains", "value": "bench seating"}])
    row = state.requirements["r0"]
    assert bool(state.vetoes(("a", ""), "1", 1)) is vetoed and (state.value_flag(("a", ""), row) is True) is evidence


def test_twin_a_key_the_listing_holds_is_judged_on_that_key():
    _, state = _state([{"id": "a", "name": "A", "facts": {"table feature": "bench seating", "seat": "not bench seating"}}],
                      requirements=[{"field": "table feature", "op": "contains", "value": "bench seating"}])
    assert state.value_flag(("a", ""), state.requirements["r0"]) is None and state.vetoes(("a", ""), "1", 1) == []


def test_a_cart_line_is_not_merged_into_the_listing_record():
    _, state = _state([{"id": "a", "name": "A", "price": 750}])
    state.observe({"lines": [{"id": "a", "price": 1500, "how_many": 2}]}, "trolley_contents", {}, 5, {"role": "cart_view"}, state.catalog)
    assert state.record_of("a")["price"] == 750 and "how_many" not in state.record_of("a")


def _aisle_state(kind, aisles):
    rows = [{"id": "p%d" % index, "name": "Thing %d" % index, "aisle_name": aisle, "price": 10 + index} for index, aisle in enumerate(aisles)]
    module, state = _state(rows)
    state.sources["1"] = {"role": "environment", "kind": "search", "tool": "find_goods", "args": {"free_search_for": kind}, "value": {"rows": rows}}
    state.plan["candidate_items"] = {row["id"]: "1" for row in rows}
    state.item_kind = lambda item: kind
    return state


def test_a_kind_copying_the_aisle_with_an_ampersand_resolves_it_and_v1_vetoes_the_accessory_aisle():
    # The veto audit's H1 instruction ("fix the &/and fold"): the kind's words are the aisle's own, "&" read as "and".
    state = _aisle_state("multipacks and sharing bags", ["Multipacks & Sharing Bags", "Multipacks & Sharing Bags Accessories", "Multipacks & Sharing Bags Accessories"])
    assert state.kind_category("1") == "Multipacks & Sharing Bags"
    assert "out_of_category" in state.vetoes(("p1", ""), "1", 1) and "out_of_category" not in state.vetoes(("p0", ""), "1", 1)


def test_twin_a_kind_that_changes_a_word_of_the_aisle_stays_a_set_and_its_extension_only_ranks_below():
    # R19 package 4 keeps "table and chairs" / "Tables & Chairs" unresolved; the audited V1 never vetoes unresolved.
    state = _aisle_state("table and chairs", ["Tables & Chairs", "Tables & Chairs Accessories", "Tables & Chairs Accessories"])
    assert state.kind_category("1") is None
    assert "out_of_category" not in state.vetoes(("p1", ""), "1", 1) and state.extended_category(("p1", ""), "1") and not state.extended_category(("p0", ""), "1")
    assert state.ranked("1", 1)[0] == ("p0", "")


def test_twin_a_kind_no_label_carries_whole_is_still_read_as_alternatives():
    state = _aisle_state("kettles or toasters", ["Kettles", "Toasters"])
    assert state.kind_category("1") is None


@pytest.mark.parametrize("sentence,residual", [("I want a shirt. It's my little curtain call, with the lights low.", []),
                                               ("I want a shirt in a low style.", ["low"]),
                                               ("I want a shirt in a style that is not low.", [])])
def test_a_residual_co_clause_comes_only_from_an_owned_sentence_and_never_from_a_negated_word(sentence, residual):
    module, state = _state([{"id": "a", "name": "Shirt A", "price": 9, "facts": {"style": "low"}}, {"id": "b", "name": "Shirt B", "price": 1, "facts": {"style": "basic"}}],
                           requirements=[{"field": "@title", "op": "contains", "value": "shirt"}])
    state.sources["query"]["value"] = sentence
    state.request_compiled = True
    assert state.residual_clauses() == residual


@pytest.mark.parametrize("task", ["t-20fcb00ff0", "t-a38af7fbd2"])
def test_a_wrapped_shopper_reply_crosses_the_same_boundary_as_every_read(task):
    results = []
    for variants in [(), ("wrapped_observations",)]:
        world = world_for(task, unit=False, variants=variants)
        run(world, compiling(world))
        results.append(decisions(world))
    assert results[0] == results[1], results


def test_twin_a_requirement_naming_its_own_property_is_not_judged_on_another_key():
    # A store that writes "square neck" under an unrelated key while its neckline is "round neck" is no evidence for a
    # collar requirement: the requirement names its property, so only that property judges it (audited V2).
    _, state = _state([{"id": "a", "name": "A", "facts": {"m_top_neckline": "square neck", "neckline": "round neck"}}],
                      requirements=[{"field": "collar_type", "op": "eq", "value": "square neck"}])
    assert state.value_flag(("a", ""), state.requirements["r0"]) is None


@pytest.mark.parametrize("fails", [True, False])
def test_unit_conflict_switch_fails_v3_under_s_and_leaves_an_unknown_price_under_f(fails, monkeypatch):
    module, state = _state([{"id": "a", "name": "A", "price": "$18"}, {"id": "b", "name": "B", "price": 1500}], budget=2000)
    state.budget_literal_grounded = lambda: True
    monkeypatch.setattr(module, "_UNIT_CONFLICT_FAILS", fails)
    assert state.price_of("a") is None and state.unit_conflict("a")
    assert ("budget_unverifiable" in state.vetoes(("a", ""), "1", 1)) is fails


def test_twin_a_bare_price_with_no_stated_unit_is_no_unit_conflict():
    module, state = _state([{"id": "b", "name": "B", "price": 1500}], budget=2000)
    state.budget_literal_grounded = lambda: True
    assert not state.unit_conflict("b") and state.vetoes(("b", ""), "1", 1) == []


# ---------------------------------------------------------------------------- fix pass: two cart tools, one unit basis, one question

def _two_cart_tools():
    def tool(name, description, props, required):
        return {"type": "function", "function": {"name": name, "description": description,
                                                 "parameters": {"type": "object", "properties": props, "required": required}}}
    return [tool("SetCart", "Set the cart quantity of an item.", {"id": {"type": "string"}, "quantity": {"type": "integer"}}, ["id", "quantity"]),
            tool("AddToCart", "Add the exact product and quantity to the cart.", {"id": {"type": "string"}, "quantity": {"type": "integer", "minimum": 1}}, ["id", "quantity"])]


def _cart_state(roles=()):
    module, state = _state([{"id": "a", "name": "A", "price": 5}])
    for tool in _two_cart_tools():
        state.tools[tool["function"]["name"]] = tool
    for name in [name for name in state.tools if name in {"put_quantity"}]:
        del state.tools[name]
    state.plan["roles"] = list(roles)
    state.contract_cache = None
    return module, state


@pytest.mark.parametrize("roles,expected", [((), "SetCart"), (({"tool": "AddToCart", "role": "cart_add"},), "AddToCart"),
                                            (({"tool": "find_goods", "role": "cart_add"},), "SetCart")])
def test_the_plans_cart_binding_chooses_among_cart_tools_the_schema_qualifies(roles, expected):
    _, state = _cart_state(roles)
    assert [option["tool"] for option in state.contract()["cart_options"]] == ["SetCart", "AddToCart"]
    assert state.contract()["cart"]["tool"] == expected


@pytest.mark.parametrize("reply,unsupported", [({"error": {"message": "Unknown tool: SetCart"}}, True), ({"error": {"message": "Out of stock"}}, False)])
def test_a_cart_tool_the_store_does_not_serve_is_replaced_once_and_a_refusal_is_not(reply, unsupported):
    module, state = _cart_state()
    task = state.cart_task("a", 1, 0)
    assert task["tool_name"] == "SetCart"
    state.record_cart(task, reply)
    assert (state.contract()["cart"]["tool"] == "AddToCart") is unsupported
    assert ((("a", "") in state.__dict__.get("refused_keys", set()))) is (not unsupported)


@pytest.mark.parametrize("sentence,price,expected", [(" Prices and totals are in USD. 1 USD equals 100 US cents.", 12.34, 1234),
                                                     (" Prices and totals are in USD.", 12.34, None),
                                                     (" Prices are in dollars. 1 dollar equals 100 cents.", 12.34, None)])
def test_a_conflicting_unit_converts_only_on_a_declared_basis_between_grounded_units(sentence, price, expected):
    _, state = _state([{"id": "a", "name": "A", "price": price}], budget=2000)
    state.budget_literal_grounded = lambda: True
    state.tools["find_goods"]["function"]["description"] += sentence
    got = state.price_of("a")
    assert (got is None and expected is None) or (got is not None and float(got) == expected)


def test_twin_an_unverifiable_budget_never_supports_a_decline():
    module, state = _state([{"id": "a", "name": "A", "price": "$18"}, {"id": "b", "name": "B", "price": "$20"}], budget=2000)
    state.budget_literal_grounded = lambda: True
    state.sources["3"] = {"role": "environment", "kind": "search", "tool": "find_goods", "args": {"free_search_for": "thing"}, "value": {"rows": [{"id": "a"}, {"id": "b"}]}}
    assert all("budget_unverifiable" in state.vetoes((key, ""), "1", 1) for key in ("a", "b"))
    assert not state.owned_veto(("a", ""), "1", 1) and not state.decline_due()
