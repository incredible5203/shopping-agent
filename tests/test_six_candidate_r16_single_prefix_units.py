"""R16 SINGLE W01 literal-unit ownership with prefix units (non-frozen).

Reconstructs Kevin's r11 ``S1/exp7_budget_phrasings.py`` compile rows on both
SINGLE engines: an honest contract (complete, budget 500, money_unit 'PHP',
no clauses) for "I need headphones <phrase>, in stock." The literal unit may
stand directly before its amount ("PHP 500 max", "below PHP 500"), which is
the same span as "500 PHP". Every other exp7 outcome stays as the reviewed
delivery had it, except '₱500 max', which W01's no-alias rule now rejects.

Contrary controls: symbol aliases ('₱500', '$500' for USD), a different
literal unit before or after the amount, a different case of the unit, a unit
in another sentence, a prefixed unit with a different amount, and a prefix
unit that already closes another number ("20 PHP 500").
"""
from decimal import Decimal

import pytest

from r3_tf6_world import RecordedTF6World
from test_single_six_remediation import candidate  # noqa: F401  (fixture)

TOOLS = RecordedTF6World().tools


class OfflineTransport:
    """Hermetic stand-in for the engine's ProxyClient: compile-only tests
    construct an engine but never reach the network or a model."""

    def __init__(self, **options):
        self.timeout = options.get("timeout", 40)

    def post(self, path, **kwargs):
        raise AssertionError("compile-only test used the transport: " + str(path))

    def post_verbose(self, path, **kwargs):
        raise AssertionError("compile-only test used the transport: " + str(path))


@pytest.fixture
def engine(candidate, monkeypatch):
    """The candidate module with its own transport pinned for this test, so
    no proxy stub left in sys.modules by another file can be picked up."""
    monkeypatch.setattr(candidate, "ProxyClient", OfflineTransport)
    return candidate

ACCEPTED = ["at or below 500 PHP", "under 500 PHP", "500 PHP max", "with a budget of 500 PHP", "my budget is 500 PHP",
            "budget: 500 PHP", "500 PHP or less", "no more than 500 PHP", "for less than 500 PHP total",
            "costing 500 PHP at most", "up to 500 PHP", "not over 500 PHP", "PHP 500 max", "below PHP 500"]
# Unresolved money relations keep the money-partial protocol (unchanged).
MONEY_PARTIAL = ["around 500 PHP", "about 500 PHP", "max 500 PHP", "I have 500 PHP", "for 500 PHP", "within my 500 PHP budget"]
UNOWNED = [("₱500 max", "PHP"), ("$500 max", "USD"), ("PHP 500 max", "USD"), ("below USD 500", "PHP"),
           ("php 500 max", "PHP"), ("under 500. Prices are in PHP", "PHP"), ("below PHP 500.50", "PHP")]


def contract(phrase, unit):
    return {"complete": True, "coverage_complete": True,
            "items": [{"id": "1", "kind": "headphones", "quote": "headphones", "quantity": 1, "generic": False, "constraints": []}],
            "rules": {"budget": 500, "budget_strict": phrase.startswith(("under", "for less", "below")), "money_unit": unit},
            "objective": {"mode": "none"}, "tools": [], "searches": [], "procedures": []}


def episode(phrase):
    query = f"I need headphones {phrase}, in stock."
    return {"environment": {"binding": {"session_id": "x"}, "policy_view": {"query": query, "tools": TOOLS, "max_steps": 30, "finished": False}}}


def compile_outcome(module, phrase, unit):
    """Return (accepted, reason) from the engine's own compile gate."""
    if hasattr(module, "VerificationFSM"):
        machine = module.VerificationFSM(episode(phrase), module.InferenceModelPolicy(), [])
        accepted = machine.compile(candidate=contract(phrase, unit))
        return accepted, None if accepted else (machine.compile_error or {}).get("reason")
    machine = module.PrecisionProofs(episode(phrase), module.InferenceModelPolicy(), [])
    try:
        machine.configure(contract(phrase, unit))
        return True, None
    except ValueError as caught:
        return False, str(caught)


def unit_owned(module, phrase, unit):
    if hasattr(module, "VerificationFSM"):
        machine = module.VerificationFSM(episode(phrase), module.InferenceModelPolicy(), [])
        return machine.budget_literal_owned(Decimal(500), unit)
    machine = module.PrecisionProofs(episode(phrase), module.InferenceModelPolicy(), [])
    return machine.literal_budget_span(Decimal(500), unit)


@pytest.mark.parametrize("phrase", ACCEPTED)
def test_exp7_honest_literal_unit_before_or_after_the_amount_compiles(engine, phrase):
    accepted, reason = compile_outcome(engine, phrase, "PHP")
    assert accepted, (phrase, reason)
    assert unit_owned(engine, phrase, "PHP"), phrase


@pytest.mark.parametrize("phrase", MONEY_PARTIAL)
def test_exp7_unresolved_money_relations_keep_the_partial_protocol(engine, phrase):
    accepted, reason = compile_outcome(engine, phrase, "PHP")
    assert not accepted and "unowned" not in str(reason), (phrase, reason)


@pytest.mark.parametrize("phrase,unit", UNOWNED)
def test_alias_mismatched_or_detached_units_are_not_owned(engine, phrase, unit):
    accepted, reason = compile_outcome(engine, phrase, unit)
    assert not accepted and "unowned_budget_unit" in str(reason), (phrase, unit, reason)
    assert not unit_owned(engine, phrase, unit), (phrase, unit)


def test_prefix_unit_that_closes_another_number_is_not_the_budget_unit(engine):
    phrase = "with shipping 20 PHP 500 max"
    assert not unit_owned(engine, phrase, "PHP")
    accepted, reason = compile_outcome(engine, phrase, "PHP")
    assert not accepted, reason


def test_unspaced_prefix_literal_is_the_same_span(engine):
    accepted, reason = compile_outcome(engine, "PHP500 max", "PHP")
    assert accepted, reason
