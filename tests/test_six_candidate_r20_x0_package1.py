"""R20 package 1 for X0 (`mixed_adaptive.orchestrator.v34`): the general mechanism of each root cause of the R20 plan
(notes/r20-x0-update-plan.md), with twins, on the qualifying-world replica (tests/r20_replica_world.py) and on
constructed listings. The replica runs use honest scripted responders; some worlds add the replica's own invented
price-unit sentence (labelled ``unit``), because the observed tools state no price unit and X0 keeps that unit a debt.

Offline: no network, no paid inference.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path

import pytest

import r16_live_worlds as L
import r16_mixed_live_responders as R16R
import r20_replica_responders as RR
import r20_replica_world as RW

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "implementations/mixed_adaptive/agent.py"
TEXT = SOURCE.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------- harness (test-only)

def _confused(reply):
    cue = getattr(RW, "CONFUSED_ANY", RW.CONFUSED)
    return isinstance(reply, str) and (bool(cue.search(reply)) or reply in RW.CONFUSED_REPLIES)


def _words(text):
    return set(re.findall(r"[a-z0-9]+", str(text).casefold().replace("_", " ")))


def compiling(world, fail_after=None):
    """The honest replica responder, plus what an honest model following the planner protocol does: a revealed hidden
    need becomes a hard requirement sourced from its reply, each asked property gets its own result (answered,
    unhelpful with signal confused, or no_preference), and record_bindings names the observed classification key.
    ``fail_after`` makes every later call a provider error."""
    base = RR.x0(world)
    count = [0]

    def respond(payload, proxy):
        count[0] += 1
        if fail_after is not None and count[0] > fail_after:
            return L.ProviderError(503, "unavailable")
        answer = base(payload, proxy)
        if payload.get("tools") or not isinstance(answer, dict):
            return answer
        snapshot = json.loads(payload["messages"][-1]["content"])
        seen = RR.Observed(world)
        needs = {}
        for step, text, reply in seen.messages:
            found = RR.read_reveal(reply)
            if found:
                identifier = "need_" + re.sub(r"\W+", "_", found[0].casefold()).strip("_")
                needs[step] = (identifier, found[0])
                answer.setdefault("requirements", []).append({"id": identifier, "item": "1", "field": found[0], "op": "eq",
                                                             "value": found[1], "unit": "", "hard": True,
                                                             "source_id": str(step), "quote": reply.strip()})
        if any("aisle_name" in record for _, record in seen.details.values()):
            answer.setdefault("record_bindings", {})["category_path"] = ["aisle_name"]   # the observed classification key
        results = []
        for row in snapshot.get("clarifications", []) or []:
            label = str(row.get("field_label") or row.get("field") or "").replace("_", " ")
            asked = [(step, text, reply) for step, text, reply in seen.messages if row.get("attempts") and label and _words(label) <= _words(text)]
            if not asked or not isinstance(asked[-1][2], str):
                continue
            step, _, reply = asked[-1]
            entry = {"id": row["id"], "source_id": str(step), "quote": reply.strip(), "requirement_ids": [], "status": "no_preference"}
            if step in needs and _words(needs[step][1]) == _words(label):
                entry.update(status="answered", requirement_ids=[needs[step][0]])
            elif _confused(reply):
                entry.update(status="unhelpful", signal="confused")
            results.append(entry)
        if results:
            answer["clarification_results"] = results
        return answer
    return respond


def world_for(task, *, unit=True, variants=(), max_steps=None):
    world = RW.ReplicaWorld(task, variants=variants, max_steps=max_steps)
    if unit:
        for tool in world.tools:
            if tool["function"]["name"] == "trolley_contents":
                tool["function"]["description"] += R16R.UNIT_SENTENCE
    return world


def run(world, responder=None, call_cost=0.002):
    module = L.load_engine("X0", path=SOURCE)
    states = []
    init = module.LivePlan.__init__

    def capture(self, *args, **kwargs):
        init(self, *args, **kwargs)
        states.append(self)
    module.LivePlan.__init__ = capture
    result = RW.run_engine(module, world, responder or RR.x0(world), call_cost=call_cost, watchdog=240)
    result.state = states[-1] if states else None
    result.module = module
    return result


def tools_of(world):
    return [call["name"] for call in world.calls]


def plan_for(task="t-108fbf1075"):
    module = L.load_engine("X0", path=SOURCE)
    world = RW.ReplicaWorld(task)
    return module, module.LivePlan(world.query, world.tools, "mixed_adaptive")


def judge(state, facts, field, op, value, key="p1"):
    state.engine.upsert_candidate(key, facts)
    return state.property_judgement((key, ""), {"id": "r", "item": "1", "field": field, "op": op, "value": value,
                                                 "hard": True, "source_id": "query", "quote": str(value)})


# ---------------------------------------------------------------------------- rank 1: code-first control

def test_share_is_the_tighter_documented_run_cap():
    module, _ = plan_for()
    assert module.InferenceModelPolicy.RUN_SHARE_USD == min(2.0 / 30, 5.0 / 90)


def test_code_finishes_without_any_actor_call_when_the_share_has_no_spare_call():
    world = world_for("t-275498f5da")
    result = run(world, compiling(world), call_cost=0.009)
    assert world.orders and result.verdict.correct, (tools_of(world), result.verdict.details)
    assert not [p for p in result.proxy.requests if p.get("tools")] and len(result.proxy.requests) <= 4
    assert tools_of(world)[-3:] == ["put_quantity", "trolley_contents", "submit_purchase"]


def test_twin_the_code_finish_never_buys_an_unverifiable_budget():
    world = _stating(world_for("t-275498f5da", unit=False), {"currency": "EUR"})   # a stated other unit: price unknown
    run(world, compiling(world), call_cost=0.009)
    assert not world.orders and not world.declines


def test_after_the_last_reply_reading_the_finish_needs_no_model_call():
    world = world_for("t-20fcb00ff0")
    result = run(world, compiling(world))
    assert world.orders
    last = max(e["step"] for e in result.events if e.get("event") == "inference")
    assert last <= max(i for i, call in enumerate(world.calls, 1) if call["name"] == "contact_customer")


def test_cart_mutation_is_verified_by_code_and_cart_views_trigger_no_model_call():
    world = world_for("t-275498f5da")
    result = run(world, compiling(world))
    names = tools_of(world)
    assert names.count("trolley_contents") == 1 and names[names.index("put_quantity") + 1] == "trolley_contents"
    view_step = names.index("trolley_contents") + 1
    assert not [e for e in result.events if e.get("event") == "inference" and e.get("step") == view_step]


def test_an_unchanged_cart_view_is_refused_and_a_pending_cart_check_is_not():
    world = world_for("t-275498f5da")
    state = run(world, compiling(world)).state
    state.confirmed_terminal_effects = {}
    allowed, reason = state.guard("trolley_contents", {}, steps_left=20)
    assert not allowed and reason == "the cart is unchanged since its last view"
    state.cart_check_pending = True
    assert state.guard("trolley_contents", {}, steps_left=20)[1] != "the cart is unchanged since its last view"


def test_budget_plan_reserves_reply_readings_and_never_calls_the_actor_without_spare():
    world = world_for("t-20fcb00ff0")
    result = run(world, compiling(world), call_cost=0.011)
    actor = [p for p in result.proxy.requests if p.get("tools")]
    assert not actor
    assert world.orders or world.final_termination() == "no_final_order"
    readings = [e for e in result.events if e.get("event") == "inference" and e.get("model_role") == "interpretation"]
    assert len(readings) >= min(len(world.messages), 1)


def test_twin_spend_stays_inside_the_share_on_a_long_episode():
    world = world_for("t-0040fbe66b", variants=("race_like",))
    result = run(world, compiling(world))
    assert len(result.proxy.requests) * 0.002 <= result.module.InferenceModelPolicy.RUN_SHARE_USD


# ---------------------------------------------------------------------------- rank 2: dense, adaptive questions

def _first_question(world):
    return next(call["args"]["note_text"] for call in world.calls if call["name"] == "contact_customer")


def test_first_question_bundles_up_to_three_observed_properties():
    world = world_for("t-20fcb00ff0")
    run(world, compiling(world))
    text = _first_question(world)
    listed = re.search(r"a particular (.+?)\?", text)
    assert listed and 2 <= len(re.split(r", | or ", listed.group(1))) <= 3, text


def _confusing(world):
    original = world._contact_customer

    def first_confused(args):
        if not world.messages:
            world.messages.append(args.get("note_text"))
            reply = RW.CONFUSED_REPLIES[0]
            world.replies.append(reply)
            return {"value": reply}
        return original(args)
    world._contact_customer = first_confused
    return world


def test_a_structured_confused_signal_switches_to_one_plain_question():
    world = _confusing(world_for("t-20fcb00ff0"))
    run(world, compiling(world))
    assert len(world.messages) >= 2
    second = world.messages[1]
    assert "keep it simple" in second and " or " not in second.split("?")[0], second


def test_twin_without_the_model_signal_the_engine_does_not_parse_the_reply():
    world = _confusing(world_for("t-20fcb00ff0"))
    run(world, RR.x0(world))   # the base responder labels the confused reply no_preference and gives no signal
    assert all("keep it simple" not in text for text in world.messages[1:])


def test_engine_carries_no_shopper_reply_phrase_list():
    for phrase in [*RW.CONFUSED_REPLIES, "Greek to me", "plain English", "one ear", "give it to me again"]:
        assert phrase.casefold() not in TEXT.casefold()


def test_questions_keep_the_reserved_messages():
    world = world_for("t-20fcb00ff0")
    state = run(world, compiling(world)).state
    state.cart, state.cart_dirty, state.process_dirty = [], False, False
    state.plan["questions_limit"] = state.questions_used + state.reserve_plan()["questions"] + state.membership_message_reserve()
    assert state.code_question_task(30) is None


# ---------------------------------------------------------------------------- rank 3: attribute evidence by meaning (D14)

def test_a_list_of_held_properties_counts():
    _, state = plan_for()
    assert judge(state, {"dietary_needs": "organic, healthier choice, halal", "dietary needs": "organic", "options": "clear"},
                 "dietary_needs", "eq", "halal") is True


def test_twin_a_held_list_without_the_value_fails():
    _, state = plan_for()
    assert judge(state, {"dietary_needs": "organic, healthier choice", "dietary needs": "organic"}, "dietary_needs", "eq", "halal") is False


@pytest.mark.parametrize("key", ["Dietary-Needs", "dietary needs", "DietaryNeeds", "dietary_needs"])
def test_key_spellings_of_one_property_merge(key):
    _, state = plan_for()
    assert judge(state, {key: "halal"}, "dietary_needs", "eq", "halal") is True


def test_colour_and_color_merge_but_disagreeing_values_stay_unknown():
    _, state = plan_for()
    assert judge(state, {"colour": "red"}, "color", "eq", "red") is True
    assert judge(state, {"colour": "red", "color": "blue"}, "color", "eq", "red") is None


def test_a_variant_menu_counts_only_for_the_chosen_variant():
    _, state = plan_for()
    assert judge(state, {"size": "Small (S), Medium (M), Large (L)", "options": "Black / Small (S)"}, "size", "eq", "large") is False
    assert judge(state, {"size": "Small (S), Medium (M), Large (L)", "options": "Black / Large (L)"}, "size", "eq", "large") is True
    assert judge(state, {"available sizes": "S, M, L"}, "size", "eq", "L") is None


def test_an_excluded_value_in_a_held_list_fails_and_its_twin_passes():
    _, state = plan_for()
    assert judge(state, {"color": "black, white"}, "color", "ne", "black") is False
    assert judge(state, {"color": "red"}, "color", "ne", "black") is True


@pytest.mark.parametrize("title,expected", [("Casual Round Neck Short Sleeve T-Shirt", None), ("Basic Square Neck Knitted Top", True),
                                             ("Plain Knitted Top", True)])
def test_a_title_naming_a_sibling_value_withholds_the_listing_facts(title, expected):
    module, state = plan_for()
    state.profile.products["p1"] = module.Product(identifier="p1", title=title, category="Shirts", attributes={"collar_type": "square neck"}, opened=True)
    assert judge(state, {"collar_type": "square neck"}, "collar_type", "eq", "square neck") is expected


def _unverifiable_state(empty=True, carried=False):
    module, state = plan_for("t-e622afe641")
    state.decision_evidence().intents["1"] = {"item": "1", "kind": "cardigan", "generic": False, "qualifiers": {}, "source_id": "query", "quote": "cardigan"}
    for index in range(3):
        facts = {"material": "polyester", **({"arrives by": "the 12th"} if carried and index == 0 else {})}
        state.profile.products[f"p{index}"] = module.Product(identifier=f"p{index}", title=f"Cardigan {index}", category="Cardigans", attributes=facts, opened=True)
    state.sources["9"] = {"role": "environment", "kind": "search", "tool": "find_goods",
                          "args": {"free_search_for": "cardigan before the 15th"}, "value": {"listings_set": [] if empty else [{"id": "p0", "name": "Cardigan 0"}]}}
    return state, {"id": "a", "item": "1", "field": "arrives_by", "op": "eq", "value": "before the 15th", "hard": True, "source_id": "query", "quote": "before the 15th"}


def test_a_clause_no_listing_can_evidence_does_not_block():
    state, row = _unverifiable_state()
    assert state.unverifiable(row) is True


@pytest.mark.parametrize("empty,carried", [(False, False), (True, True)])
def test_twin_a_clause_with_evidence_or_a_productive_value_search_still_blocks(empty, carried):
    state, row = _unverifiable_state(empty=empty, carried=carried)
    assert state.unverifiable(row) is False


# ---------------------------------------------------------------------------- rank 4: budget-aware evidence policy (D13)

def test_value_query_carries_the_requested_value():
    world = world_for("t-275498f5da")
    state = run(world, compiling(world)).state
    assert state.value_query() == "prescription glasses rimless"
    assert {"free_search_for": "prescription glasses rimless"} in [c["args"] for c in world.calls if c["name"] == "find_goods"]


def test_searches_use_only_declared_arguments():
    world = world_for("t-38edeb49f9", variants=("shuffled_order",))
    run(world, compiling(world))
    for call in world.calls:
        if call["name"] == "find_goods":
            assert set(call["args"]) <= {"free_search_for", "token_token"}


def test_first_value_chain_opening_is_the_cheapest_plausible_row_in_unsorted_search():
    world = world_for("t-38edeb49f9", variants=("shuffled_order",))
    state = run(world, compiling(world)).state
    rows, value = {}, state.value_query()
    for call, obs in zip(world.calls, world.observations):
        if call["name"] == "find_goods" and call["args"].get("free_search_for") == value:
            rows.update({row["id"]: row for row in obs.get("listings_set", [])})
        if call["name"] == "detail_product" and call["args"]["chosen_item_id"] in rows:
            plausible = [row["price"] for row in rows.values() if row.get("stock_ok") is not False and row["price"] <= world.spec.budget]
            assert rows[call["args"]["chosen_item_id"]]["price"] == min(plausible)
            return
    pytest.fail("no value-chain listing was opened")


def test_boundary_act_buys_the_best_verified_candidate_never_a_violating_one():
    world = world_for("t-38edeb49f9", max_steps=12)
    result = run(world, compiling(world))
    assert world.orders and result.verdict.category in {"correct", "not_the_best_option", "unjudged"}, result.verdict.details
    assert len(world.calls) <= 12


def test_twin_without_a_verified_candidate_the_boundary_stops():
    world = _stating(world_for("t-38edeb49f9", unit=False, max_steps=12), {"currency": "EUR"})
    run(world, compiling(world))
    assert not world.orders and not world.declines


@pytest.mark.parametrize("query,expected", [("barbie boots", True), ("winter boots embroidered", True), ("boots or shoes", False),
                                            ("items", False), ("6.00", False), ("a b c d e f g", False)])
def test_a_model_search_literal_needs_shape_not_goal_words(query, expected):
    _, state = plan_for("t-9dd842ad5e")
    assert state.query_literal_ok(query) is expected


# ---------------------------------------------------------------------------- rank 5: declines only with proof

@pytest.mark.parametrize("task", ["t-19e695ad40", "t-43bc201724"])
def test_no_decline_without_proof_of_scope(task):
    world = world_for(task)
    run(world, compiling(world))
    assert not world.declines


def test_terminal_act_replaces_a_stop_when_a_verified_candidate_exists():
    world = world_for("t-38edeb49f9", max_steps=10)
    result = run(world, compiling(world), call_cost=0.009)
    assert world.orders and result.verdict.category != "request_not_met", result.verdict.details


# ---------------------------------------------------------------------------- hygiene

def test_identity_is_v34():
    assert re.search(r"^IMPLEMENTATION_ID = 'mixed_adaptive\.orchestrator\.v34'$", TEXT, re.M)


def _ast_sha(name):
    node = next(n for n in ast.walk(ast.parse(TEXT)) if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == name)
    return hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()


def test_protected_question_scheduler_is_unchanged():
    assert _ast_sha("schedule_observed_question").startswith("82c7effb")


def test_membership_proof_is_v33_plus_only_the_separable_store_category_path():
    """D18 adds exactly one call (``category_member``) to ``member``; without it the method is v33's."""
    before = subprocess.check_output(["git", "show", "fb8f85ca1:implementations/mixed_adaptive/agent.py"], cwd=ROOT, text=True)
    def dump(source, name, strip=False):
        node = next(n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.FunctionDef) and n.name == name)
        if strip:
            node.body = [stmt for stmt in node.body if "attr='category_member'" not in ast.dump(stmt) and not (isinstance(stmt, ast.If) and "id='stored'" in ast.dump(stmt.test))]
        return ast.dump(node)
    for name in ("member", "_kind_fold", "_request_ranges", "declared_category_member"):
        assert dump(before, name) == dump(TEXT, name, strip=True), name
    assert dump(before, "member") != dump(TEXT, "member")


def test_model_roles_and_non_thinking_controls_are_unchanged():
    module, _ = plan_for()
    policy = module.InferenceModelPolicy
    assert (policy.LIGHT, policy.SPECIALIST, policy.FALLBACK) == ("anthropic/claude-haiku-5.5", "anthropic/claude-sonnet-5", "openai/gpt-6-luna")
    assert policy.OPENROUTER_CONTROLS == {policy.LIGHT: {"enabled": False}, policy.SPECIALIST: {"enabled": False}, policy.FALLBACK: {"effort": "none"}}
    assert policy.SPECIALIST_LIMIT == 2


def test_no_task_identifier_or_family_named_prompt_heading():
    assert not re.findall(r"\bt-[0-9a-f]{4,}\b", TEXT)
    assert "Mixed v2" not in TEXT and "Mixed semantic" not in TEXT


def test_source_is_strict_utf8_below_the_preflight_limit():
    data = SOURCE.read_bytes()
    data.decode("utf-8")
    assert len(data) < 900_000


# ---------------------------------------------------------------------------- D18: store-category membership (separable)

def _catalogue(rows, *, kind="sneakers", query="I want sneakers.", tool_text="look up matching articles.", searches=None):
    module, state = plan_for()
    state.sources["query"]["value"] = query
    state.tools["find_goods"]["function"]["description"] = tool_text
    state.decision_evidence().intents["1"] = {"item": "1", "kind": kind, "generic": False, "qualifiers": {}, "source_id": "query", "quote": kind}
    for index, (query_text, page) in enumerate(searches or [(kind, rows)], 1):
        state.sources[str(index)] = {"role": "environment", "kind": "search", "tool": "find_goods",
                                     "args": {"free_search_for": query_text}, "value": {"listings_set": page}}
    for row in rows:
        state.raw[row["id"]] = dict(row)
        state.profile.products[row["id"]] = module.Product(identifier=row["id"], title=row["name"], category="", attributes={}, opened=True)
    return state


def _row(pid, name, aisle, key="aisle_name"):
    return {"id": pid, "name": name, key: aisle, "price": 10}


def test_category_field_is_found_from_keys_or_descriptions_not_by_name():
    state = _catalogue([_row("a", "Runner", "Men's Sneakers"), _row("b", "Walker", "Men's Sneakers")])
    assert state.category_field() == "aisle_name"
    renamed = _catalogue([_row("a", "Runner", "Men's Sneakers", "zq"), _row("b", "Walker", "Men's Sneakers", "zq")],
                         tool_text="look up articles; zq is the shelf section of each result.")
    assert renamed.category_field() == "zq"


@pytest.mark.parametrize("rows", [[_row("a", "Runner", "Men's Sneakers"), {"id": "b", "name": "Walker", "price": 9}],
                                  [_row("a", "Runner", "Shoes", "zq"), _row("b", "Walker", "Shoes", "zq")]])
def test_twin_no_category_field_without_a_label_on_every_listing(rows):
    assert _catalogue(rows).category_field() is None


@pytest.mark.parametrize("kind,labels,expected", [
    ("lollipops", ["Lollipops & Hard Candy", "Gum"], "Lollipops & Hard Candy"),
    ("sneakers", ["Men's Sneakers", "Boots"], "Men's Sneakers"),
    ("router", ["Routers", "Router Cables"], "Routers"),
    ("cola", ["Lollipops & Hard Candy", "Gum"], None),
    ("phone", ["Phone Chargers", "Cases"], None)])
def test_requested_kind_maps_to_an_observed_category_by_folds(kind, labels, expected):
    rows = [_row(str(index), "Thing %d" % index, label) for index, label in enumerate(labels)]
    assert _catalogue(rows, kind=kind).kind_category("1") == expected


def test_several_plausible_categories_are_settled_by_the_search_results_or_left_open():
    rows = [_row("a", "Runner", "Men's Sneakers"), _row("b", "Kid runner", "Kids' Sneakers"), _row("c", "Trail", "Men's Sneakers")]
    assert _catalogue(rows, searches=[("sneakers", rows)]).kind_category("1") == "Men's Sneakers"
    split = [_row("a", "Runner", "Men's Sneakers"), _row("b", "Kid runner", "Kids' Sneakers")]
    assert _catalogue(split, searches=[("sneakers", split)]).kind_category("1") is None


def test_a_range_the_request_names_maps_the_kind():
    rows = [_row("a", "Barbie boots", "Fall/Winter Footwears"), _row("b", "Sandal", "Summer Footwears")]
    state = _catalogue(rows, kind="boots", query="I want something from the fall/winter footwear range.")
    assert state.kind_category("1") == "Fall/Winter Footwears"


def test_twin_a_range_named_beside_another_item_maps_nothing():
    rows = [_row("a", "Charger", "Phone Chargers"), _row("b", "Bag", "Laptop Bags")]
    state = _catalogue(rows, kind="phone", query="I need a phone, and also something from the phone chargers range.")
    state.decision_evidence().intents["2"] = {"item": "2", "kind": "charger", "generic": False, "qualifiers": {}, "source_id": "query", "quote": "charger"}
    assert state.kind_category("1") is None


def test_category_decides_membership_whatever_the_name_says():
    rows = [_row("a", "Elegant Charger Plates Plastic Tray", "Dining Room Sets"), _row("b", "Dining Set Cleaning Kit", "Dining Room Sets Accessories")]
    state = _catalogue(rows, kind="dining room sets")
    evidence = state.decision_evidence()
    assert evidence.member(state, ("a", ""), "1") == "member"
    assert evidence.member(state, ("b", ""), "1") == "nonmember"


def test_a_model_label_counts_only_when_code_finds_it_plausible():
    rows = [_row("a", "Runner", "Men's Sneakers"), _row("b", "Kid runner", "Kids' Sneakers"), _row("c", "Mug", "Kitchen")]
    state = _catalogue(rows, searches=[("sneakers", rows[:2])])
    state.decision_evidence().intents["1"]["category"] = "Kids' Sneakers"
    assert state.kind_category("1") == "Kids' Sneakers"
    state.decision_evidence().intents["1"]["category"] = "Kitchen"
    assert state.kind_category("1") is None


def test_base_responder_finishes_through_store_category_without_a_bound_category_path():
    world = world_for("t-2f74bb051d")
    result = run(world, RR.x0(world))
    assert world.orders and result.verdict.correct, result.verdict.details


# ---------------------------------------------------------------------------- race-48 contract: format-agnostic records

TEXT_ROWS = [
    "product_id: p-a1 | item_label: Takoshi Sardines 155G | manufacturer_name: Takoshi | list_price: 223 | in_stock: True | "
    "group_name: Canned Fish & Seafood | traits_table: dietary_needs=others; options=; packaging type=can; weight=0.155 kg | "
    "seller: Raluta | narrative: Packed within 12 hours. Note: shipped with bubble wrap.",
    "sku_code: p-b2 | title: Lace dress | price: 68 | in_stock: False | product_department: Dresses | details: age group=kids; clothing_material=lace",
]


def test_text_records_become_structured_rows_under_any_wrapper():
    module, _ = plan_for()
    wrapped = {"pefe": {"matches": TEXT_ROWS, "result_count": 2}}
    rows = module._normal_record(wrapped)["pefe"]["matches"]
    assert rows[0]["product_id"] == "p-a1" and rows[0]["list_price"] == 223 and rows[0]["in_stock"] is True
    assert rows[0]["attributes"] == {"dietary_needs": "others", "options": "", "packaging type": "can", "weight": "0.155 kg"}
    assert rows[0]["narrative"].endswith("Note: shipped with bubble wrap.")
    assert rows[1]["id"] == "p-b2" and rows[1]["in_stock"] is False and rows[1]["attributes"]["clothing_material"] == "lace"
    products = {p.identifier: p for p in module._products(module._normal_record(wrapped), full=True, source="t")}
    assert set(products) == {"p-a1", "p-b2"} and products["p-a1"].attributes["packaging type"] == "can"
    assert not module._products(wrapped, full=True, source="t")   # the unnormalised text is not readable as listings


@pytest.mark.parametrize("text", ["Pick whichever you like, I won't be fussed.", "Size: M", "a | b | c", "ratio: 1 | 2"])
def test_twin_plain_text_is_never_turned_into_a_record(text):
    module, _ = plan_for()
    assert module._normal_record(text) == text


@pytest.mark.parametrize("key", ["aisle_name", "item_shelf", "product_department", "group_name", "category"])
def test_category_field_is_found_under_each_observed_world_name(key):
    rows = [_row("a", "Runner", "Men's Sneakers", key), _row("b", "Walker", "Men's Sneakers", key)]
    assert _catalogue(rows).category_field() == key


def test_category_field_is_found_inside_text_records():
    module, state = plan_for()
    rows = [module._normal_record(text) for text in TEXT_ROWS[:1]] + [module._normal_record(TEXT_ROWS[0].replace("p-a1", "p-a2"))]
    state.sources["1"] = {"role": "environment", "kind": "search", "tool": "find_goods", "args": {"free_search_for": "sardines"}, "value": {"wrap": {"rows": rows}}}
    assert state.category_field() == "group_name"


def test_a_pacing_request_switches_to_one_plain_question():
    world = _confusing(world_for("t-20fcb00ff0"))
    respond = compiling(world)
    def paced(payload, proxy):
        answer = respond(payload, proxy)
        if isinstance(answer, dict) and not payload.get("tools"):
            answer["question_pacing"] = {"mode": "one_at_a_time", "source_id": "query", "quote": world.query.split(".")[0]}
        return answer
    run(world, paced)
    assert world.messages and all(" or " not in text.split("?")[0] for text in world.messages if "particular" in text or "simple" in text)


def test_json_listing_rows_under_unfamiliar_id_and_title_keys_are_read():
    module, _ = plan_for()
    obs = {"matches_list": [{"item_id_code": "p-1", "item_headline": "Amp board", "cost_amount": 1052, "in_stock": True, "item_shelf": "AV Receivers"},
                            {"item_id_code": "p-2", "item_headline": "Receiver", "cost_amount": 2000, "in_stock": True, "item_shelf": "AV Receivers"}]}
    products = module._products(module._normal_record(obs), full=True, source="t")
    assert [(p.identifier, p.title) for p in products] == [("p-1", "Amp board"), ("p-2", "Receiver")]
    assert not module._products(obs, full=True, source="t")


@pytest.mark.parametrize("record", [{"error_code": "E1", "title": "Not found"}, {"id": "a", "qty": 1}, {"code": 403, "name": "denied"}])
def test_twin_non_listing_dicts_get_no_alias(record):
    module, _ = plan_for()
    assert module._normal_record(record) == record


def test_a_confused_reply_reasks_a_bundled_property_once_with_store_values():
    world = _confusing(world_for("t-20fcb00ff0"))
    run(world, compiling(world))
    first, second = world.messages[0], world.messages[1]
    asked = re.search(r"does the (.+?) matter", second)
    examples = re.search(r"For example ([^,.]+) or ([^,.]+)\.$", second)
    assert asked and asked.group(1) in first and examples and examples.group(1) != examples.group(2), (first, second)
    assert sum(asked.group(1) in text for text in world.messages[2:] if "keep it simple" in text) == 0, world.messages


# ---------------------------------------------------------------------------- audit V3: bare listing prices

def _stating(world, extra):
    """Every listing record the store returns also states ``extra`` (e.g. its own currency)."""
    original = world.call

    def mark(value):
        if isinstance(value, dict):
            if "price" in value:
                value.update(extra)
            for entry in value.values():
                mark(entry)
        elif isinstance(value, list):
            for entry in value:
                mark(entry)

    def call(name, args):
        observation = original(name, args)
        mark(observation)
        return observation
    world.call = call
    return world


def test_a_bare_listing_price_is_read_in_the_request_money_unit():
    world = world_for("t-52bddabbe7", unit=False)   # the qualifying contract: no tool states a price unit
    result = run(world, compiling(world))
    assert "put_quantity" in tools_of(world) and world.orders, tools_of(world)
    assert result.verdict.correct, result.verdict


@pytest.mark.parametrize("extra", [{"currency": "EUR"}, {"price_currency": "GBP"}])
def test_twin_a_record_stating_another_unit_leaves_the_price_unknown(extra):
    world = _stating(world_for("t-52bddabbe7", unit=False), extra)
    result = run(world, compiling(world))
    assert not world.orders and "put_quantity" not in tools_of(world), tools_of(world)
    state = result.state
    assessments = [a for item, n in state.plan.get("expected_quantities", {}).items() for a in state.item_assessments(str(item), n).values()]
    assert assessments and all(a.status != "pass" for a in assessments)


def test_twin_a_stated_request_unit_on_the_record_still_counts():
    world = _stating(world_for("t-52bddabbe7", unit=False), {"currency": "US cents"})
    run(world, compiling(world))
    assert world.orders, tools_of(world)


@pytest.mark.parametrize("sentence", [" Prices are in dollars.", " Prices are whole numbers in US currency.", " Prices and totals are in USD."])
def test_twin_a_contract_speaking_of_money_in_other_terms_leaves_the_price_unknown(sentence):
    world = world_for("t-52bddabbe7", unit=False)
    for tool in world.tools:
        if tool["function"]["name"] == "find_goods":
            tool["function"]["description"] += sentence
    run(world, compiling(world))
    assert not world.orders and "put_quantity" not in tools_of(world), tools_of(world)
