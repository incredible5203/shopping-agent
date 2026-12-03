"""Offline invariants and counterexamples; no proxy, model or winner imports."""

import importlib.util
import sys
from decimal import Decimal
from pathlib import Path

import pytest


SPEC = importlib.util.spec_from_file_location("private_oro_strategy_engine", Path(__file__).resolve().parents[1] / "strategy_engine.py")
engine = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = engine
SPEC.loader.exec_module(engine)

C = engine.Constraint
Line = engine.CartLine
Duty = engine.Procedure
Criterion = engine.Criterion


def ready(name="mixed_adaptive", **kwargs):
    value = engine.StrategyEngine(name, **kwargs)
    value.set_requirements([])
    return value


def observe(value, identifier="a", attrs=None, **kwargs):
    return value.upsert_candidate(identifier, attrs or {}, **kwargs)


def test_missing_plan_is_unknown_but_explicit_empty_plan_is_distinct():
    value = engine.StrategyEngine()
    observe(value)
    assert value.evaluate("a").status == "unknown"
    value.set_requirements([], complete=True)
    assert value.evaluate("a").passed
    value.set_requirements([], complete=False)
    assert value.evaluate("a").status == "unknown"


def test_specific_property_conflicts_cannot_be_cancelled_by_other_fields():
    value = ready()
    value.set_requirements([C("body color", "blue")])
    observe(value, attrs={"body_color": "black", "handle color": "blue", "description": "blue model"})
    assert value.evaluate("a").status == "fail"
    value.set_requirements([C("colour", "blue")])
    assert value.evaluate("a").status == "unknown"  # No fixed attribute alias table.


def test_conflicting_normalized_field_spellings_are_unknown():
    value = ready()
    value.set_requirements([C("Handle Color", "blue")])
    observe(value, attrs={"handle_color": "blue", "handleColor": "black"})
    assert value.evaluate("a").status == "unknown"


def test_individual_skus_never_borrow_each_others_options():
    value = ready()
    value.set_requirements([C("size", "large"), C("color", "red")])
    observe(value, attrs={"size": "small", "color": "red"}, sku="red-small")
    observe(value, attrs={"size": "large", "color": "blue"}, sku="blue-large")
    assert value.evaluate("a", sku="red-small").status == "fail"
    assert value.evaluate("a", sku="blue-large").status == "fail"
    assert value.evaluate("a", sku="unseen").status == "unknown"


@pytest.mark.parametrize("actual,expected,status", [(None, "red", "unknown"), (["red", "blue"], "red", "unknown"), ("red", None, "unknown"), (True, 1, "fail"), (False, False, "pass"), ("navy blue", "blue", "fail")])
def test_equality_requires_an_unambiguous_typed_value(actual, expected, status):
    value = ready()
    value.set_requirements([C("field from this task", expected)])
    observe(value, attrs={"field from this task": actual})
    assert value.evaluate("a").status == status


def test_explicit_alternatives_and_numeric_bounds_are_conjunctive():
    value = ready()
    value.set_requirements([C("finish", ["matte", "satin"], op="one_of"), C("capacity", "16 GB", op="ge"), C("weight", "2 kg", op="lt")])
    observe(value, attrs={"finish": "satin", "capacity": "32 GB", "weight": "1.8 kg"})
    assert value.evaluate("a").passed
    observe(value, attrs={"finish": "glossy", "capacity": "32 GB", "weight": "1.8 kg"})
    assert value.evaluate("a").status == "fail"


def test_units_are_not_converted_without_runtime_supplied_scale():
    value = ready()
    value.set_requirements([C("width", "100 cm", op="ge")])
    observe(value, attrs={"width": "1 m"})
    assert value.evaluate("a").status == "unknown"
    supplied = ready(unit_scales={"m": ("length provided by task", 100), "cm": ("length provided by task", 1)})
    supplied.set_requirements(value.requirements)
    observe(supplied, attrs={"width": "1 m"})
    assert supplied.evaluate("a").passed


def test_unitless_numbers_do_not_prove_a_stated_unit():
    value = ready()
    value.set_requirements([C("length", 5, unit="meters")])
    observe(value, attrs={"length": 5})
    assert value.evaluate("a").status == "unknown"
    observe(value, attrs={"length": 5}, units={"length": "meters"})
    assert value.evaluate("a").passed


@pytest.mark.parametrize("factor", [0, -1, "NaN", "Infinity", True])
def test_invalid_runtime_unit_scales_are_rejected(factor):
    with pytest.raises(ValueError):
        ready(unit_scales={"unit from task": ("dimension", factor)})


def test_relational_constraint_reuses_the_exact_reference_field_and_revision():
    value = ready()
    value.set_requirements([C("port", reference=("reference", ""), reference_field="output socket")])
    observe(value, "reference", {"output socket": "Socket-A"})
    observe(value, "a", {"port": "Socket-A"})
    assert value.evaluate("a").passed
    value.note_event([("reference", "")], fields=["output socket"])
    assert value.evaluate("a").status == "unknown"
    observe(value, "reference", {"output socket": "Socket-B"})
    assert value.evaluate("a").status == "fail"


def test_item_scopes_do_not_transfer_requirements_between_products():
    value = ready()
    value.set_requirements([C("color", "red", item="coat"), C("capacity", "16 GB", item="memory")])
    observe(value, "a", {"color": "red"}, in_stock=True)
    observe(value, "b", {"capacity": "16 GB"}, in_stock=True)
    assert value.evaluate("a", item="coat").passed
    assert value.evaluate("a", item="memory").status == "unknown"
    assert value.assess_cart([Line("a", item="coat"), Line("b", item="memory")]).passed
    assert value.assess_cart([Line("a", item="coat")]).status == "fail"


def test_numeric_runtime_item_indices_are_canonicalized_without_losing_constraints():
    value = ready()
    value.set_requirements([C("field", "wanted", item=1)])
    observe(value, attrs={"field": "wrong"}, in_stock=True)
    assert value.evaluate("a", item="1").status == "fail"
    assert value.assess_cart([Line("a", item=1)]).status == "fail"


def test_explicit_item_plan_cannot_silently_acquire_extra_products():
    value = ready()
    observe(value, "a", in_stock=True)
    observe(value, "extra", in_stock=True)
    result = value.assess_cart([Line("a", item="requested"), Line("extra", item="not requested")], expected_quantities={"requested": 1})
    assert result.status == "fail"
    assert "unexpected item: not requested" in result.failures


def test_infeasible_attractive_choice_cannot_win_an_objective():
    value = ready("multi_optimizer")
    value.set_requirements([C("material", "cotton")])
    observe(value, "cheap-wrong", {"material": "polyester", "quality": 100}, price=1)
    observe(value, "valid", {"material": "cotton", "quality": 2}, price=20)
    ranked = value.rank([("cheap-wrong", ""), ("valid", "")], [Criterion("quality", "max"), Criterion("@price")])
    assert ranked.ranked == (("valid", ""),)
    assert ranked.rejected == (("cheap-wrong", ""),)
    assert ranked.globally_proven is False


def test_lexicographic_priority_is_not_weighted_or_price_first():
    value = ready("multi_optimizer")
    observe(value, "fast", {"speed": 144, "resolution": 1080}, price=100)
    observe(value, "cheap", {"speed": 120, "resolution": 2160}, price=1)
    result = value.rank(value.candidates, [Criterion("speed", "max"), Criterion("resolution", "max"), Criterion("@price")], coverage_complete=True)
    assert result.ranked == (("fast", ""), ("cheap", ""))
    assert result.globally_proven


def test_pareto_frontier_preserves_real_tradeoffs_and_removes_dominated():
    value = ready("multi_optimizer")
    for identifier, speed, price in [("fast", 144, 100), ("cheap", 120, 10), ("dominated", 120, 100)]:
        observe(value, identifier, {"speed": speed}, price=price)
    result = value.rank(value.candidates, [Criterion("speed", "max"), Criterion("@price")], pareto=True)
    assert set(result.ranked) == {("fast", ""), ("cheap", "")}


def test_ranking_different_unconverted_units_is_unresolved_for_every_choice():
    value = ready()
    observe(value, "a", {"width": "100 cm"})
    observe(value, "b", {"width": "2 m"})
    result = value.rank(value.candidates, [Criterion("width")], coverage_complete=True)
    assert result.ranked == ()
    assert set(result.unresolved) == set(value.candidates)
    assert not result.globally_proven


def test_categorical_rank_order_is_given_by_the_task():
    value = ready()
    observe(value, "a", {"finish": "matte"})
    observe(value, "b", {"finish": "glossy"})
    assert value.rank(value.candidates, [Criterion("finish", order=("glossy", "matte"))]).ranked[0] == ("b", "")


def test_fractional_money_and_quantity_are_exact():
    value = ready()
    observe(value, price="10.50", price_unit="task cents", in_stock=True)
    assert value.assess_cart([Line("a", quantity=2)], budget="21.00", unit="task cents").passed
    assert value.assess_cart([Line("a", quantity=2)], budget="20.99", unit="task cents").status == "fail"


def test_money_conversion_uses_runtime_ratio_in_both_directions():
    value = ready(unit_scales={"major": ("task currency", 100), "minor": ("task currency", 1)})
    observe(value, price=1050, price_unit="minor", in_stock=True)
    assert value.assess_cart([Line("a")], budget="10.50", unit="major").passed
    assert value.assess_cart([Line("a")], budget="10.49", unit="major").status == "fail"


def test_negative_or_unknown_price_does_not_create_budget_headroom():
    value = ready()
    observe(value, price=-1, in_stock=True)
    assert value.assess_cart([Line("a")], budget=0).status == "unknown"


@pytest.mark.parametrize("quantity", [0, -1, True, 1.5])
def test_invalid_cart_quantity_is_never_coerced(quantity):
    value = ready()
    observe(value, in_stock=True)
    assert value.assess_cart([Line("a", quantity=quantity)]).status == "fail"


def test_out_of_stock_guard_does_not_expire_after_rejection():
    value = ready()
    observe(value, in_stock=False)
    for _ in range(4):
        assert value.assess_cart([Line("a")]).status == "fail"
    observe(value, in_stock=True)
    assert value.assess_cart([Line("a")]).passed
    value.note_event(fields=["@stock"])
    assert value.assess_cart([Line("a")]).status == "unknown"


def test_voucher_threshold_cap_and_eligible_subset_use_the_real_basket():
    value = ready()
    observe(value, "a", price=100, in_stock=True)
    observe(value, "b", price=100, in_stock=True)
    voucher = engine.VoucherRule("percent", 50, threshold=100, cap=20, eligible_keys=frozenset({("a", "")}), must_apply=True)
    lines = [Line("a"), Line("b")]
    assert value.assess_cart(lines, budget=180, voucher=voucher).passed
    assert value.assess_cart(lines, budget=179, voucher=voucher).status == "fail"


def test_voucher_does_not_apply_to_an_ineligible_subtotal_or_wrong_shop():
    value = ready()
    observe(value, "a", price=100, seller="shop-A", in_stock=True)
    observe(value, "b", price=100, seller="shop-B", in_stock=True)
    voucher = engine.VoucherRule("fixed", 20, threshold=150, eligible_keys=frozenset({("a", "")}), must_apply=True)
    assert value.assess_cart([Line("a"), Line("b")], budget=200, voucher=voucher).status == "fail"
    assert value.assess_cart([Line("a"), Line("b")], same_seller=True).status == "fail"


def test_empty_voucher_eligibility_cannot_count_as_successful_application():
    value = ready()
    observe(value, price=100, in_stock=True)
    voucher = engine.VoucherRule("fixed", 10, threshold=0, eligible_keys=frozenset(), must_apply=True)
    assert value.assess_cart([Line("a")], budget=100, voucher=voucher).status == "fail"


def test_voucher_same_shop_scope_applies_to_eligible_lines_only():
    value = ready()
    observe(value, "a", price=100, seller="shop-A", in_stock=True)
    observe(value, "b", price=100, seller="shop-B", in_stock=True)
    voucher = engine.VoucherRule("fixed", 20, threshold=100, same_seller=True, eligible_keys=frozenset({("a", "")}), must_apply=True)
    assert value.assess_cart([Line("a"), Line("b")], budget=180, voucher=voucher).passed


def test_unknown_seller_is_unknown_instead_of_a_voucher_pass():
    value = ready()
    observe(value, price=100, in_stock=True)
    voucher = engine.VoucherRule("fixed", 20, threshold=100, same_seller=True, must_apply=True)
    assert value.assess_cart([Line("a")], budget=100, voucher=voucher).status == "unknown"


def test_strict_voucher_boundary_is_runtime_supplied():
    value = ready()
    observe(value, price=100, in_stock=True)
    assert value.assess_cart([Line("a")], budget=90, voucher=engine.VoucherRule("fixed", 10, threshold=100, must_apply=True)).passed
    assert value.assess_cart([Line("a")], budget=90, voucher=engine.VoucherRule("fixed", 10, threshold=100, strict_threshold=True, must_apply=True)).status == "fail"


@pytest.mark.parametrize("reply", [None, {}, {"ok": True}, False, 1, "true"])
def test_review_cache_requires_a_typed_affirmative(reply):
    value = ready()
    observe(value)
    assert not value.cache_review([Line("a")], passed=reply)
    assert not value.has_review([Line("a")])


def test_review_cache_tracks_quantities_requirements_and_evidence():
    value = ready()
    observe(value, attrs={"color": "red"})
    assert value.cache_review([Line("a")], passed=True)
    assert value.has_review([Line("a")])
    assert not value.has_review([Line("a", quantity=2)])
    value.set_requirements([C("color", "red")])
    assert not value.has_review([Line("a")])
    value.cache_review([Line("a")], passed=True)
    observe(value, attrs={"color": "blue"})
    assert not value.has_review([Line("a")])


def test_required_procedure_dependencies_gate_the_terminal_action():
    value = ready()
    value.set_procedures([Duty("read policy"), Duty("approval", depends_on=("read policy",), questions=1), Duty("order", terminal=True)])
    assert not value.schedule("approval", steps_left=4, questions_left=1).allowed
    assert not value.schedule("order", steps_left=4, questions_left=1).allowed
    assert not value.complete_procedure("read policy", success=None, evidence="failed call")
    assert value.complete_procedure("read policy", success=True, evidence="policy observation")
    assert value.schedule("approval", steps_left=2, questions_left=1).allowed
    assert value.complete_procedure("approval", success=True, evidence="shopper said yes")
    assert value.schedule("order", steps_left=1, questions_left=0).allowed


def test_optional_questions_cannot_spend_approval_or_finishing_budgets():
    value = ready()
    value.set_procedures([Duty("required approval", questions=1)])
    optional = Duty("optional question", questions=1, required=False)
    assert not value.schedule(optional, steps_left=5, questions_left=1).allowed
    assert not value.schedule(optional, steps_left=2, questions_left=2).allowed
    assert value.schedule(optional, steps_left=3, questions_left=2).allowed


def test_optional_dependency_of_required_work_is_also_reserved():
    value = ready()
    value.set_procedures([Duty("dependency", required=False), Duty("required comparison", depends_on=("dependency",))])
    assert not value.schedule(Duty("probe", required=False), steps_left=3).allowed
    assert value.schedule("dependency", steps_left=3).allowed


def test_quantity_or_offer_change_invalidates_approval_and_dependent_steps():
    value = ready()
    observe(value, price=10, in_stock=True)
    value.observe_cart([Line("a")])
    value.set_procedures([Duty("approve", repeat_on_change=True), Duty("commit confirmation", depends_on=("approve",))])
    value.complete_procedure("approve", success=True, evidence="approved one unit")
    value.complete_procedure("commit confirmation", success=True, evidence="confirmed")
    value.observe_cart([Line("a", quantity=2)])
    assert value.completed == {}
    value.complete_procedure("approve", success=True, evidence="approved two units")
    value.note_event([("a", "")], fields=["@price"])
    assert "approve" not in value.completed


def test_unrelated_catalog_observations_do_not_revoke_cart_approval():
    value = ready()
    observe(value, "carted", price=10, in_stock=True)
    value.observe_cart([Line("carted")])
    value.set_procedures([Duty("approve", repeat_on_change=True)])
    value.complete_procedure("approve", success=True, evidence="approved current selection")
    observe(value, "unrelated", {"field": "value"}, price=20)
    value.note_event([("unrelated", "")], fields=["@price"])
    assert "approve" in value.completed
    observe(value, "carted", price=11, replace=False)
    assert "approve" not in value.completed


def test_procedure_cycles_unknown_dependencies_and_empty_evidence_are_rejected():
    value = ready()
    with pytest.raises(ValueError):
        value.set_procedures([Duty("a", depends_on=("b",)), Duty("b", depends_on=("a",))])
    with pytest.raises(ValueError):
        value.set_procedures([Duty("a", depends_on=("not declared",))])
    value.set_procedures([Duty("a")])
    assert not value.complete_procedure("a", success=True, evidence="")


def test_family_policies_change_actual_work_order_but_not_hard_validation():
    work = [{"kind": kind} for kind in ("retrieve", "compare", "verify", "question", "refresh")]
    first = {}
    for name in engine.POLICIES:
        value = ready(name)
        first[name] = value.prioritize_work(work)[0]["kind"]
        value.set_requirements([C("field", "required")])
        observe(value, attrs={"field": "wrong"})
        assert value.evaluate("a").status == "fail"
        assert value.prioritize_work(work + [{"kind": "other", "required": True}])[0]["required"] is True
    assert first == {"single_precision": "verify", "multi_optimizer": "compare", "mixed_adaptive": "refresh"}


def test_catalog_visibility_tracks_current_price_exclusion_and_fresh_reentry():
    value = ready()
    value.set_requirements([C("color", "red")])
    observe(value, attrs={"color": "red"}, price=90, price_unit="credits", in_stock=True)
    assert value.candidate_visibility(value.candidates, budget=100, unit="credits").eligible == (("a", ""),)
    observe(value, attrs={}, price=110, price_unit="credits", replace=False)
    assert value.candidate_visibility(value.candidates, budget=100, unit="credits").excluded == (("a", ""),)
    value.note_event(fields=["@price"])
    assert value.candidate_visibility(value.candidates, budget=100, unit="credits").pending == (("a", ""),)
    observe(value, attrs={"color": "red"}, replace=False)
    assert value.candidate_visibility(value.candidates, budget=100, unit="credits").pending == (("a", ""),)
    observe(value, price=95, price_unit="credits", replace=False)
    assert value.candidate_visibility(value.candidates, budget=100, unit="credits").eligible == (("a", ""),)


def test_catalog_visibility_stock_failure_does_not_expire_or_become_global_ban():
    value = ready()
    observe(value, price=1, in_stock=False)
    for _ in range(3):
        assert value.candidate_visibility(value.candidates, budget=5).excluded == (("a", ""),)
    observe(value, attrs={"irrelevant field": "fresh"}, replace=False)
    assert value.candidate_visibility(value.candidates, budget=5).excluded == (("a", ""),)
    observe(value, in_stock=True, replace=False)
    assert value.candidate_visibility(value.candidates, budget=5).eligible == (("a", ""),)


def test_catalog_visibility_is_item_quantity_and_actual_sku_scoped():
    value = ready()
    value.set_requirements([C("color", "red", item="first"), C("color", "blue", item="second")])
    observe(value, attrs={"color": "red"}, sku="red", price="6.00", price_unit="credits", in_stock=True)
    observe(value, attrs={"color": "blue"}, sku="blue", price="3.00", price_unit="credits", in_stock=True)
    keys = [("a", "red"), ("a", "blue"), ("a", "unobserved")]
    first = value.candidate_visibility(keys, item="first", quantity=2, budget="10.00", unit="credits")
    assert first.eligible == ()
    assert first.excluded == (("a", "red"), ("a", "blue"))
    assert first.pending == (("a", "unobserved"),)
    assert value.candidate_visibility(keys, item="first", quantity=1, budget="10.00", unit="credits").eligible == (("a", "red"),)
    assert value.candidate_visibility(keys, item="second", quantity=2, budget="10.00", unit="credits").eligible == (("a", "blue"),)
    assert value.preview_cart([Line("a", sku="red", item="first")]).status == "fail"  # A local view is not a complete basket.


@pytest.mark.parametrize("quantity", [None, 0, True, 1.5])
def test_catalog_visibility_unknown_quantity_is_pending_instead_of_product_ban(quantity):
    value = ready()
    observe(value, price=1, in_stock=True)
    result = value.candidate_visibility(value.candidates, quantity=quantity, budget=5)
    assert result.pending == (("a", ""),)
    assert not result.excluded


def test_catalog_visibility_requires_known_cost_and_compatible_units():
    value = ready()
    observe(value, in_stock=True)
    assert value.candidate_visibility(value.candidates).pending == (("a", ""),)
    observe(value, price=2, price_unit="task major", replace=False)
    assert value.candidate_visibility(value.candidates, budget=500, unit="task minor").pending == (("a", ""),)
    assert value.candidate_visibility(value.candidates, budget=2, unit="task major").eligible == (("a", ""),)


def test_observed_mandatory_charges_use_exact_decimal_total():
    value = ready()
    observe(value, price="7.00", price_unit="credits", in_stock=True)
    lines = [Line("a")]
    costs = value.cost_evidence(lines, mandatory_charges=["3.01"], unit="credits", source_id="fresh-tool-result")
    result = value.candidate_visibility(value.candidates, budget="10.00", unit="credits", cost_by_key={("a", ""): costs})
    assert result.excluded == (("a", ""),)
    assert value.preview_cart(lines, budget="10.01", unit="credits", cost_evidence=costs).passed
    assert value.assess_cart(lines, budget="10.00", unit="credits", cost_evidence=costs).status == "fail"


@pytest.mark.parametrize("changes", [{"complete": False}, {"mandatory_charges": [None]}, {"final_total": None}, {"mandatory_charges": [-1]}, {"mandatory_charges": ["2 other-units"]}])
def test_declared_but_unresolved_costs_are_pending(changes):
    value = ready()
    observe(value, price=1, price_unit="credits", in_stock=True)
    costs = value.cost_evidence([Line("a")], unit="credits", **changes)
    result = value.candidate_visibility(value.candidates, budget=10, unit="credits", cost_by_key={("a", ""): costs})
    assert result.pending == (("a", ""),)
    assert not result.eligible


def test_old_low_quote_cannot_resurrect_repriced_candidate():
    value = ready()
    observe(value, price=90, price_unit="credits", in_stock=True)
    old = value.cost_evidence([Line("a")], final_total=90, unit="credits")
    observe(value, price=110, price_unit="credits", replace=False)
    view = value.candidate_visibility(value.candidates, budget=100, unit="credits", cost_by_key={("a", ""): old})
    assert view.excluded == (("a", ""),)
    assert "basket exceeds budget" in view.assessments[("a", "")].failures
    observe(value, price=95, price_unit="credits", replace=False)
    assert value.candidate_visibility(value.candidates, budget=100, unit="credits", cost_by_key={("a", ""): old}).pending == (("a", ""),)
    fresh = value.cost_evidence([Line("a")], final_total=95, unit="credits")
    assert value.candidate_visibility(value.candidates, budget=100, unit="credits", cost_by_key={("a", ""): fresh}).eligible == (("a", ""),)


def test_quote_is_bound_to_requirement_quantity_item_and_sku():
    value = ready()
    observe(value, sku="red", price=3, in_stock=True)
    observe(value, sku="blue", price=3, in_stock=True)
    quote = value.cost_evidence([Line("a", sku="red")], final_total=3)
    for other in [Line("a", sku="red", quantity=2), Line("a", sku="blue"), Line("a", sku="red", item="other")]:
        result = value.preview_cart([other], budget=20, cost_evidence=quote)
        assert result.status == "unknown"
        assert any("scoped" in issue for issue in result.unknown)
    value.set_requirements([C("new requirement", "actual")])
    observe(value, sku="red", attrs={"new requirement": "actual"}, replace=False)
    assert value.preview_cart([Line("a", sku="red")], budget=20, cost_evidence=quote).status == "unknown"


def test_final_quote_cannot_invent_discount_but_verified_voucher_can():
    value = ready()
    observe(value, price=100, in_stock=True)
    lines = [Line("a")]
    quote = value.cost_evidence(lines, mandatory_charges=[5], final_total=50)
    assert value.preview_cart(lines, budget=104, cost_evidence=quote).status == "fail"
    voucher = engine.VoucherRule("fixed", 20, must_apply=True)
    assert value.preview_cart(lines, budget=85, voucher=voucher, cost_evidence=quote).passed
    expensive = value.cost_evidence(lines, final_total=120)
    assert value.preview_cart(lines, budget=119, cost_evidence=expensive).status == "fail"


def test_preview_does_not_touch_cart_approvals_reviews_or_revisions():
    value = ready()
    observe(value, "approved", price=1, in_stock=True)
    observe(value, "alternative", price=2, in_stock=True)
    selected = [Line("approved")]
    value.observe_cart(selected)
    value.set_procedures([Duty("approve", repeat_on_change=True)])
    value.complete_procedure("approve", success=True, evidence="fresh approval")
    value.cache_review(selected, passed=True)
    before = (value._cart_signature, set(value._cart_keys), dict(value.completed), dict(value._reviews), value.requirement_revision, value.procedure_revision, {key: state.revision for key, state in value.candidates.items()})
    quote = value.cost_evidence([Line("alternative")], final_total=2)
    assert value.preview_cart([Line("alternative")], budget=5, cost_evidence=quote).passed
    assert value.candidate_visibility(value.candidates, budget=5).eligible == (("approved", ""), ("alternative", ""))
    after = (value._cart_signature, set(value._cart_keys), dict(value.completed), dict(value._reviews), value.requirement_revision, value.procedure_revision, {key: state.revision for key, state in value.candidates.items()})
    assert after == before
    assert value.has_review(selected)
