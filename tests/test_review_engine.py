"""Review counterexamples for ranking, literal money and outcome-scoped duties."""

import importlib.util
import sys
from decimal import Decimal
from pathlib import Path

import pytest


SPEC = importlib.util.spec_from_file_location("oro_review_engine", Path(__file__).resolve().parents[1] / "strategy_engine.py")
engine = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = engine
SPEC.loader.exec_module(engine)


def ready(**kwargs):
    value = engine.StrategyEngine("multi_optimizer", **kwargs)
    value.set_requirements([])
    return value


def offer(value, identifier, *, price=10, stock=True, **attributes):
    return value.upsert_candidate(identifier, attributes, price=price, price_unit="USD", in_stock=stock)


@pytest.mark.parametrize("text,amount,unit", [
    ("$19.99", "19.99", "$"),
    ("USD 5", "5", "usd"),
    ("USD -5", "-5", "usd"),
    ("19.99 $", "19.99", "$"),
    ("5 USD", "5", "usd"),
    ("-.5", "-0.5", ""),
])
def test_money_prefix_and_suffix_preserve_literal_units(text, amount, unit):
    assert engine.measure(text) == engine.Measure(Decimal(amount), unit)


def test_prefix_parsing_does_not_invent_a_currency_relation():
    assert engine.measure("$19.99", "USD") is None
    assert engine.measure("USD 19.99", "$") is None
    assert engine.measure("USD 19.99", "USD") == engine.Measure(Decimal("19.99"), "usd")


def test_grouping_requires_an_explicit_format_and_valid_groups():
    assert engine.measure("1,299.00") is None
    assert engine.measure("$1,299.00") is None
    supplied = {"decimal_separator": ".", "group_separator": ","}
    assert engine.parse_amount("$1,299.00", number_format=supplied) == engine.Measure(Decimal("1299.00"), "$")
    assert engine.parse_amount("$12,99.00", number_format=supplied) is None
    assert engine.parse_amount("$1,299.00", "USD", supplied) is None


def test_explicit_decimal_comma_is_not_an_assumed_locale():
    assert engine.measure("1.299,50 EUR") is None
    supplied = {"decimal_separator": ",", "group_separator": "."}
    assert engine.parse_amount("1.299,50 EUR", number_format=supplied) == engine.Measure(Decimal("1299.50"), "eur")
    assert engine.parse_amount({"amount": "1.299,50", "unit": "EUR"}, number_format=supplied) == engine.Measure(Decimal("1299.50"), "eur")


@pytest.mark.parametrize("number_format", [[], {"decimal_separator": ".", "group_separator": "."}, {"decimal_separator": "x"}, {"group_separator": "0"}, {"locale": "guess"}])
def test_invalid_or_unrecognized_formats_remain_unknown(number_format):
    assert engine.parse_amount("1,299.00", number_format=number_format) is None


@pytest.mark.parametrize("bad", [True, False, None, float("nan"), float("inf"), "Infinity", "NaN"])
def test_money_parser_keeps_invalid_scalars_unknown(bad):
    assert engine.measure(bad) is None


def test_literal_property_equality_is_not_replaced_by_substring_matching():
    value = ready()
    offer(value, "a", color="Jet Black")
    value.set_requirements([engine.Constraint("color", "black")])
    assert value.evaluate("a").status == "fail"
    value.set_requirements([engine.Constraint("color", "black", op="ne")])
    assert value.evaluate("a").passed


def test_known_sold_out_offer_cannot_block_a_buyable_optimum():
    value = ready()
    offer(value, "cheap-sold-out", price=1, stock=False)
    offer(value, "buyable", price=2)
    view = value.candidate_visibility(value.candidates, unit="USD", budget=100)
    ranked = value.rank(value.candidates, [engine.Criterion("@price")], eligibility=view.assessments, coverage_complete=True)
    assert ranked.best == (("buyable", ""),)
    assert ranked.rejected == (("cheap-sold-out", ""),)
    assert ranked.globally_proven


def test_over_budget_objective_leader_cannot_block_the_feasible_choice():
    value = ready()
    offer(value, "strong", price=10, strength=10)
    offer(value, "within-budget", price=4, strength=5)
    view = value.candidate_visibility(value.candidates, unit="USD", budget=5)
    ranked = value.rank(value.candidates, [engine.Criterion("strength", "max")], eligibility=view.assessments)
    assert ranked.best == (("within-budget", ""),)
    assert ranked.rejected == (("strong", ""),)


def test_unknown_purchase_evidence_still_prevents_an_optimality_proof():
    value = ready()
    offer(value, "unknown-stock", price=1, stock=None)
    offer(value, "buyable", price=2)
    view = value.candidate_visibility(value.candidates, unit="USD")
    ranked = value.rank(value.candidates, [engine.Criterion("@price")], eligibility=view.assessments, coverage_complete=True)
    assert ranked.best == (("buyable", ""),)
    assert ranked.unresolved == (("unknown-stock", ""),)
    assert not ranked.globally_proven


def test_missing_purchase_assessment_is_not_silently_discarded():
    value = ready()
    offer(value, "a", price=1)
    offer(value, "b", price=2)
    ranked = value.rank(value.candidates, [engine.Criterion("@price")], eligibility={("b", ""): engine.Assessment("pass")}, coverage_complete=True)
    assert ranked.unresolved == (("a", ""),)
    assert not ranked.globally_proven


def test_external_purchase_assessment_cannot_override_a_hard_failure():
    value = ready()
    value.set_requirements([engine.Constraint("material", "cotton")])
    offer(value, "wrong", price=1, material="polyester")
    ranked = value.rank(value.candidates, [engine.Criterion("@price")], eligibility={("wrong", ""): engine.Assessment("pass")})
    assert not ranked.ranked
    assert ranked.rejected == (("wrong", ""),)


def test_all_lexicographic_optima_are_exposed_without_changing_order():
    value = ready()
    offer(value, "z", price=2, quality=10)
    offer(value, "a", price=2, quality=10)
    offer(value, "inferior", price=1, quality=5)
    ranked = value.rank(value.candidates, [engine.Criterion("quality", "max"), engine.Criterion("@price")])
    assert ranked.ranked == (("a", ""), ("z", ""), ("inferior", ""))
    assert ranked.best == (("a", ""), ("z", ""))


def test_unit_conversion_can_establish_an_objective_tie_only_when_supplied():
    value = ready(unit_scales={"m": ("length from input", 100), "cm": ("length from input", 1)})
    offer(value, "a", length="1 m")
    offer(value, "b", length="100 cm")
    assert value.rank(value.candidates, [engine.Criterion("length")]).best == (("a", ""), ("b", ""))


def test_pareto_best_retains_real_tradeoffs_and_removes_dominated():
    value = ready()
    offer(value, "cheap", price=1, quality=1)
    offer(value, "strong", price=2, quality=2)
    offer(value, "dominated", price=3, quality=1)
    ranked = value.rank(value.candidates, [engine.Criterion("@price"), engine.Criterion("quality", "max")], pareto=True)
    assert set(ranked.best) == {("cheap", ""), ("strong", "")}
    assert ranked.best == ranked.ranked


def test_no_criteria_does_not_create_an_identifier_based_optimum():
    value = ready()
    offer(value, "z")
    offer(value, "a")
    assert value.rank(value.candidates).best == (("a", ""), ("z", ""))


def test_buy_only_approval_does_not_block_decline_but_still_blocks_buy():
    value = ready()
    value.set_procedures([engine.Procedure("approve", questions=1, applies_to="buy")])
    finish = engine.Procedure("finish", required=False, terminal=True)
    assert value.schedule(finish, steps_left=1, questions_left=0, outcome="decline").allowed
    assert not value.schedule(finish, steps_left=10, questions_left=10, outcome="buy").allowed
    assert not value.schedule(finish, steps_left=10, questions_left=10).allowed


def test_shared_and_decline_duties_remain_mandatory_for_decline():
    value = ready()
    value.set_procedures([engine.Procedure("disclose"), engine.Procedure("decline-reason", applies_to="decline")])
    finish = engine.Procedure("finish", required=False, terminal=True)
    assert not value.schedule(finish, steps_left=10, outcome="decline").allowed
    value.complete_procedure("disclose", success=True, evidence="observed disclosure")
    assert value.schedule(finish, steps_left=1, outcome="buy").allowed
    assert not value.schedule(finish, steps_left=10, outcome="decline").allowed
    value.complete_procedure("decline-reason", success=True, evidence="observed reason")
    assert value.schedule(finish, steps_left=1, outcome="decline").allowed


def test_question_and_step_reserves_use_the_selected_outcome():
    value = ready()
    value.set_procedures([engine.Procedure("approval", questions=2, steps=3, applies_to="buy"), engine.Procedure("reason", questions=1, applies_to="decline")])
    read = engine.Procedure("inspect", required=False)
    buy = value.schedule(read, steps_left=3, questions_left=1, outcome="buy")
    decline = value.schedule(read, steps_left=3, questions_left=1, outcome="decline")
    assert not buy.allowed
    assert decline.allowed
    assert decline.reserved_steps == 2


@pytest.mark.parametrize("dependent,dependency", [("buy", "decline"), ("decline", "buy"), ("both", "buy"), ("both", "decline")])
def test_cross_outcome_dependencies_are_rejected(dependent, dependency):
    value = ready()
    with pytest.raises(ValueError, match="dependency is unavailable"):
        value.set_procedures([engine.Procedure("first", applies_to=dependency), engine.Procedure("next", depends_on=("first",), applies_to=dependent)])


def test_branch_specific_duty_can_depend_on_a_shared_duty():
    value = ready()
    value.set_procedures([engine.Procedure("shared"), engine.Procedure("buy-duty", depends_on=("shared",), applies_to="buy")])
    assert not value.schedule("buy-duty", steps_left=10, outcome="buy").allowed
    value.complete_procedure("shared", success=True, evidence="actual response")
    assert value.schedule("buy-duty", steps_left=2, outcome="buy").allowed
    assert not value.schedule("buy-duty", steps_left=10, outcome="decline").allowed


def test_default_procedure_applicability_preserves_existing_obligations():
    value = ready()
    value.set_procedures([engine.Procedure("old-duty")])
    finish = engine.Procedure("finish", required=False, terminal=True)
    assert not value.schedule(finish, steps_left=10, outcome="decline").allowed
    value.complete_procedure("old-duty", success=True, evidence="actual response")
    assert value.schedule(finish, steps_left=1, outcome="decline").allowed


@pytest.mark.parametrize("scope", [None, [], True, "sample"])
def test_invalid_procedure_applicability_is_rejected(scope):
    with pytest.raises(ValueError, match="applicability"):
        engine.Procedure("duty", applies_to=scope)


@pytest.mark.parametrize("outcome", [[], True, "sample"])
def test_invalid_scheduler_outcomes_are_refused(outcome):
    value = ready()
    assert not value.schedule(engine.Procedure("inspect", required=False), steps_left=10, outcome=outcome).allowed


def test_different_quotes_can_share_a_requirement_revision_and_invalidate_locally():
    value = ready()
    offer(value, "a")
    offer(value, "b")
    a, b = [engine.CartLine("a")], [engine.CartLine("b")]
    quote_a = value.cost_evidence(a, unit="USD", final_total=11)
    quote_b = value.cost_evidence(b, unit="USD", final_total=12)
    assert value.preview_cart(a, budget=20, unit="USD", cost_evidence=quote_a).passed
    assert value.preview_cart(b, budget=20, unit="USD", cost_evidence=quote_b).passed
    offer(value, "b", price=13)
    assert value.preview_cart(a, budget=20, unit="USD", cost_evidence=quote_a).passed
    assert value.preview_cart(b, budget=20, unit="USD", cost_evidence=quote_b).status == "unknown"
