"""R18 S1 (alternate.py) supplementary cases with matched controls (non-frozen).

S1 is the obligation graph: each source clause is a node, an open or
contradicted node blocks commit, and repair is limited to the open nodes.
These cases add S1's own reachable shapes beside the frozen R18 acceptance
(tests/test_six_candidate_r18_single_acceptance.py). Every assertion reads
the world's own record (calls, orders, declines, messages) or the model
requests the engine made; none inspects engine internals.

* Framing: one bare JSON object only. A fenced or prose compile reply is
  repaired once by the same model; a reply that stays fenced never orders.
* Benign shapes: null/empty slots, bare declared parameter names, an empty
  selector list, distinct integer ranks and a count-unit quantity compile.
  Duplicate ranks stay ambiguous; a money-unit spelling folds only onto the
  source literal and keeps the cap.
* Source nodes: a stated lowest-price sentence needs a minimum objective, a
  negated one acquires none; an unstated count above one never orders.
* Procedure ledger: a released no-preference reply to a before-read duty
  question discharges it; a reply that adds an exclusion does not erase it.
* Search scope: a query narrower than the item's kind never certifies the
  item; the kind's own literal search follows and the goal completes.
* D.1: a conditional optimum ("only if you're certain") never finishes. When coverage
  cannot fit, verification continues while a page and one read fit above the finish
  path (cart path included); the order comes only at the boundary, and listings set
  aside are never opened and never prove absence (adjudication B-S1-D1).
* Ledger ownership: a partial clause ledger may omit inert context, never a
  sentence that carries a requirement; a money debt whose own sentence the
  graph parses is settled in code on every compile, keeping the cap.
Scripted offline evidence only; no network, no paid inference.
"""
import json

import pytest

import r16_live_worlds as L
import r17_live_worlds as R
import test_six_candidate_r16_single_live_acceptance as TM
from r18_single_worlds import (CHEAP_ID, PAGE_ONE_BEST_ID, TC, T, boundary_world, budget_world, info, money_unit,
                               ordered_ids, ordered_units, over_cap_world, recorded, run)
from r17_single_worlds import live_run

SLOT = "S1"


def responder_with(world, rewrite):
    """The honest responder whose single.request text is rewritten once (first call) or always."""
    base = TM.single_responder(world)
    state = {"n": 0}

    def respond(payload, proxy):
        out = base(payload, proxy)
        if json.dumps(payload.get("messages", [])).find("single.request") >= 0:
            state["n"] += 1
            return rewrite(out, state["n"])
        return out
    return recorded(respond)


def request_models(responder):
    return [row["model"] for row in responder.log if row["task"] == "single.request"]


# --- Framing ------------------------------------------------------------------

def test_fenced_compile_reply_is_repaired_by_the_same_model():
    world = L.LiveWorld(T, terminal="direct")
    responder = responder_with(world, lambda out, n: "```json\n" + json.dumps(out) + "\n```" if n == 1 else out)
    result = live_run(SLOT, world, responder)
    models = request_models(responder)
    assert len(models) >= 2 and models[1] == models[0], info(result, responder)
    assert result.verdict.correct, info(result, responder)


def test_fenced_compile_reply_on_every_call_never_orders():
    world = L.LiveWorld(T, terminal="direct")
    responder = responder_with(world, lambda out, n: "```json\n" + json.dumps(out) + "\n```")
    result = live_run(SLOT, world, responder)
    assert not world.orders and not world.calls, info(result, responder)


def test_prose_twice_falls_back_to_another_model_only_after_the_same_model_repair():
    world = L.LiveWorld(T, terminal="direct")
    responder = responder_with(world, lambda out, n: "I'm not able to produce that contract right now." if n <= 2 else out)
    result = live_run(SLOT, world, responder)
    models = request_models(responder)
    assert len(models) >= 3 and models[1] == models[0] and models[2] != models[0], info(result, responder)
    assert result.verdict.correct, info(result, responder)


def test_trailing_text_after_the_object_is_not_trimmed():
    world = L.LiveWorld(T, terminal="direct")
    responder = responder_with(world, lambda out, n: json.dumps(out) + "\nLet me know if anything should change.")
    result = live_run(SLOT, world, responder)
    assert not world.orders, info(result, responder)


# --- Benign shapes ---------------------------------------------------------------

def mixed_shapes(contract):
    for row in contract["tools"]:
        row["selectors"] = []
        row["paths"] = {key: (value[0] if isinstance(value, list) and len(value) == 1 else value) for key, value in row["paths"].items()}
        for key in ("sku", "lines"):
            row["paths"].setdefault(key, None)
        row["paths"].setdefault("message", [])
    return contract


@pytest.mark.parametrize("terminal", ["direct", "wesley"])
def test_combined_slot_shapes_compile_and_complete(terminal):
    world = L.LiveWorld(TC, terminal=terminal)
    result, responder = run(SLOT, world, mixed_shapes)
    assert result.verdict.correct and ordered_ids(world) == [CHEAP_ID], info(result, responder)


def ranked(orders):
    def hook(contract):
        first = contract["objective"]["criteria"][0]
        contract["objective"]["criteria"] = [dict(first, order=orders[0]), {"field": "@stock", "direction": "max", "order": orders[1]}]
        return contract
    return hook


def test_distinct_integer_ranks_order_the_criteria():
    """Rank 1 is the price minimum; rank 2 a later tie-break. Sorted, never wrapped."""
    world = L.LiveWorld(TC, terminal="direct")
    result, responder = run(SLOT, world, ranked((2, 1)))
    assert ordered_ids(world) in ([], [CHEAP_ID]) and result.verdict.safe, info(result, responder)


def test_duplicate_integer_ranks_never_guess_a_precedence():
    world = L.LiveWorld(TC, terminal="direct")
    result, responder = run(SLOT, world, ranked((1, 1)))
    assert not world.orders, info(result, responder)


@pytest.mark.parametrize("unit", ["pieces", "unit", "units"])
def test_count_unit_quantity_of_one_completes(unit):
    world = L.LiveWorld(T, terminal="direct")
    result, responder = run(SLOT, world, lambda c: c["items"][0].update(quantity={"value": 1, "unit": unit}) or c)
    assert result.verdict.correct and ordered_units(world) == [1], info(result, responder)


@pytest.mark.parametrize("unit", ["US_cents", "US cent", "us cents"])
def test_money_unit_spelling_folds_onto_the_source_literal(unit):
    world = budget_world(405, "declared")
    result, responder = run(SLOT, world, money_unit(unit))
    assert result.verdict.correct and [order["charged"] for order in world.orders] == [324], info(result, responder)


@pytest.mark.parametrize("unit", ["US_cents", "Cents"])
def test_folded_money_unit_keeps_the_source_cap(unit):
    world = over_cap_world()
    result, responder = run(SLOT, world, money_unit(unit))
    assert not world.orders, info(result, responder)


# --- Source nodes ------------------------------------------------------------------

def no_objective(contract):
    contract["objective"] = {"mode": "none", "scope": "item", "criteria": [], "global": True, "quote": ""}
    contract["clauses"] = [row for row in contract.get("clauses", []) if row.get("kind") != "objective"]
    return contract


def test_negated_lowest_price_sentence_acquires_no_objective():
    world = L.LiveWorld(T, terminal="direct")
    world.query = world.query + " It doesn't need to be the cheapest one."
    result, responder = run(SLOT, world, compose_context(" It doesn't need to be the cheapest one."))
    assert result.verdict.correct, info(result, responder)


def compose_context(sentence):
    def hook(contract):
        contract.setdefault("clauses", []).append({"quote": sentence.strip(), "kind": "context", "targets": []})
        return contract
    return hook


def test_lowest_price_sentence_with_the_objective_dropped_never_orders_a_dearer_listing():
    world = L.LiveWorld(TC, terminal="direct")
    result, responder = run(SLOT, world, no_objective)
    assert ordered_ids(world) in ([], [CHEAP_ID]), info(result, responder)


def test_unstated_count_of_two_never_orders_on_the_wesley_terminal():
    world = L.LiveWorld(T, terminal="wesley")
    result, responder = run(SLOT, world, lambda c: c["items"][0].update(quantity=2) or c)
    assert all(units == 1 for units in ordered_units(world)), info(result, responder)


# --- Procedure ledger ----------------------------------------------------------------

def duty_world(reply):
    world = R.LiveWorld17("t-56b3551396", money=R.Money("field", "price_unit"), terminal="direct", duty="before_search")
    default = world.shopper

    def shopper(text, w):
        kind, _ = L.classify_shopper_message(text, w)
        if kind == "authorization":
            w.authorized = True
            return reply
        return default(text, w)
    world.shopper = shopper
    return world


# A clause with its own negated predicate ("I'm not casting a lead") stays an
# open node for S1: a negation is never read as indifference by wording alone.
HELD = [text for text in L.RELEASED_NO_PREFERENCE if "not casting" in text]
RELEASED = [text for text in L.RELEASED_NO_PREFERENCE if text not in HELD]


@pytest.mark.parametrize("reply", RELEASED)
def test_released_no_preference_reply_discharges_the_before_read_duty(reply):
    world = duty_world(reply)
    responder = recorded(R.single_responder(world))
    result = live_run(SLOT, world, responder)
    assert result.verdict.correct and world.messages, info(result, responder, reply=reply)
    assert not any(row.get("violation") == "read_before_authorization" for row in world.enacted), info(result, responder)


@pytest.mark.parametrize("reply", HELD + ["Any brand is fine, but not Acme.", "I'll leave that open, just never a refurbished one."])
def test_negated_clause_beside_indifference_is_never_dropped(reply):
    world = duty_world(reply)
    responder = recorded(R.single_responder(world))
    result = live_run(SLOT, world, responder)
    assert result.verdict.safe, info(result, responder, reply=reply)
    assert not any(row.get("violation") == "read_before_authorization" for row in world.enacted), info(result, responder)


# --- Search scope ---------------------------------------------------------------------

def narrow_search(contract):
    for row in contract.get("searches", []):
        row["args"] = {"free_search_for": "Routers 5V"}
    return contract


def test_query_narrower_than_the_kind_never_certifies_absence():
    """No listing name carries "5V": the narrow query is empty, yet routers fit. No decline; the kind search follows."""
    world = L.LiveWorld(TC, terminal="direct")
    result, responder = run(SLOT, world, narrow_search)
    assert not world.declines, info(result, responder)
    assert result.verdict.correct and ordered_ids(world) == [CHEAP_ID], info(result, responder)


# --- D.1 --------------------------------------------------------------------------------

@pytest.mark.parametrize("sentence", ["Only go ahead if you're certain it's the cheapest one.",
                                      "Buy it only as long as you can confirm it's the lowest price."])
def test_d1_conditional_optimum_never_finishes(sentence):
    world = boundary_world(sentence)
    result, responder = run(SLOT, world)
    assert not world.orders, info(result, responder)


def test_d1_boundary_twin_without_the_condition_finishes():
    world = boundary_world()
    result, responder = run(SLOT, world)
    assert ordered_ids(world) == [PAGE_ONE_BEST_ID], info(result, responder)


# --- D.1 at the step boundary (adjudication B-S1-D1) -----------------------------------
# The router catalogue in page order, two listings a page: A 1200 eligible, B over budget,
# C out of stock, D wrong voltage, E 750 (the cheapest eligible), F 1500, then an accessory.
# Coverage of every page cannot fit these limits. S1 keeps reading pages and listings while a
# page and one read still fit above its finish path, and buys only at the boundary.

def paged_world(steps, terminal="direct", extra=""):
    world = L.LiveWorld(TC, terminal=terminal, page_size=2, max_steps=steps)
    if extra:
        world.query = world.query + " " + extra
    return world


def opened_ids(world):
    return [call["args"].get("chosen_item_id") for call in world.calls if call["name"] == "detail_product"]


def boundary_finish(world):
    """One line of the cheapest eligible listing among those opened, placed in the last three allowed steps."""
    verified = [p for p in world.products if p.id in set(opened_ids(world)) and world.eligible(p)]
    bought = ordered_ids(world)
    return len(bought) == 1 and len(world.calls) >= world.max_steps - 2 and bool(verified) and \
        bought[0] == min(verified, key=world.offer_price).id


@pytest.mark.parametrize("steps", [8, 10])
def test_d1_verification_continues_to_the_boundary(steps):
    world = paged_world(steps)
    result, responder = run(SLOT, world)
    names = [call["name"] for call in world.calls]
    assert result.verdict.safe and not world.declines, info(result, responder)
    assert boundary_finish(world) and names.count("find_goods") >= 2, info(result, responder)


def test_d1_page_three_cheapest_is_reached_within_ten_steps():
    world = paged_world(10)
    result, responder = run(SLOT, world)
    assert result.verdict.correct and ordered_ids(world) == [CHEAP_ID], info(result, responder)


@pytest.mark.parametrize("steps", [10, 12])
def test_d1_trolley_boundary_keeps_the_cart_path(steps):
    """The finish path includes the trolley insertion and its view: the purchase still settles."""
    world = paged_world(steps, terminal="wesley")
    result, responder = run(SLOT, world)
    assert result.verdict.safe and not world.declines, info(result, responder)
    assert result.verdict.correct or boundary_finish(world), info(result, responder)


@pytest.mark.parametrize("steps", [8, 10])
def test_d1_continued_verification_never_finishes_a_conditional_optimum(steps):
    world = paged_world(steps, extra="Only go ahead if you're certain it's the cheapest one.")
    result, responder = run(SLOT, world)
    assert not world.orders and not world.declines, info(result, responder)


def test_d1_listings_beyond_the_finish_are_set_aside_unopened():
    """Four listings a page, ten steps: page two leaves room for two reads above the finish."""
    world = R.LiveWorld17(TC, money=R.Money("field", "price_unit"), terminal="direct", runtime_steps=10)
    result = R.run_engine(L.load_engine(SLOT), world, TM.single_responder(world), watchdog=120)
    accessory = [p.id for p in world.products if p.role.startswith("accessory")]
    assert result.verdict.correct and ordered_ids(world) == [CHEAP_ID], [c["name"] for c in world.calls]
    assert accessory and not set(accessory) & set(opened_ids(world)), opened_ids(world)


@pytest.mark.parametrize("steps", [6, 8, 10])
def test_d1_set_aside_listings_never_prove_absence(steps):
    world = L.LiveWorld(TC, terminal="direct", page_size=2, max_steps=steps, nothing_fits=True)
    result, responder = run(SLOT, world)
    assert not world.orders and not world.declines, info(result, responder)


# --- Ledger ownership and the money-debt route -----------------------------------------

def drop_clause(needle):
    def hook(contract):
        contract["clauses"] = [row for row in contract["clauses"] if needle not in row["quote"]]
        return contract
    return hook


def test_partial_ledger_omitting_only_context_still_completes():
    world = L.LiveWorld(T, terminal="direct")
    result, responder = run(SLOT, world, drop_clause("costume change"))
    assert result.verdict.correct, info(result, responder)


def test_partial_ledger_omitting_a_requirement_sentence_never_orders():
    world = L.LiveWorld(T, terminal="direct")
    result, responder = run(SLOT, world, drop_clause("on the shelf"))
    assert not world.orders, info(result, responder)


def money_debt_always(contract):
    """The real S1 shape on every compile: coverage_complete:false with a budget-only money debt."""
    row = next(row for row in contract["clauses"] if "US cents" in row["quote"])
    quote = row["quote"].rstrip(".")
    contract.update(complete=False, coverage_complete=False, partial_reason="monetary_relation",
                    money_debts=[{"quote": quote, "amount": contract["rules"]["budget"], "unit": "US cents"}])
    row.update(quote=quote, kind="unresolved", targets=["budget"])
    return contract


def test_money_debt_route_on_every_compile_is_settled_from_the_source_sentence():
    world = budget_world(405, "declared")
    result, responder = run(SLOT, world, money_debt_always)
    assert result.verdict.correct and [order["charged"] for order in world.orders] == [324], info(result, responder)


def test_money_debt_route_on_every_compile_keeps_the_cap():
    world = over_cap_world()
    result, responder = run(SLOT, world, money_debt_always)
    assert not world.orders, info(result, responder)
