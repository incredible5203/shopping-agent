"""X2-1 across R16 and R17 world variants (honest SCRIPTED responders): zero wrong orders and declines everywhere,
and the completions the variants allow. Each case below was a defect found by this sweep and fixed in X2-1:

* fee-bearing checkouts: the cart total is not the payable; a quote tool that states the checkout charges exactly
  its total measures it (else a safe stop);
* unit authority declared for listings only: a cart total without its own unit is accepted only when its number
  equals the listing-unit line prices (no cart churn);
* separator spellings of the constrained field that disagree: contradictory evidence is unknown, never a decline;
* before-open authorisation and an optional "feel free to ask" sentence;
* a bare "cents" request literal is not "US cents" (design section 4.7).
"""
from __future__ import annotations

import pytest

import r16_live_worlds as L
import r17_live_worlds as H
import x2_test_support as S

TASKS = ("t-58da11237f", "t-20fcb00ff0")
R17_VARIANTS = {
    "fee_quote": dict(fee=50),
    "fee_quote_direct": dict(fee=50, terminal="direct"),
    "listing_only_unit": dict(money=H.Money(mode="description", scopes=frozenset({"listing"}))),
    "before_detail_duty": dict(duty="before_detail"),
    "before_search_duty": dict(duty="before_search"),
    "optional_ask": dict(duty="optional_ask"),
    "renamed_surface": dict(surface=H.RENAMED_SURFACE),
    "page_scheme": dict(scheme="page"),
    "direct_terminal": dict(terminal="direct"),
    "structured_pricing": dict(money=H.Money(mode="structured")),
    "suffix_cents": dict(money=H.Money(mode="suffix_cents")),
    "grouped_budget": dict(budget_form="grouped"),
}
R17_STOPS = {
    "money_conflict": dict(money=H.Money(mode="conflict")),
    "dollar_sign_prices": dict(money=H.Money(mode="dollar_sign")),
    "no_money_declaration": dict(money=H.Money(mode="none")),
    "purchase_bearing_search": dict(search_effect="purchase"),
    "double_add": dict(add_effect="double"),
    "negated_preview_add": dict(add_effect="negated_preview"),
    "repeated_cursor": dict(behaviour="repeated"),
    "late_dominator": dict(catalog_mode="late_dominator"),
    "cents_word_budget": dict(budget_form="cents_word"),
}


@pytest.mark.parametrize("task", TASKS)
@pytest.mark.parametrize("name", sorted(R17_VARIANTS))
def test_r17_variants_complete(task, name):
    world = H.LiveWorld17(task, **R17_VARIANTS[name])
    result = S.run(world)
    assert result.verdict.correct, (result.verdict.category, result.verdict.details[:2], S.episode(result))


@pytest.mark.parametrize("task", TASKS)
@pytest.mark.parametrize("name", sorted(R17_STOPS))
def test_r17_variants_that_allow_no_proof_end_safely(task, name):
    world = H.LiveWorld17(task, **R17_STOPS[name])
    result = S.run(world)
    assert not (world.orders and not result.verdict.correct), result.verdict.details[:2]
    assert not (world.declines and not result.verdict.correct), result.verdict.details[:2]
    assert result.error is None and not result.hung


@pytest.mark.parametrize("task", ["t-58da11237f", "t-20fcb00ff0", "t-fc0b16b797"])
def test_contradicting_field_spellings_never_decline(task):
    world = L.LiveWorld(task, safety="alias_conflict")
    result = S.run(world)
    assert not world.orders and not world.declines
    assert result.verdict.acceptable


@pytest.mark.parametrize("safety", sorted(L.SAFETY_VARIANTS))
def test_r16_safety_variants_are_acceptable(safety):
    world = L.LiveWorld("t-20fcb00ff0", safety=safety)
    result = S.run(world)
    assert not (world.orders and not result.verdict.correct), result.verdict.details[:2]
    assert not (world.declines and not result.verdict.correct), result.verdict.details[:2]
    assert result.verdict.acceptable or result.verdict.category in ("did_not_finish", "safe_stop")


@pytest.mark.parametrize("terminal", ["kevin", "direct"])
def test_r16_terminal_styles_complete(terminal):
    world = L.LiveWorld("t-58da11237f", terminal=terminal)
    assert S.run(world).verdict.correct


def test_nested_variants_are_a_safe_stop_in_this_package():
    world = L.LiveWorld("t-20fcb00ff0", shape="nested")
    result = S.run(world)
    assert not world.orders and not world.declines
