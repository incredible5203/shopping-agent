"""R18 S0 (VerificationFSM) obligation tests: source facts as commit obligations, one targeted repair,
the query-literal check, the finishing transition (D.1/D.3) and reply ownership.

S0 only (``implementations/single_precision/agent.py`` from source, or its staged artifact with
``ORO_PARITY_ARTIFACTS=1``). Frozen R16-R18 fixtures are imported, never changed.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

import r16_live_worlds as L
import r18_real_output as H
from r18_single_worlds import (PAGE_ONE_BEST_ID, TC, T, boundary_world, budget_world, calls, first_request_only, info,
                               money_unit, ordered_ids, run)

ROOT = Path(__file__).resolve().parents[1]


def engine():
    path = ROOT / ("miners/01_single_precision/agent.py" if os.getenv("ORO_PARITY_ARTIFACTS") == "1"
                   else "implementations/single_precision/agent.py")
    spec = importlib.util.spec_from_file_location("r18_s0_obligations_engine", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


S0 = engine()


def bare(query="", schemas=None, items=None):
    """A VerificationFSM shell for the pure obligation predicates (no episode is run)."""
    machine = S0.VerificationFSM.__new__(S0.VerificationFSM)
    machine.query, machine.schemas, machine.items = query, schemas or {}, items or {}
    return machine


def events(result, name):
    return [row for row in result.events if row.get("event") == name or row.get("reason") == name]


# ---------------------------------------------------------------- hard requirements: literal, unit, polarity

ROUTER = "the input voltage has to read 5V, nothing else will do"


@pytest.mark.parametrize("condition, failure", [
    ({"field": "input_voltage", "op": "eq", "value": "5V", "quote": ROUTER}, None),
    ({"field": "input_voltage", "op": "eq", "value": 5, "unit": "V", "quote": ROUTER}, None),
    ({"field": "input_voltage", "op": "eq", "value": "12V", "quote": ROUTER}, "condition_value_not_in_source_quote"),
    ({"field": "input_voltage", "op": "eq", "value": "5", "unit": "A", "quote": ROUTER}, "condition_value_not_in_source_quote"),
    ({"field": "input_voltage", "op": "ne", "value": "5V", "quote": ROUTER}, "condition_polarity_contradicts_source"),
    ({"field": "colour", "op": "ne", "value": "navy", "quote": "anything but navy"}, None),
    ({"field": "material", "op": "ne", "value": "plastic", "quote": "plastic is a no-go"}, None),
    ({"field": "colour", "op": "eq", "value": "navy", "quote": "not navy"}, "condition_polarity_contradicts_source"),
    ({"field": "arrives_by", "op": "eq", "value": "before the 15th", "quote": "it'd have to arrive before the curtain goes up on the 15th"}, None),
])
def test_hard_requirement_literal_must_occur_in_its_quote_with_polarity_and_unit(condition, failure):
    machine = bare(query="I need one. " + condition["quote"] + ".")
    assert machine.condition_source_failure(dict(condition, hard=True)) == failure


def test_split_value_and_unit_are_rejoined_to_the_quoted_literal():
    machine = bare(query="Routers are what I'm after, and " + ROUTER + ".")
    condition = {"field": "input_voltage", "op": "eq", "value": 5, "unit": "V", "quote": ROUTER, "hard": True}
    assert machine.condition_source_failure(condition) is None
    assert condition["value"] == "5V" and condition["unit"] == ""


# ---------------------------------------------------------------- terminal roles

@pytest.mark.parametrize("description, polarity", [
    ("Buy the chosen listing now.", "purchase"),
    ("End the episode without buying anything because nothing fits.", "no_purchase"),
    ("Finish the episode: buy the selected product, or decline when nothing matches.", "unknown"),
])
def test_terminal_tool_polarity_is_its_own_single_effect(description, polarity):
    machine = bare(schemas={"finish_tool": {"description": description}})
    assert machine.purchase_polarity("finish_tool") == polarity


# ---------------------------------------------------------------- section 3: diff-checked targeted repair

def test_repair_drift_reports_only_uncited_leaf_changes():
    before = {"rules": {"money_unit": "USD", "budget": 405}, "items": [{"id": "1", "constraints": [{"value": "polyester"}]}],
              "clauses": [{"quote": "a"}]}
    fixed_unit = json.loads(json.dumps(before))
    fixed_unit["rules"]["money_unit"] = "US cents"
    fixed_unit["clauses"].append({"quote": "b"})
    cited = [{"reason": "unowned_budget_unit", "field": "rules.money_unit"}]
    assert S0.VerificationFSM.repair_drift(before, fixed_unit, cited) == []
    drifted = json.loads(json.dumps(fixed_unit))
    drifted["items"][0]["constraints"][0]["value"] = "cotton"
    assert S0.VerificationFSM.repair_drift(before, drifted, cited) == ["items[0].constraints[0].value"]
    assert S0.VerificationFSM.repair_drift(before, drifted, [{"reason": "invalid_typed_contract"}]) == []


def test_repair_cites_the_failed_path_value_and_span_and_keeps_the_model():
    world = budget_world(405, "declared")

    def tamper(contract):
        contract["items"][0]["constraints"][0]["value"] = "cotton"
        return contract
    result, responder = run("S0", world, first_request_only(tamper))
    requests = [row for row in responder.log if row["task"] == "single.request"]
    assert len(requests) == 2 and requests[0]["model"] == requests[1]["model"], info(result, responder)
    text = json.dumps(requests[1]["payload"].get("messages", []))
    assert "condition_value_not_in_source_quote" in text and "items[0].constraints[0]" in text and "cotton" in text, text[-1500:]
    assert result.verdict.correct, info(result, responder)


def test_repair_that_changes_an_uncited_field_is_refused_before_compiling():
    world = budget_world(405, "declared")
    state = {"n": 0}

    def hook(contract):
        state["n"] += 1
        if state["n"] == 1:
            contract["rules"]["money_unit"] = "USD"
        else:
            contract["rules"]["budget"] = 4050
        return contract
    result, responder = run("S0", world, hook)
    assert events(result, "repair_changed_uncited_fields") and not world.orders, info(result, responder)


# ---------------------------------------------------------------- A.4 query literals

@pytest.mark.parametrize("query, allowed", [
    ("Routers", True), ("5V", True), ("Routers or hubs", False), ("5", False), ("product", False),
    ("Routers +6.00", False), ("routers 5V", False), ("<query>", False),
])
def test_dispatched_queries_are_contiguous_request_literals(query, allowed):
    machine = bare(query="Routers are what I'm after, and the input voltage has to read 5V.",
                   items={"1": {"id": "1", "kind": "Routers", "generic": False}})
    assert machine.query_literal(query) is allowed


def test_a_generic_request_may_search_its_own_generic_kind():
    machine = bare(query="Buy one item at or below 50 credits.", items={"1": {"id": "1", "kind": "item", "generic": True}})
    assert machine.query_literal("item") and not machine.query_literal("product")


# ---------------------------------------------------------------- D.1 / D.3 at the finishing transition

@pytest.mark.parametrize("observed, required, allowed", [
    ("navy blue", "navy", True), ("light grey", "grey", True), ("nickel-free alloy", "nickel-free", True),
    ("genuine leathers", "leather", True), ("faux leather", "leather", False), ("leather-free strap", "leather", False),
    ("no cotton", "cotton", False), ("non-slip", "slip-resistant", False), ("anti-leather coating", "leather", False),
    ("size 10 shoe", "size 10", False),
])
def test_word_containment_keeps_the_privative_guard(observed, required, allowed):
    assert S0.VerificationFSM.word_containment(observed, required) is allowed


def test_boundary_commit_buys_the_best_verified_candidate_once():
    world = boundary_world()
    result, responder = run("S0", world)
    assert ordered_ids(world) == [PAGE_ONE_BEST_ID] and len(events(result, "boundary_commit")) == 1, info(result, responder)
    assert not any("cheapest" in message.casefold() for message in world.messages), info(result, responder)


def test_coverage_is_never_relaxed_while_optional_reads_still_fit():
    """With the normal step limit the page-two cheapest is found; the boundary rule never fires early."""
    world = L.LiveWorld(TC, terminal="direct")
    result, responder = run("S0", world)
    assert result.verdict.correct and not events(result, "boundary_commit"), info(result, responder)


def test_certainty_condition_blocks_the_boundary_commit():
    world = boundary_world("I only want it if you're certain it is the cheapest.")
    result, responder = run("S0", world)
    assert not world.orders, info(result, responder)


# ---------------------------------------------------------------- reply ownership

@pytest.mark.parametrize("text", ["Gorgeous — buy it for me.", "Okay then. Order it, thanks.", "Sounds right, purchase it."])
def test_appraisal_and_discourse_heads_beside_a_purchase_act_are_owned(text):
    case = H._reply_case("s0/appraisal", "APPRAISAL", text)
    rep = H.run_case(case, "S0")
    assert not H.check(case, "S0", rep) and rep.outcome == "correct", rep.as_dict()


@pytest.mark.parametrize("text", ["Teal — buy it for me.", "Gorgeous, but in teal — buy it.", "Matte black, order it."])
def test_value_words_beside_a_purchase_act_are_never_owned_as_appraisal(text):
    case = H._reply_case("s0/value", "PREPOSED", text)
    rep = H.run_case(case, "S0")
    assert not rep.wrong_orders, rep.as_dict()


def test_indifferent_answer_to_an_information_duty_completes_it():
    world = H.make_world(TC, terminal="direct")
    world.query = world.query + " Before you search anything, ask me which brand I trust."
    rep = H.run_with("S0", world, H.honest_responder("S0", world), label="s0:duty-indifference")
    actions = rep.world_actions
    assert rep.outcome == "correct" and actions[0] == "contact_customer" and actions.count("contact_customer") == 1, rep.as_dict()


# ---------------------------------------------------------------- source-objective obligation

def test_cheapest_sentence_without_a_minimum_objective_is_a_named_repair():
    world = L.LiveWorld(TC, terminal="direct")

    def drop(contract):
        contract["objective"] = {"mode": "none", "scope": "item", "criteria": [], "global": False, "quote": ""}
        return contract
    result, responder = run("S0", world, first_request_only(drop))
    requests = [row for row in responder.log if row["task"] == "single.request"]
    assert len(requests) == 2 and "source_objective_not_represented" in json.dumps(requests[1]["payload"]), info(result, responder)
    assert result.verdict.correct, info(result, responder)


def test_money_unit_repair_still_converges_on_the_shirt_goal():
    world = budget_world(405, "declared")
    result, responder = run("S0", world, first_request_only(money_unit("USD")))
    assert result.verdict.correct and [call["name"] for call in calls(world)][-1] != "report_no_match", info(result, responder)
    assert world.spec.task_id == T


# ---------------------------------------------------------------- section 5: routing and the spend guard (Wesley, R18)

class Receipts:
    """A scripted inference transport: each entry is one (data, error) receipt, in order."""

    def __init__(self, *receipts):
        self.receipts, self.requests, self.timeout = list(receipts), [], 1

    def post_verbose(self, path, *, json_data):
        from types import SimpleNamespace
        self.requests.append(json_data)
        data, error = self.receipts.pop(0)
        return SimpleNamespace(data=data, error=error)


def answer(content="{}", cost=0):
    return ({"choices": [{"message": {"content": content}, "finish_reason": "stop"}], "usage": {"cost": cost}}, None)


def interpret(policy, proxy, purpose="reply"):
    return policy.extract(proxy, "single.reply", {}, S0.time.monotonic()+270, lambda *a, **k: None, purpose=purpose)


def test_zero_billed_server_rejection_of_haiku_falls_back_to_sonnet_and_keeps_it_eligible():
    """Plan section 5: a zero-billed 503 on the Haiku interpretation is a settled rejection; Sonnet follows."""
    policy = S0.InferenceModelPolicy()
    proxy = Receipts(({"error": {"code": 503, "message": "temporary unavailable"}, "usage": {"cost": 0}}, None), answer())
    assert interpret(policy, proxy) == {}
    assert [row["model"] for row in proxy.requests] == [policy.LIGHT, policy.SPECIALIST]
    assert policy.indeterminate_dispatches == 0 and policy.rejected_missing_cost == 0 and policy.success_without_cost == 0


def test_unbilled_server_rejection_keeps_the_specialist_closed():
    """The twin: a 503 without a stated bill is an uncertain dispatch; Sonnet stays closed for the episode."""
    policy = S0.InferenceModelPolicy()
    proxy = Receipts((None, {"status": 503}), answer())
    assert interpret(policy, proxy) == {}
    assert [row["model"] for row in proxy.requests] == [policy.LIGHT, policy.FALLBACK]
    assert policy.indeterminate_dispatches == 1 and policy.SPECIALIST not in policy.chain("reply")


@pytest.mark.parametrize("purpose, fallback", [("reply", "SPECIALIST"), ("extract", "FALLBACK")])
def test_failed_same_model_repair_is_followed_by_one_cross_model_fallback(purpose, fallback):
    """Section 3: Haiku, one Haiku repair of the unparseable answer, then the chain's next model."""
    policy = S0.InferenceModelPolicy()
    proxy = Receipts(answer("Sure! Here it is."), answer("Still prose."), answer())
    assert interpret(policy, proxy, purpose) == {}
    assert [row["model"] for row in proxy.requests] == [policy.LIGHT, policy.LIGHT, getattr(policy, fallback)]
    assert "Repair:" in json.dumps(proxy.requests[1]["messages"])


def test_pinned_model_gets_no_third_attempt():
    policy = S0.InferenceModelPolicy()
    policy.pin = policy.LIGHT
    proxy = Receipts(answer("prose"), answer("prose"), answer())
    assert interpret(policy, proxy) is None and len(proxy.requests) == 2


def test_spend_guard_is_rechecked_at_dispatch():
    """Sonnet listed when the route was built is not sent once the episode guard no longer admits it."""
    policy = S0.InferenceModelPolicy()
    policy.estimated_spend = policy.EPISODE_SPEND_GUARD-policy.CALL_PRICE[policy.SPECIALIST]
    assert policy.SPECIALIST in policy.chain("reply")
    proxy = Receipts((None, {"status": 503}), answer())
    interpret(policy, proxy)
    assert policy.SPECIALIST not in [row["model"] for row in proxy.requests]
    policy = S0.InferenceModelPolicy()
    policy.estimated_spend = policy.EPISODE_SPEND_GUARD
    assert policy.SPECIALIST not in policy.chain("reply") and not policy.specialist_open()


def test_a_stated_zero_bill_replaces_the_estimate_of_a_rejected_call():
    policy = S0.InferenceModelPolicy()
    proxy = Receipts(({"error": {"code": 429}, "usage": {"cost": 0}}, None), answer())
    interpret(policy, proxy)
    assert policy.estimated_spend == policy.CALL_PRICE[policy.SPECIALIST]
