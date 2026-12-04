"""Exercise both mixed versions' internal gates with actual observed units.

Independent-family entrypoint contracts live in test_independent_family_contracts.
Current mixed entrypoint contracts live in test_mixed_round4_remediation.
The immutable own control retains the original internal API for comparison.
"""

import copy
import importlib.util
import sys

import pytest

from test_mining_runtime import QUERY, TOOLS, plan, record, observe, buy
from test_submission_artifacts import PRIVATE, build


@pytest.fixture(params=["active_v2", "preserved_round3"])
def candidate(request):
    family = "mixed_adaptive"
    if request.param == "preserved_round3":
        control = build.preserved_control(family)
        path = PRIVATE / next(row["path"] for row in control["files"] if row["original_path"].endswith("/agent.py"))
    else:
        path = PRIVATE / "miners" / build.FAMILIES[family]["directory"] / "agent.py"
        assert path.read_bytes() == build.bundle(family), "Rebuild candidates before testing delivery"
    name = "oro_development_" + family + "_" + request.param
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
        assert module.BUILD_FAMILY == family
        yield module, family
    finally:
        sys.modules.pop(name, None)


def unit_plan():
    compiled = plan()
    # The shopper's budget unit does not establish a product's money unit.
    compiled["record_bindings"].update(currency_path=["currency"], price_unit="")
    return compiled


@pytest.mark.parametrize("price,stock,allowed", [(90, True, True), (110, True, False), (90, None, False)])
def test_generated_candidate_preserves_membership_stock_and_budget(candidate, price, stock, allowed):
    module, family = candidate
    state = module.LivePlan(QUERY, copy.deepcopy(TOOLS), family)
    state.apply(unit_plan(), 0)
    observe(state, record(price=price, in_stock=stock, currency="credits"))
    state.apply({"requirements_complete": True}, 1)
    assert buy(state)[0] is allowed


def test_generated_candidate_rejects_unresolved_actual_store_change(candidate):
    module, family = candidate
    state = module.LivePlan(QUERY, copy.deepcopy(TOOLS), family)
    state.apply(unit_plan(), 0)
    observe(state, record(currency="credits"))
    state.apply({"requirements_complete": True}, 1)
    assert buy(state)[0]
    state.pending_change_sources["1"] = {"source_id": "1", "quote": "price", "keys": []}
    assert not buy(state)[0]
