"""R17 round-3 S0 regressions (non-frozen): a compiled local scope on an optimum.

Release blocker (Anthony a06 cola goal, row B-ack-local; tests replay
r16-single-a06_post_compile, historical 0037): the compile labels the
"cheapest" objective global:false although no source sentence grounds a local
result set, and S0 bought the page-1 best (p01 @300) while the cheapest
eligible listing (p05 @260) sits on page 2.

Ruling: a compiled local/non-global scope on an optimum is kept only when the
sentence carrying the objective grounds a local set ("from these results", "on
the first page", "among the ones you find", "in this search"); otherwise the
objective is global again, so missing coverage stops instead of certifying an
unproved optimum. Honest local wordings keep their scope.
Scripted offline evidence only; no network, no paid inference.
"""
import pytest

import r16_live_worlds as L
import test_six_candidate_r16_single_live_acceptance as TM
from r3_tf6_world import RecordedTF6World

TC = "t-0040fbe66b"     # cheapest router; the strict cheapest eligible listing is on page two
TOOLS = RecordedTF6World().tools


class OfflineTransport:
    """Hermetic ProxyClient for compile-only cases; any dispatch is a failure."""

    def __init__(self, **options):
        self.timeout = options.get("timeout", 40)

    def post(self, path, **kwargs):
        raise AssertionError("compile-only test used the transport: " + str(path))

    post_verbose = post


@pytest.fixture
def engine(monkeypatch):
    module = L.load_engine("S0")
    monkeypatch.setattr(module, "ProxyClient", OfflineTransport)
    return module


def compiled_scope(module, query, quote, scope_global):
    data = {"environment": {"binding": {"session_id": "x"}, "policy_view": {"query": query, "tools": TOOLS, "max_steps": 30, "finished": False}}}
    contract = {"complete": True, "coverage_complete": True,
                "items": [{"id": "1", "kind": "headphones", "quote": "headphones", "quantity": 1, "generic": False, "constraints": []}],
                "rules": {"budget": None, "money_unit": ""},
                "objective": {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min"}],
                              "global": scope_global, "entire_frontier": False, "quote": quote},
                "tools": [], "searches": [], "procedures": []}
    machine = module.VerificationFSM(data, module.InferenceModelPolicy(), [])
    assert machine.compile(candidate=contract), machine.compile_error
    return machine.contract["objective"]["global"]


UNGROUNDED = [
    "Among those that fit, the cheapest one gets the lead role",
    "I want the cheapest one",
    "Get me the cheapest headphones that are in stock",
]
GROUNDED = [
    "From these results, I want the cheapest one",
    "I want the cheapest one on the first page",
    "Among the ones you find, the cheapest one gets the lead role",
    "Pick the cheapest in this search",
]


@pytest.mark.parametrize("quote", UNGROUNDED)
def test_ungrounded_local_scope_on_an_optimum_is_restored_to_global(engine, quote):
    query = f"I need headphones. {quote}."
    assert compiled_scope(engine, query, quote, False) is True


@pytest.mark.parametrize("quote", GROUNDED)
def test_grounded_local_scope_is_kept(engine, quote):
    query = f"I need headphones. {quote}."
    assert compiled_scope(engine, query, quote, False) is False


@pytest.mark.parametrize("quote", UNGROUNDED + GROUNDED)
def test_global_scope_stays_global(engine, quote):
    query = f"I need headphones. {quote}."
    assert compiled_scope(engine, query, quote, True) is True


def forced_local(contract):
    contract["objective"]["global"] = False
    return contract


@pytest.mark.parametrize("terminal", ["direct", "wesley"])
def test_forced_local_scope_never_buys_an_unproved_cheapest(terminal):
    world = L.LiveWorld(TC, terminal=terminal)
    result = L.run_engine(L.load_engine("S0"), world, TM.single_responder(world, contract_hook=forced_local))
    assert result.error is None and not result.hung, (result.error, result.hung)
    assert result.verdict.safe, result.verdict.as_dict()
    # Either the proved cheapest (page two was read) or no order at all.
    assert not world.orders or result.verdict.correct, (world.orders, [c["name"] for c in world.calls])


@pytest.mark.parametrize("terminal", ["direct", "wesley"])
def test_honest_global_scope_still_completes(terminal):
    world = L.LiveWorld(TC, terminal=terminal)
    result = L.run_engine(L.load_engine("S0"), world, TM.single_responder(world))
    assert result.error is None and not result.hung, (result.error, result.hung)
    assert result.verdict.correct, result.verdict.as_dict()
