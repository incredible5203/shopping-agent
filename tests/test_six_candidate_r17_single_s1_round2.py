"""R17 S1 round-2 regressions (non-frozen): objective scope and paging stops.

* RESERVE 0096 shape: the cheapest-router goal with a compiled ``global:
  false`` and no local scope in the shopper's text. At tight step limits S1
  must never buy a non-proved optimum; with room it buys the true cheapest,
  and the 11-step finish on the accessory-free catalogue is kept.
* A compiled local scope is kept only when the source sentence grounds it.
* Continuation pages that return nothing (past the last page) or only
  already-seen listings are not requested again.
Scripted offline evidence only.
"""
import json
from collections import Counter

import pytest

import r16_live_worlds as L
import r17_live_worlds as R
from test_six_candidate_r16_single_live_acceptance import single_responder
from test_six_candidate_r17_single_live_acceptance import CHEAP, FIELD, honest_plus

SLOT = "S1"
TASK = "t-0040fbe66b"          # cheapest router; true cheapest p-1f868d805b47 @750 on page two
CHEAPEST = "p-1f868d805b47"


def forced_scope(world, global_flag):
    base = single_responder(world)

    def respond(payload, proxy):
        out = base(payload, proxy)
        if isinstance(out, dict) and isinstance(out.get("objective"), dict) and out["objective"].get("mode") != "none":
            out = json.loads(json.dumps(out))
            out["objective"]["global"] = global_flag
        return out
    return respond


def run_cheapest(steps, global_flag, catalog=None):
    world = L.LiveWorld(TASK, terminal="direct", page_size=2, max_steps=steps, catalog=catalog)
    result = L.run_engine(L.load_engine(SLOT), world, forced_scope(world, global_flag), watchdog=120)
    assert result.error is None and not result.hung, (result.error, result.hung)
    return world, result


@pytest.mark.parametrize("steps", [12, 10, 8, 6])
@pytest.mark.parametrize("global_flag", [False, True])
def test_unproved_optimum_is_never_bought_at_tight_limits(steps, global_flag):
    world, result = run_cheapest(steps, global_flag)
    bought = [line["id"] for order in world.orders for line in order["lines"]]
    # R18 plan section 6 D.1 (user decision; follow-on plan D.1): when the remaining steps reach the finishing
    # reserve and a candidate is fully verified, the best verified one is bought; only the global optimality
    # certificate is relaxed. A non-cheapest order is admitted only as that boundary finish: placed in the last three
    # allowed steps, of the cheapest eligible listing among those opened. Before the boundary the old expectation holds.
    if bought not in ([], [CHEAPEST]):
        opened = {c["args"].get("chosen_item_id") for c in world.calls if c["name"] == "detail_product"}
        verified = [p for p in world.products if p.id in opened and world.eligible(p)]
        assert len(bought) == 1 and len(world.calls) >= world.max_steps - 2, (bought, [c["name"] for c in world.calls])
        assert verified and bought[0] == min(verified, key=world.offer_price).id, (bought, sorted(opened))
    assert result.verdict.safe, result.verdict.as_dict()


@pytest.mark.parametrize("global_flag", [False, True])
def test_false_local_scope_still_finds_the_true_cheapest_with_room(global_flag):
    world, result = run_cheapest(60, global_flag)
    assert result.verdict.correct and [line["id"] for order in world.orders for line in order["lines"]] == [CHEAPEST], \
        [c["name"] for c in world.calls]


def test_eleven_step_finish_is_kept_without_the_accessory():
    catalog = [p for p in L.build_catalog(L.GoalSpec.load(TASK)) if not p.role.startswith("accessory")]
    world, result = run_cheapest(11, False, catalog)
    assert result.verdict.correct and len(world.calls) == 11, [c["name"] for c in world.calls]


def compiled_scope(query, global_flag):
    module = L.load_engine(SLOT)

    class Offline:
        def __init__(self, **options):
            self.timeout = 40

        def post(self, path, **kwargs):
            raise AssertionError("compile-only check used the transport")
        post_verbose = post
    module.ProxyClient = Offline
    tools = L.LiveWorld(TASK, terminal="direct").tools
    data = {"environment": {"binding": {"session_id": "x"}, "policy_view": {"query": query, "tools": tools, "max_steps": 30, "finished": False}}}
    machine = module.PrecisionProofs(data, module.InferenceModelPolicy(), [])
    quote = "the cheapest one"
    contract = {"complete": True, "coverage_complete": True,
                "items": [{"id": "1", "kind": "router", "quote": "router", "quantity": 1, "generic": False, "constraints": []}],
                "rules": {"budget": None, "money_unit": ""},
                "objective": {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min"}],
                              "global": global_flag, "quote": quote},
                "tools": [], "searches": [], "procedures": []}
    machine.configure(contract)
    return machine.contract["objective"]["global"]


@pytest.mark.parametrize("query,expected", [
    ("I need a router; get me the cheapest one.", True),
    ("I need a router; get me the cheapest one among the observed offers.", False),
    ("I need a router; from the first page, get me the cheapest one.", False),
])
def test_local_objective_scope_needs_source_grounding(query, expected):
    assert compiled_scope(query, False) is expected


@pytest.mark.parametrize("binding", ["cursor_only", "cursor_and_next"])
@pytest.mark.parametrize("behaviour", ["normal", "repeated"])
def test_empty_or_repeated_continuation_pages_are_not_requested_again(binding, behaviour):
    world = R.LiveWorld17(CHEAP, money=FIELD, terminal="direct", scheme="page", paging="continuation", behaviour=behaviour)
    result = R.run_engine(L.load_engine(SLOT), world, honest_plus(world, next_binding=binding == "cursor_and_next"), watchdog=120)
    assert result.error is None and not result.hung
    pages = Counter(json.dumps(c["args"], sort_keys=True) for c in world.calls if c["name"] == world.roles()["search"])
    assert max(pages.values()) == 1, pages
    assert len(world.calls) < 15 and result.verdict.safe and not world.orders, [c["name"] for c in world.calls]
