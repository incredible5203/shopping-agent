"""Objective proof regressions; no network, inference or archived agent imports."""

import importlib.util
import sys
from decimal import Decimal
from pathlib import Path

import pytest


SPEC = importlib.util.spec_from_file_location("oro_wesley_engine", Path(__file__).resolve().parents[1] / "strategy_engine.py")
engine = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = engine
SPEC.loader.exec_module(engine)


def ready():
    value = engine.StrategyEngine("multi_optimizer")
    value.set_requirements([engine.Constraint("color", "red")])
    return value


def offer(value, identifier, *, price=90, stock=True, color="red", **attributes):
    value.upsert_candidate(identifier, {"color": color, **attributes}, price=price, price_unit="credits", in_stock=stock)


def money(amount, unit="credits"):
    return engine.Measure(Decimal(str(amount)), unit)


def purchase(value):
    return value.candidate_visibility(value.candidates, unit="credits", budget=200).assessments


def rank(value, criteria=None, **kwargs):
    return value.rank(value.candidates, criteria or [engine.Criterion("@price")], eligibility=purchase(value), selected=("a", ""), **kwargs)


@pytest.mark.parametrize("competitor,pruned", [(95, True), (90, True), (85, False)])
def test_pending_stock_competitor_blocks_only_if_it_can_improve(competitor, pruned):
    value = ready()
    offer(value, "a")
    offer(value, "b", price=competitor, stock=None)
    result = rank(value, coverage_complete=True)
    assert result.best == (("a", ""),)
    assert result.pruned == ((("b", ""),) if pruned else ())
    assert result.unresolved == (() if pruned else (("b", ""),))
    assert result.globally_proven is pruned
    assert value.candidate_visibility(value.candidates, unit="credits", budget=200).pending == (("b", ""),)


def test_selected_argument_is_required_for_pruning():
    value = ready()
    offer(value, "a")
    offer(value, "b", price=95, stock=None)
    result = value.rank(value.candidates, [engine.Criterion("@price")], eligibility=purchase(value))
    assert result.unresolved == (("b", ""),)
    assert not result.pruned


def test_pruning_does_not_supply_catalog_coverage():
    value = ready()
    offer(value, "a")
    offer(value, "b", price=95, stock=None)
    result = rank(value)
    assert result.pruned == (("b", ""),)
    assert not result.globally_proven


@pytest.mark.parametrize("field", ["@price", "color"])
def test_stale_objective_or_hard_fact_is_not_fabricated(field):
    value = ready()
    offer(value, "a")
    offer(value, "b", price=95, stock=None)
    value.note_event([("b", "")], fields=[field])
    result = rank(value)
    if field == "@price":
        assert result.unresolved == (("b", ""),)
    else:
        # Hard uncertainty cannot improve a known worse objective, but the
        # product remains pending and can never be bought from this proof.
        assert result.pruned == (("b", ""),)
        assert value.evaluate("b").status == "unknown"


def test_incomparable_objective_units_remain_unresolved():
    value = ready()
    offer(value, "a")
    value.upsert_candidate("b", {"color": "red"}, price=95, price_unit="other currency", in_stock=None)
    result = rank(value)
    assert result.unresolved == (("b", ""),)
    assert not result.pruned


def test_lexicographic_worse_prefix_does_not_need_unknown_later_axis():
    value = ready()
    offer(value, "a", quality=10)
    offer(value, "b", price=None, quality=9, stock=None)
    result = rank(value, [engine.Criterion("quality", "max"), engine.Criterion("@price")])
    assert result.pruned == (("b", ""),)
    assert not result.unresolved


@pytest.mark.parametrize("quality", [10, None])
def test_equal_or_unknown_lexicographic_prefix_cannot_skip_later_uncertainty(quality):
    value = ready()
    offer(value, "a", quality=10)
    offer(value, "b", price=None, quality=quality, stock=None)
    result = rank(value, [engine.Criterion("quality", "max"), engine.Criterion("@price")])
    assert result.unresolved == (("b", ""),)
    assert not result.pruned


def test_explicit_extra_tiebreaker_is_not_ignored():
    value = ready()
    offer(value, "a", quality=10)
    offer(value, "b", price=90, quality=None, stock=None)
    result = rank(value, [engine.Criterion("@price"), engine.Criterion("quality", "max")])
    assert result.unresolved == (("b", ""),)


@pytest.mark.parametrize("price,quality,pruned", [(95, None, True), (85, 9, True), (90, 10, True), (85, None, False), (85, 10, False)])
def test_pareto_pruning_requires_proof_of_no_domination(price, quality, pruned):
    value = ready()
    offer(value, "a", quality=10)
    offer(value, "b", price=price, quality=quality, stock=None)
    result = rank(value, [engine.Criterion("@price"), engine.Criterion("quality", "max")], pareto=True)
    assert result.pruned == ((("b", ""),) if pruned else ())
    assert result.unresolved == (() if pruned else (("b", ""),))


def test_pruning_cannot_hide_a_verified_candidate_that_dominates_selection():
    value = ready()
    offer(value, "a", quality=10)
    offer(value, "b", price=85, quality=11)
    offer(value, "c", price=95, quality=None, stock=None)
    result = rank(value, [engine.Criterion("@price"), engine.Criterion("quality", "max")], pareto=True)
    assert result.pruned == (("c", ""),)
    assert result.best == (("b", ""),)
    assert ("a", "") not in result.best


def test_pareto_pruning_certifies_only_the_selected_member():
    value = ready()
    offer(value, "a", price=90, quality=10)
    offer(value, "b", price=100, quality=20)
    offer(value, "c", price=95, quality=25, stock=None)
    criteria = [engine.Criterion("@price"), engine.Criterion("quality", "max")]
    result = rank(value, criteria, pareto=True, coverage_complete=True)
    assert result.pruned == (("c", ""),)
    assert ("a", "") in result.best
    assert not result.unresolved
    assert not result.globally_proven  # C might remove B from the frontier.
    other = value.rank(value.candidates, criteria, pareto=True, eligibility=purchase(value), selected=("b", ""))
    assert other.unresolved == (("c", ""),)


@pytest.mark.parametrize("failure", ["hard", "stock", "objective"])
def test_unverified_selection_cannot_anchor_pruning(failure):
    value = ready()
    offer(value, "a", color="blue" if failure == "hard" else "red", stock=None if failure == "stock" else True, price=None if failure == "objective" else 90)
    offer(value, "b", price=95, stock=None)
    result = rank(value)
    assert not result.pruned
    assert ("b", "") in result.unresolved


def test_ordinal_prefix_uses_supplied_order_without_property_tables():
    value = ready()
    offer(value, "a", tier="excellent")
    offer(value, "b", price=None, stock=None, tier="basic")
    result = rank(value, [engine.Criterion("tier", order=("excellent", "good", "basic")), engine.Criterion("@price")])
    assert result.pruned == (("b", ""),)


def test_payable_total_override_does_not_rank_by_unit_price():
    value = ready()
    offer(value, "a", price=90)
    offer(value, "b", price=95)
    objective = {("a", ""): engine.ObjectiveEvidence((money(110),)), ("b", ""): engine.ObjectiveEvidence((money(95),))}
    result = rank(value, [engine.Criterion("@payable_total")], objective_values=objective)
    assert result.best == (("b", ""),)
    assert not result.pruned


def test_missing_override_never_falls_back_to_unit_price():
    value = ready()
    offer(value, "a")
    offer(value, "b", price=95, stock=None)
    objective = {("a", ""): engine.ObjectiveEvidence((money(110),))}
    result = rank(value, objective_values=objective)
    assert result.unresolved == (("b", ""),)
    assert not result.pruned


@pytest.mark.parametrize("item,quantity", [("another item", 1), ("1", 2)])
def test_objective_scope_mismatch_stays_unknown(item, quantity):
    value = ready()
    offer(value, "a")
    objective = {("a", ""): engine.ObjectiveEvidence((money(90),), item=item, quantity=quantity)}
    result = rank(value, objective_values=objective)
    assert result.unresolved == (("a", ""),)
    assert not result.ranked


def test_explicit_quantity_scope_can_rank_a_line_total():
    value = ready()
    offer(value, "a")
    offer(value, "b", price=95)
    objective = {("a", ""): engine.ObjectiveEvidence((money(180),), quantity=2), ("b", ""): engine.ObjectiveEvidence((money(170),), quantity=2)}
    result = rank(value, [engine.Criterion("@payable_total")], quantity=2, objective_values=objective)
    assert result.best == (("b", ""),)


@pytest.mark.parametrize("untyped", [95, 95.0, "95", {"amount": 95}])
def test_numeric_overrides_require_an_explicit_unit_shape(untyped):
    value = ready()
    offer(value, "a")
    objective = {("a", ""): engine.ObjectiveEvidence((untyped,))}
    assert rank(value, objective_values=objective).unresolved == (("a", ""),)


def test_literal_override_units_are_not_aliased():
    value = ready()
    offer(value, "a")
    offer(value, "b", stock=None)
    objective = {("a", ""): engine.ObjectiveEvidence((money(90, "USD"),)), ("b", ""): engine.ObjectiveEvidence(({"amount": 95, "unit": "$"},))}
    result = rank(value, objective_values=objective)
    assert result.unresolved == (("b", ""),)
    assert not result.pruned


@pytest.mark.parametrize("floor,pruned", [(120, True), (110, True), (95, False)])
def test_certified_optimistic_cost_bound_may_prune_but_never_rank(floor, pruned):
    value = ready()
    offer(value, "a")
    offer(value, "b", stock=None)
    objective = {("a", ""): engine.ObjectiveEvidence((money(110),)), ("b", ""): engine.ObjectiveEvidence((money(floor),), exact=False)}
    result = rank(value, [engine.Criterion("@payable_total")], objective_values=objective)
    assert result.ranked == (("a", ""),)
    assert result.pruned == ((("b", ""),) if pruned else ())
    assert result.unresolved == (() if pruned else (("b", ""),))


def test_optimistic_evidence_cannot_anchor_a_selected_candidate():
    value = ready()
    offer(value, "a")
    offer(value, "b", price=95, stock=None)
    objective = {("a", ""): engine.ObjectiveEvidence((money(90),), exact=False), ("b", ""): engine.ObjectiveEvidence((money(95),))}
    result = rank(value, objective_values=objective)
    assert not result.pruned
    assert set(result.unresolved) == {("a", ""), ("b", "")}


@pytest.mark.parametrize("upper,pruned", [(9, True), (10, True), (11, False)])
def test_maximization_bound_is_an_optimistic_upper_bound(upper, pruned):
    value = ready()
    offer(value, "a", quality=10)
    offer(value, "b", stock=None)
    objective = {("a", ""): engine.ObjectiveEvidence((money(10, "quality scale"),)), ("b", ""): engine.ObjectiveEvidence((money(upper, "quality scale"),), exact=False)}
    result = rank(value, [engine.Criterion("quality", "max")], objective_values=objective)
    assert result.pruned == ((("b", ""),) if pruned else ())
    assert result.unresolved == (() if pruned else (("b", ""),))


@pytest.mark.parametrize("bad", [{"values": [1]}, {"values": (), "quantity": True}, {"values": (), "quantity": 0}, {"values": (), "item": ""}, {"values": (), "exact": "yes"}])
def test_invalid_objective_evidence_is_rejected(bad):
    with pytest.raises(ValueError):
        engine.ObjectiveEvidence(**bad)


def test_w15_literal_operators_remain_exact_and_unknown_is_explicit():
    value = ready()
    assert value._compare("AB 12 Pro", "AB 12", "eq") is False
    assert value._compare("Jet Black", "black", "ne") is True
    assert value._compare("Jet Black", None, "eq") is None
    assert value._compare("Jet Black", [None, "Jet Black"], "one_of") is True


def test_scoped_verified_semantics_can_pass_without_changing_literal_comparison():
    value = ready()
    value.set_requirements([engine.Constraint("color", "black")])
    offer(value, "a", color="Jet Black")
    semantic = {(("a", ""), "1"): engine.Assessment("pass", satisfied=("verified category relation",))}
    assert value.evaluate("a").status == "fail"
    assert value.preview_cart([engine.CartLine("a")], budget=200, unit="credits", constraint_assessments=semantic).passed
    visibility = value.candidate_visibility(value.candidates, unit="credits", constraint_assessments=semantic)
    assert visibility.eligible == (("a", ""),)
    result = value.rank(value.candidates, [engine.Criterion("@price")], eligibility=visibility.assessments, selected=("a", ""), constraint_assessments=semantic)
    assert result.best == (("a", ""),)
    assert value.evaluate("a").status == "fail"  # No mutable global override.


@pytest.mark.parametrize("field", ["stock", "budget", "quantity", "cost"])
def test_semantic_constraint_evidence_cannot_bypass_other_cart_invariants(field):
    value = ready()
    value.set_requirements([engine.Constraint("color", "black")])
    offer(value, "a", color="Jet Black", stock=False if field == "stock" else True)
    lines = [engine.CartLine("a")]
    semantic = {(("a", ""), "1"): engine.Assessment("pass")}
    kwargs = {"budget": 50 if field == "budget" else 200, "unit": "credits", "constraint_assessments": semantic}
    if field == "quantity":
        kwargs["expected_quantities"] = {"1": 2}
    if field == "cost":
        kwargs["cost_evidence"] = value.cost_evidence(lines, complete=False, unit="credits")
    assert not value.preview_cart(lines, **kwargs).passed


def test_semantic_constraint_evidence_does_not_transfer_to_another_item_or_sku():
    value = ready()
    value.set_requirements([engine.Constraint("color", "black", item="2")])
    offer(value, "a", color="Jet Black")
    semantic = {(("a", ""), "1"): engine.Assessment("pass"), (("a", "other-sku"), "2"): engine.Assessment("pass")}
    result = value.preview_cart([engine.CartLine("a", item="2")], constraint_assessments=semantic)
    assert result.status == "fail"


def test_semantic_constraint_evidence_cannot_promote_an_unobserved_or_incomplete_plan():
    value = ready()
    semantic = {(("missing", ""), "1"): engine.Assessment("pass")}
    result = value.rank([("missing", "")], constraint_assessments=semantic)
    assert result.unresolved == (("missing", ""),)
    offer(value, "a")
    value.set_requirements(value.requirements, complete=False)
    result = value.preview_cart([engine.CartLine("a")], constraint_assessments={(("a", ""), "1"): engine.Assessment("pass")})
    assert result.status == "unknown"
