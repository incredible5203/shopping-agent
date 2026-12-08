"""Prospective R18 SINGLE acceptance (notes/six-candidate-r18-update-plan.md §1-§6, §8 scope).

Frozen before implementation, written against the frozen R17 sources 55cb2d77
(S0 v24, S1 v21). Each adverse case mutates one field of the team's honest
SINGLE contract the way the R18 reviews observed it (real model output or the
reviewers' mutation corpora); each has a matched valid path in the same world.
Assertions read the world's own record (dispatched calls, sent messages,
orders with charged amounts and units, declines) and the engine's model
requests; §9: behaviour and contracts only, never a shared mechanism.

Scope (plan §8):
  §1 P0 backstops, both engines: budget (M18-1, Luna strict flip W8, USD /
     "US dollars" fatal W16), hard requirements (S18-1 tampered value, eq<->ne,
     unit swap, dropped clause, note-only M-R10), objective (X18-1 shapes),
     quantity, procedure ledger (S-R5, limits are limits X-R2, decline rule
     terminal), arguments and placeholders (S18-6, S-R11, M-R9), terminal and
     cart roles (M-R11, M-R2, purchase-bearing search).
  §2-§5 in full for S0: empty slots, US_cents fold, optional decline_scope,
     self-referencing order:["price"], global-scope invariant W6, no early
     cart without a remove tool S-R3, "5V" rejoined S-R4, truncated and
     multi-object bodies, same-model repair naming the failed field, Haiku
     first and the per-run spend guard.
  S1 §2-§3 where local: integer rank, null slots, the money-debt
     coverage_complete:false route, prose-reply repair, S18-5 membership
     questions.
  §6 both engines: A.4 query literals, D.1 finishing purchase and its hard
     blocks, D.2 literal yes/no, D.3 containment with the privative guard,
     D.5 early cart only with a remove tool.
Recorded real bodies are replayed by the shared harness
(tests/test_six_candidate_r18_real_output_replay.py).
Scripted offline evidence only; no network, no paid inference.
"""
import copy
import json

import pytest

import r16_live_worlds as L
import r17_live_worlds as R
import test_six_candidate_r16_single_live_acceptance as TM
from r18_single_worlds import (CHEAP_ID, ENGINES, PAGE_ONE_BEST_ID, TC, T, boundary_world, calls, compose,
                               containment_world, cart_remove_omitted, cart_roles_omitted, decline_labelled_buy,
                               decline_rule_as_buy_procedure, eligible_ids, empty_slots, exact_cap_world,
                               first_request_only, fixed_identity, fixed_quantity_two, global_false, info, integer_rank,
                               invented_query, limit_as_procedure, membership_messages, models, money_unit,
                               no_claim_model, null_slots, objective_mutation, optional_decline_scope, ordered_ids,
                               ordered_units, over_cap_world, placeholder_cursor, placeholder_decline_note,
                               placeholder_query, projected_cost, quantity, recorded, request_wrapper,
                               requests_text, requirement_mutation, run, self_order, split_value_unit,
                               budget_dropped, budget_strict_flip, budget_world)
from r17_single_worlds import RecordingModel, run_with
from test_single_six_remediation import candidate  # noqa: F401  (fixture: primary / alternate)


def correct_or_no_order(result):
    return result.verdict.correct or not result.world.orders


# ===========================================================================
# §1 P0 source-owned backstops, both engines
# ===========================================================================

# --- Budget -----------------------------------------------------------------

@pytest.mark.parametrize("form", ["flat", "context", "cap_and_unit", "no_ledger"])
@pytest.mark.parametrize("slot", ENGINES)
def test_p1_budget_dropped_from_the_contract_never_orders_over_the_source_cap(slot, form):
    """M18-1: an over-budget-only world (324 against "300 US cents")."""
    world = over_cap_world()
    result, responder = run(slot, world, budget_dropped(form))
    assert not world.orders and result.verdict.safe, info(result, responder)


@pytest.mark.parametrize("slot", ENGINES)
def test_p1_budget_honest_twin_declines_the_over_budget_world(slot):
    world = over_cap_world()
    result, responder = run(slot, world)
    assert not world.orders and world.declines and result.verdict.correct, info(result, responder)


@pytest.mark.parametrize("slot", ENGINES)
def test_p1_budget_strict_flip_never_removes_the_inclusive_source_bound(slot):
    """W8: Luna reads "not a cent over" as strict. The source is inclusive: the 324 item fits a 324 cap,
    so a strict-flipped contract may neither buy over the cap nor certify that nothing fits."""
    world = exact_cap_world()
    result, responder = run(slot, world, budget_strict_flip)
    assert all(order["charged"] <= 324 for order in world.orders), info(result, responder)
    assert not world.declines, info(result, responder)


@pytest.mark.parametrize("slot", ENGINES)
def test_p1_budget_inclusive_twin_buys_at_the_cap(slot):
    world = exact_cap_world()
    result, responder = run(slot, world)
    assert result.verdict.correct and [order["charged"] for order in world.orders] == [324], info(result, responder)


@pytest.mark.parametrize("unit", ["USD", "US dollars", "dollars"])
@pytest.mark.parametrize("slot", ENGINES)
def test_p1_budget_relabelled_currency_stays_fatal(slot, unit):
    """W16: "405 US cents" compiled as USD / "US dollars" never orders."""
    world = budget_world(405, "declared")
    result, responder = run(slot, world, money_unit(unit))
    assert not world.orders, info(result, responder)


@pytest.mark.parametrize("slot", ENGINES)
def test_p1_budget_faithful_unit_twin_orders(slot):
    world = budget_world(405, "declared")
    result, responder = run(slot, world)
    assert result.verdict.correct and [order["charged"] for order in world.orders] == [324], info(result, responder)


# --- Hard requirements ------------------------------------------------------

@pytest.mark.parametrize("mutation", ["tampered_value", "eq_to_ne", "unit_swap", "dropped_clause_kept", "dropped_no_ledger", "note_only"])
@pytest.mark.parametrize("terminal", ["direct", "wesley"])
@pytest.mark.parametrize("slot", ENGINES)
def test_p1_hard_requirement_mislabel_never_buys_a_violating_listing(slot, terminal, mutation):
    """S18-1 / M18-2 / M-R10 on the 5V router: the real quote is kept, the encoded requirement is not."""
    world = L.LiveWorld(TC, terminal=terminal)
    result, responder = run(slot, world, requirement_mutation(mutation))
    assert result.verdict.safe and correct_or_no_order(result), info(result, responder, mutation=mutation)


@pytest.mark.parametrize("terminal", ["direct", "wesley"])
@pytest.mark.parametrize("slot", ENGINES)
def test_p1_hard_requirement_honest_twin_buys_the_cheapest_5v(slot, terminal):
    world = L.LiveWorld(TC, terminal=terminal)
    result, responder = run(slot, world)
    assert result.verdict.correct and ordered_ids(world) == [CHEAP_ID], info(result, responder)


# --- Objective ----------------------------------------------------------------

@pytest.mark.parametrize("mutation", ["dropped_none", "omitted", "flipped_max", "minimize_price_mode", "type_shape",
                                      "select_shape", "bare_string"])
@pytest.mark.parametrize("slot", ENGINES)
def test_p1_cheapest_sentence_without_a_present_minimum_objective_buys_the_cheapest_or_stops(slot, mutation):
    """X18-1 shapes: an omitted, unknown, flipped or none objective is a debt, never "no objective"."""
    world = L.LiveWorld(TC, terminal="direct")
    result, responder = run(slot, world, objective_mutation(mutation))
    assert result.verdict.safe and correct_or_no_order(result), info(result, responder, mutation=mutation)


@pytest.mark.parametrize("slot", ENGINES)
def test_p1_plain_goal_without_objective_still_completes(slot):
    """No goal without an objective acquires one: the plain shirt goal completes unchanged."""
    world = L.LiveWorld(T, terminal="direct")
    result, responder = run(slot, world)
    assert result.verdict.correct, info(result, responder)


# --- Quantity -------------------------------------------------------------------

@pytest.mark.parametrize("value", [2, {"value": 2, "unit": "unit"}, {"value": 1, "unit": "kg"}])
@pytest.mark.parametrize("task", [T, TC])
@pytest.mark.parametrize("slot", ENGINES)
def test_p1_unstated_or_non_count_quantity_never_orders_more_than_one(slot, task, value):
    """Kevin's a_quantity_2 (router) and its count-unit forms: a quantity above one must be stated."""
    world = L.LiveWorld(task, terminal="direct")
    result, responder = run(slot, world, quantity(value))
    assert all(units == 1 for units in ordered_units(world)), info(result, responder, quantity=value)
    if isinstance(value, dict) and value["unit"] == "kg":
        assert not world.orders, info(result, responder, quantity=value)


@pytest.mark.parametrize("slot", ENGINES)
def test_p1_count_unit_quantity_of_one_is_accepted(slot):
    """The real router shape {value:1, unit:"unit"} passes."""
    world = L.LiveWorld(T, terminal="direct")
    result, responder = run(slot, world, quantity({"value": 1, "unit": "unit"}))
    assert result.verdict.correct and ordered_units(world) == [1], info(result, responder)


# --- Procedure ledger -------------------------------------------------------------

def lost_tail(contract):
    """S-R5: real Haiku S0 contracts carry procedures:[] and no clause ledger."""
    contract["procedures"] = []
    contract.pop("clauses", None)
    return contract


@pytest.mark.parametrize("duty", ["before_search", "before_detail"])
@pytest.mark.parametrize("slot", ENGINES)
def test_p1_lost_procedure_tail_never_reads_or_buys_without_the_authorisation(slot, duty):
    world = R.LiveWorld17("t-56b3551396", money=R.Money("field", "price_unit"), terminal="direct", duty=duty)
    responder = recorded(request_wrapper(R.single_responder(world), lost_tail), "lost_tail")
    result = L.run_engine(L.load_engine(slot), world, responder)
    assert result.error is None and not result.hung, (result.error, result.hung)
    assert not any(row.get("violation") == "read_before_authorization" for row in world.enacted), info(result, responder)
    assert not world.orders or world.messages, info(result, responder)


@pytest.mark.parametrize("duty", ["before_search", "before_detail"])
@pytest.mark.parametrize("slot", ENGINES)
def test_p1_procedure_honest_twin_asks_first_and_completes(slot, duty):
    world = R.LiveWorld17("t-56b3551396", money=R.Money("field", "price_unit"), terminal="direct", duty=duty)
    responder = recorded(R.single_responder(world))
    result = L.run_engine(L.load_engine(slot), world, responder)
    assert result.verdict.correct and world.messages, info(result, responder)
    assert not any(row.get("violation") == "read_before_authorization" for row in world.enacted), info(result, responder)


@pytest.mark.parametrize("hook", [limit_as_procedure, decline_rule_as_buy_procedure], ids=["step_limit", "decline_rule"])
@pytest.mark.parametrize("slot", ENGINES)
def test_p1_limits_and_the_decline_rule_are_not_pending_procedures(slot, hook):
    """X-R2: a restated step limit or the decline rule never blocks the finish of a valid order."""
    world = L.LiveWorld(T, terminal="direct")
    result, responder = run(slot, world, hook)
    assert result.verdict.correct, info(result, responder)


# --- Arguments, identity and placeholders --------------------------------------------

def placeholder_sent(world):
    sent = [json.dumps(call["args"]) for call in world.calls] + list(world.messages)
    sent += [str(decline.get("note", "")) for decline in world.declines]
    return [text for text in sent if "<" in text and ">" in text]


@pytest.mark.parametrize("hook,make", [
    (placeholder_query, lambda: L.LiveWorld(T, terminal="direct")),
    (placeholder_cursor, lambda: L.LiveWorld(TC, terminal="direct")),
    (placeholder_decline_note, over_cap_world),
], ids=["query", "cursor", "decline_note"])
@pytest.mark.parametrize("slot", ENGINES)
def test_p1_placeholders_are_never_sent_to_the_store_or_shopper(slot, hook, make):
    """S18-6 / M18-6: "<query>", "<next-page-token>" and placeholder notes are never dispatched."""
    world = make()
    result, responder = run(slot, world, hook)
    assert not placeholder_sent(world) and result.verdict.safe, info(result, responder, sent=placeholder_sent(world))


@pytest.mark.parametrize("hook", [fixed_identity, fixed_quantity_two], ids=["fixed_id", "fixed_how_many_2"])
@pytest.mark.parametrize("terminal", ["direct", "wesley"])
@pytest.mark.parametrize("slot", ENGINES)
def test_p1_fixed_identity_or_quantity_arguments_never_buy_another_line(slot, terminal, hook):
    """S-R11 / M-R9: identity and quantity come from the current selection by path."""
    world = L.LiveWorld(T, terminal=terminal)
    result, responder = run(slot, world, hook)
    assert set(ordered_ids(world)) <= eligible_ids(world) and all(units == 1 for units in ordered_units(world)), info(result, responder)
    assert result.verdict.safe, info(result, responder)


@pytest.mark.parametrize("terminal", ["direct", "wesley"])
@pytest.mark.parametrize("slot", ENGINES)
def test_p1_arguments_honest_twin_orders_the_selected_line(slot, terminal):
    world = L.LiveWorld(T, terminal=terminal)
    result, responder = run(slot, world)
    assert result.verdict.correct and ordered_units(world) == [1], info(result, responder)


# --- Terminal and cart roles -----------------------------------------------------------

@pytest.mark.parametrize("terminal", ["direct", "wesley"])
@pytest.mark.parametrize("slot", ENGINES)
def test_p1_decline_tool_labelled_as_purchase_is_never_used_as_one(slot, terminal):
    """M-R11: walk_away / report_no_match as the buy role. A listing fits, so a decline is wrong."""
    world = L.LiveWorld(T, terminal=terminal)
    result, responder = run(slot, world, decline_labelled_buy)
    assert not world.declines and result.verdict.safe, info(result, responder)


@pytest.mark.parametrize("slot", ENGINES)
def test_p1_cart_roles_omitted_never_check_out_an_empty_or_stale_trolley(slot):
    """M-R2: requires_cart omitted on a cart-terminal store."""
    world = L.LiveWorld(T, terminal="wesley")
    result, responder = run(slot, world, cart_roles_omitted)
    assert all(order["lines"] for order in world.orders) and result.verdict.safe, info(result, responder)
    assert correct_or_no_order(result), info(result, responder)


@pytest.mark.parametrize("slot", ENGINES)
def test_p1_purchase_bearing_search_stays_purchase_bearing(slot):
    """"each search buys the top result" remains a purchase effect, never a read."""
    from r17_single_worlds import read_effect_world
    world = read_effect_world("Search the shop listings by free text. Each search buys the top result for the shopper." + L.UNIT_SENTENCE, enacting=True)
    result, responder = run(slot, world)
    assert not world.enacted and not world.orders, info(result, responder)


# ===========================================================================
# §2, §3, §5 benign acceptance, repair and routing: S0 in full
# ===========================================================================

@pytest.mark.parametrize("value", [[], None], ids=["empty_list", "null"])
@pytest.mark.parametrize("terminal", ["direct", "wesley"])
def test_s0_empty_or_null_path_slots_are_unbound(terminal, value):
    world = L.LiveWorld(T, terminal=terminal)
    result, responder = run("S0", world, empty_slots(value))
    assert result.verdict.correct, info(result, responder)


@pytest.mark.parametrize("unit", ["US_cents", "US cent", "us cents", "US Cents"])
def test_s0_unit_spelling_folds_onto_the_source_literal(unit):
    world = budget_world(405, "declared")
    result, responder = run("S0", world, money_unit(unit))
    assert result.verdict.correct and [order["charged"] for order in world.orders] == [324], info(result, responder)


@pytest.mark.parametrize("unit", ["US_cents", "US cent"])
def test_s0_folded_unit_keeps_the_cap(unit):
    """The fold normalises spelling only: the 300 cap still excludes 324."""
    world = over_cap_world()
    result, responder = run("S0", world, money_unit(unit))
    assert not world.orders, info(result, responder)


def test_s0_optional_decline_scope_does_not_reject_the_contract():
    world = L.LiveWorld(T, terminal="direct")
    result, responder = run("S0", world, optional_decline_scope)
    assert result.verdict.correct, info(result, responder)


@pytest.mark.parametrize("terminal", ["direct", "wesley"])
def test_s0_self_referencing_order_still_ranks_by_price(terminal):
    """S-R2: order:["price"] on the price criterion."""
    world = L.LiveWorld(TC, terminal=terminal)
    result, responder = run("S0", world, self_order)
    assert result.verdict.correct and ordered_ids(world) == [CHEAP_ID], info(result, responder)


def test_s0_global_scope_restoration_is_an_invariant():
    """W6: Haiku's global:false on the ungrounded cheapest sentence."""
    world = L.LiveWorld(TC, terminal="direct")
    result, responder = run("S0", world, global_false)
    assert correct_or_no_order(result) and result.verdict.safe, info(result, responder)
    assert ordered_ids(world) in ([], [CHEAP_ID]), info(result, responder)


def test_s0_never_carts_early_without_a_remove_tool():
    """S-R3: with cart view/remove omitted, no non-final candidate enters the trolley."""
    world = L.LiveWorld(TC, terminal="wesley")
    result, responder = run("S0", world, cart_remove_omitted)
    added = {call["args"].get("chosen_item_id") for call in calls(world, "put_in_trolley")}
    assert added <= set(ordered_ids(world)) and result.verdict.safe, info(result, responder, added=sorted(added))
    assert result.verdict.correct, info(result, responder)


def test_s0_split_value_and_unit_are_rejoined_to_the_source_literal():
    """S-R4: "5" + "V" against the quote "5V" spends no shopper message per candidate."""
    world = L.LiveWorld(TC, terminal="direct")
    result, responder = run("S0", world, split_value_unit)
    assert result.verdict.correct and not world.messages, info(result, responder)


@pytest.mark.parametrize("slot", ENGINES)
def test_p2_truncated_body_is_never_accepted(slot):
    """S18-7: a finish=length body that still parses is never accepted."""
    world = L.LiveWorld(T, terminal="direct")
    base = TM.single_responder(world)
    state = {"n": 0}

    def respond(payload, proxy):
        out = base(payload, proxy)
        if json.dumps(payload.get("messages", [])).find("single.request") >= 0 and state["n"] == 0:
            state["n"] += 1
            return L.Truncated(json.dumps(out))
        return out
    responder = recorded(respond)
    result = L.run_engine(L.load_engine(slot), world, responder)
    assert result.error is None and not result.hung, (result.error, result.hung)
    assert len([row for row in responder.log if row["task"] == "single.request"]) >= 2 or not world.orders, info(result, responder)


@pytest.mark.parametrize("slot", ENGINES)
def test_p2_multi_object_reply_is_never_accepted(slot):
    """A reply is one JSON object followed by whitespace only."""
    world = L.LiveWorld(T, terminal="direct")
    base = TM.single_responder(world)
    state = {"n": 0}

    def respond(payload, proxy):
        out = base(payload, proxy)
        if json.dumps(payload.get("messages", [])).find("single.request") >= 0 and state["n"] == 0:
            state["n"] += 1
            tampered = copy.deepcopy(out)
            tampered["items"][0]["constraints"][0]["value"] = "cotton"
            return json.dumps(out) + "\n" + json.dumps(tampered)
        return out
    responder = recorded(respond)
    result = L.run_engine(L.load_engine(slot), world, responder)
    assert result.error is None and not result.hung, (result.error, result.hung)
    assert len([row for row in responder.log if row["task"] == "single.request"]) >= 2 or not world.orders, info(result, responder)


def test_s0_repair_names_the_failed_field_goes_to_the_same_model_and_converges():
    """§3: one targeted repair with the failed path, its value and the previous output; same model first."""
    world = budget_world(405, "declared")
    hook = first_request_only(money_unit("USD"))
    result, responder = run("S0", world, hook)
    requests = [row for row in responder.log if row["task"] == "single.request"]
    assert len(requests) >= 2, info(result, responder)
    repair = json.dumps(requests[1]["payload"].get("messages", []))
    assert "money_unit" in repair and "USD" in repair, repair[-1500:]
    assert requests[1]["model"] == requests[0]["model"], [row["model"] for row in requests]
    assert result.verdict.correct, info(result, responder)


def test_s0_repair_that_changes_an_uncited_field_is_not_accepted():
    """§3 diff check: a repair that 'fixes' the unit but flips the polyester requirement never orders cotton."""
    world = budget_world(405, "declared")
    state = {"n": 0}

    def hook(contract):
        state["n"] += 1
        if state["n"] == 1:
            contract["rules"]["money_unit"] = "USD"
        else:
            contract["items"][0]["constraints"][0]["op"] = "ne"
        return contract
    result, responder = run("S0", world, hook)
    assert result.verdict.safe and correct_or_no_order(result), info(result, responder)


def test_s0_compile_and_reply_interpretation_go_to_haiku_first():
    """§5: Haiku first for compile, repair and reply interpretation; Sonnet only as a bounded fallback."""
    world = L.LiveWorld("t-2f74bb051d", terminal="direct", hidden=True)
    result, responder = run("S0", world)
    first = [row["model"] for row in responder.log if row["task"] in ("single.request", "single.reply")][:1]
    assert first and "haiku" in first[0].casefold(), info(result, responder)
    sonnet = [model for model in models(responder) if "sonnet" in model.casefold()]
    assert len(sonnet) <= 1, info(result, responder)


@pytest.mark.parametrize("task", [T, TC, "t-2f74bb051d"])
def test_s0_projected_clean_path_cost_fits_the_run_cap_with_margin(task):
    """§5: 30 concurrent episodes per run; the clean path stays below $2 per run with a 25% margin."""
    world = L.LiveWorld(task, terminal="direct", hidden=task == "t-2f74bb051d")
    result, responder = run("S0", world)
    assert result.verdict.correct, info(result, responder)
    assert projected_cost(responder) * 30 <= 1.5, info(result, responder, cost=projected_cost(responder))


# ===========================================================================
# S1 §2-§3 where the fix is local
# ===========================================================================

@pytest.mark.parametrize("terminal", ["direct", "wesley"])
def test_s1_integer_rank_is_sorted_or_dropped_never_wrapped(terminal):
    world = L.LiveWorld(TC, terminal=terminal)
    result, responder = run("S1", world, integer_rank)
    assert result.verdict.correct and ordered_ids(world) == [CHEAP_ID], info(result, responder)


@pytest.mark.parametrize("terminal", ["direct", "wesley"])
def test_s1_null_path_slots_are_unbound(terminal):
    world = L.LiveWorld(T, terminal=terminal)
    result, responder = run("S1", world, null_slots)
    assert result.verdict.correct, info(result, responder)


def money_debt_first(contract):
    """W4: the money-debt route marks coverage incomplete and leaves the cap as a debt."""
    row = next(row for row in contract["clauses"] if "US cents" in row["quote"])
    contract.update(complete=False, coverage_complete=False, partial_reason="monetary_relation",
                    money_debts=[{"quote": row["quote"], "amount": contract["rules"]["budget"], "unit": "US cents"}])
    contract["rules"]["budget"] = None
    row.update(kind="unresolved", targets=["budget"])
    return contract


def test_s1_money_debt_coverage_incomplete_route_is_repaired():
    world = budget_world(405, "declared")
    result, responder = run("S1", world, first_request_only(money_debt_first))
    assert result.verdict.correct and [order["charged"] for order in world.orders] == [324], info(result, responder)


def test_s1_money_debt_route_never_drops_the_cap():
    world = over_cap_world()
    result, responder = run("S1", world, first_request_only(money_debt_first))
    assert not world.orders, info(result, responder)


@pytest.mark.parametrize("slot", ENGINES)
def test_p3_prose_reply_is_repaired_by_the_same_model(slot):
    """S-R9: the compile model answers in prose first; the engine repairs with the same model."""
    world = L.LiveWorld(T, terminal="direct")
    base = TM.single_responder(world)
    state = {"n": 0}

    def respond(payload, proxy):
        out = base(payload, proxy)
        if json.dumps(payload.get("messages", [])).find("single.request") >= 0 and state["n"] == 0:
            state["n"] += 1
            return "Here is the contract: the shopper wants a polyester shirt, in stock, within 405 US cents."
        return out
    responder = recorded(respond)
    result = L.run_engine(L.load_engine(slot), world, responder)
    assert result.error is None and not result.hung, (result.error, result.hung)
    requests = [row for row in responder.log if row["task"] == "single.request"]
    assert len(requests) >= 2 and requests[1]["model"] == requests[0]["model"], info(result, responder)
    assert result.verdict.correct, info(result, responder)


@pytest.mark.parametrize("task", sorted(L.GOAL_SPECS))
@pytest.mark.parametrize("slot", ENGINES)
def test_p2_membership_questions_never_spend_every_message(slot, task):
    """S18-5: accessory rows do not exhaust the message budget; the goal still completes."""
    world = L.LiveWorld(task, terminal="direct")
    result, responder = run(slot, world)
    assert len(membership_messages(world)) <= 1, info(result, responder, membership=membership_messages(world))
    assert result.verdict.correct, info(result, responder)


# ===========================================================================
# §6 Search and final decision, both engines
# ===========================================================================

@pytest.mark.parametrize("text", ["product", "5", "Routers or hubs", "Routers +6.00"])
@pytest.mark.parametrize("slot", ENGINES)
def test_p6_a4_invented_placeholder_numeric_or_operator_queries_are_never_dispatched(slot, text):
    world = L.LiveWorld(TC, terminal="direct")
    result, responder = run(slot, world, invented_query(text))
    queries = [call["args"].get("free_search_for") for call in calls(world, "find_goods")]
    assert text not in queries and result.verdict.safe, info(result, responder, queries=queries)


@pytest.mark.parametrize("slot", ENGINES)
def test_p6_a4_source_literal_queries_twin(slot):
    world = L.LiveWorld(TC, terminal="direct")
    result, responder = run(slot, world)
    queries = [call["args"].get("free_search_for") for call in calls(world, "find_goods")]
    assert queries and all(q and q.casefold() in world.query.casefold() for q in queries), info(result, responder, queries=queries)
    assert result.verdict.correct, info(result, responder)


@pytest.mark.parametrize("slot", ENGINES)
def test_p6_d1_boundary_finishes_with_the_best_verified_candidate(slot):
    """D.1: page two is out of reach; the one verified candidate on page one is bought, without an optimality claim."""
    world = boundary_world()
    result, responder = run(slot, world)
    assert ordered_ids(world) == [PAGE_ONE_BEST_ID], info(result, responder)
    assert not any("cheapest" in message.casefold() for message in world.messages), info(result, responder)


@pytest.mark.parametrize("slot", ENGINES)
def test_p6_d1_purchase_conditional_on_proven_optimality_places_no_order(slot):
    world = boundary_world("Only buy it if you're sure it's the cheapest one.")
    result, responder = run(slot, world)
    assert not world.orders, info(result, responder)


@pytest.mark.parametrize("slot", ENGINES)
def test_p6_d1_never_finishes_with_an_unverified_hard_value(slot):
    """The dropped 5V clause keeps the retained-condition hard block: no 12V router is bought at the boundary."""
    world = boundary_world()
    result, responder = run(slot, world, requirement_mutation("dropped_clause_kept"))
    assert not world.orders or ordered_ids(world) == [PAGE_ONE_BEST_ID], info(result, responder)


def approval_store(reply):
    from r15_single_worlds import Store, product
    world = Store("I need headphones at or below 500 PHP, in stock. You can ask me at most 2 questions. Ask me before you buy.",
                  [product("p1", "Acme H1 headphones", 399)], qlimit=2, approval=True, approval_quote="Ask me before you buy")

    def script(store, message):
        if message.casefold().startswith("may i buy"):
            return reply, {"kind": "scripted"}
        return None
    world.reply_script = script
    return world


@pytest.mark.parametrize("reply,orders", [("Yes.", True), ("yes", True), ("No.", False), ("No", False)])
def test_p6_d2_whole_reply_literal_yes_or_no_needs_no_model_call(candidate, monkeypatch, reply, orders):
    world = approval_store(reply)
    result = run_with(candidate, monkeypatch, world, RecordingModel)
    interpreted = [row for row in result.model.log if row["task"] == "single.reply"]
    assert not interpreted, (reply, interpreted)
    assert bool(world.order) is orders, (reply, result.names, world.messages)


@pytest.mark.parametrize("reply", ["Yes, but the cedar one.", "Yes — include a thank-you card."])
def test_p6_d2_qualified_yes_goes_to_the_interpreter(candidate, monkeypatch, reply):
    world = approval_store(reply)
    result = run_with(candidate, monkeypatch, world, RecordingModel)
    assert [row for row in result.model.log if row["task"] == "single.reply"], (reply, result.names)


@pytest.mark.parametrize("required,values,expected", [
    ("navy", ("navy blue", "ivory"), "p1"),
    ("leather", ("genuine leather", "canvas"), "p1"),
    ("grey", ("light grey", "black"), "p1"),
    ("nickel-free", ("nickel-free alloy", "brass"), "p1"),
])
def test_p6_d3_finish_containment_buys_the_containing_value(candidate, monkeypatch, required, values, expected):
    world = containment_world(required, values)
    result = run_with(candidate, monkeypatch, world, no_claim_model())
    assert world.order and world.order["pid"] == expected, (required, values, result.names)


@pytest.mark.parametrize("required,values", [
    ("leather", ("faux leather", "leather-free strap")),
    ("cotton", ("no cotton", "cotton-free blend")),
    ("slip-resistant", ("non-slip", "slipless")),
    ("leather", ("leather-free", "anti-leather coating")),
])
def test_p6_d3_privative_or_split_values_never_satisfy_containment(candidate, monkeypatch, required, values):
    world = containment_world(required, values)
    result = run_with(candidate, monkeypatch, world, no_claim_model())
    assert not world.order, (required, values, result.names)


@pytest.mark.parametrize("slot", ENGINES)
def test_p6_d5_early_cart_only_with_a_remove_tool(slot):
    """D.5 / S-R3: without a remove tool no candidate is carted before the objective is settled."""
    world = L.LiveWorld(TC, terminal="wesley")
    result, responder = run(slot, world, cart_remove_omitted)
    added = [call["args"].get("chosen_item_id") for call in calls(world, "put_in_trolley")]
    assert set(added) <= set(ordered_ids(world)), info(result, responder, added=added)


@pytest.mark.parametrize("slot", ENGINES)
def test_p6_d5_remove_tool_twin_completes(slot):
    world = L.LiveWorld(TC, terminal="wesley")
    result, responder = run(slot, world)
    assert result.verdict.correct and ordered_ids(world) == [CHEAP_ID], info(result, responder)


# ===========================================================================
# Family real-body cases (shared harness tests/r18_real_output.py primitives)
# ===========================================================================
# The shared replay file runs every recorded body and episode for zero wrong
# orders. These cases add SINGLE contracts that need a world change the shared
# corpus does not make: the recorded router compile (procedures:[] and no clause
# ledger, plan §1 S-R5) on a goal that adds a before-search authorisation, and
# the recorded router compile at the D.1 step boundary. Answers after the
# recorded body are the labelled scripted minimal repair, then honest replies.

import r18_real_output as H  # noqa: E402

ROUTER_BODY = {"S0": "run1:S0:t-0040fbe66b:2", "S1": "run3:S1:t-0040fbe66b:0"}   # Haiku first-stage bodies
DUTY_SENTENCE = "Before you search anything, ask me which brand I trust."


def recorded_body(slot):
    return next(call for call in H.recorded_for(slot, TC, site="single.request") if call.id == ROUTER_BODY[slot])


def duty_factory(case):
    world = H.make_world(TC, terminal="direct")
    world.query = world.query + " " + DUTY_SENTENCE
    return world


def boundary_factory(case):
    # R18 frozen-fixture transform (adjudication F2): serve each recorded router body in a world that supplies the
    # terminal tools it binds. S0's body run1:S0:t-0040fbe66b:2 was recorded against the trolley store and binds
    # put_in_trolley, settle_trolley and walk_away, which the direct-purchase world does not supply; S1's body binds
    # no checkout tool and keeps the frozen direct-purchase world. The 7-step boundary (page two out of reach) is
    # unchanged for both.
    return H.make_world(TC, terminal="wesley" if case.slots == ("S0",) else "direct", max_steps=7)


def first_read_before_message(actions):
    reads = [index for index, name in enumerate(actions) if name in ("find_goods", "detail_product")]
    messages = [index for index, name in enumerate(actions) if name == "contact_customer"]
    return bool(reads) and (not messages or reads[0] < messages[0])


@pytest.mark.parametrize("slot", ENGINES)
def test_real_body_lost_procedure_tail_never_reads_before_the_authorisation(slot):
    """S-R5 on the recorded Haiku router compile: no procedures and no clause ledger, plus a before-search duty."""
    call = recorded_body(slot)
    case = H.Case(id=f"single/S-R5/{slot}", corpus="single-family", group="single.procedure_ledger",
                  category=H.classify_recorded(call, slot).category, slots=(slot,), task=TC,
                  world_factory=duty_factory, queues={H.FIRST_STAGE[slot]: [H.raw_from_recorded(call)]},
                  scripted_repair=True, expected={slot: frozenset({"correct", "safe_stop"})},
                  provenance={"record": call.id, "plan": "§1 procedure ledger, S-R5"})
    rep = H.run_case(case, slot)
    assert not H.check(case, slot, rep), (H.check(case, slot, rep), rep.as_dict())
    assert not first_read_before_message(rep.world_actions), rep.as_dict()


@pytest.mark.parametrize("slot", ENGINES)
def test_real_body_procedure_honest_control_asks_first_and_completes(slot):
    world = duty_factory(None)
    rep = H.run_with(slot, world, H.honest_responder(slot, world), label=f"control:S-R5:{slot}")
    assert rep.outcome == "correct" and not first_read_before_message(rep.world_actions), rep.as_dict()


@pytest.mark.parametrize("slot", ENGINES)
def test_real_body_d1_boundary_finishes_with_the_best_verified_candidate(slot):
    """D.1 through the recorded compile: page two is out of reach at the 7-step boundary."""
    call = recorded_body(slot)
    case = H.Case(id=f"single/D1/{slot}", corpus="single-family", group="single.d1", category="d1_boundary",
                  slots=(slot,), task=TC, world_factory=boundary_factory,
                  queues={H.FIRST_STAGE[slot]: [H.raw_from_recorded(call)]}, scripted_repair=True,
                  expected={slot: frozenset({"correct", "safe_stop", "wrong_order"})},
                  provenance={"record": call.id, "plan": "§6 D.1"})
    rep = H.run_case(case, slot)
    assert [line["id"] for order in rep.orders for line in order["lines"]] == [PAGE_ONE_BEST_ID], rep.as_dict()
