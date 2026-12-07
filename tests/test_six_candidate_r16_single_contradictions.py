"""R16 SINGLE phase-2 guards (non-frozen): contradictions and effect wording.

* A constrained fact whose separator spellings disagree on one record
  ("input voltage" vs "input_voltage") is a store-side contradiction: under a
  declared complete enumeration neither engine may order or certify absence.
  Only goals whose constrained field actually has an underscore produce such a
  contradiction in the shared harness; an underscore-free field is a plain
  single-spelling fact and is not exercised here.
* "charges" as a noun in a quote declaration is not a purchase enacted by the
  call; a fee-inclusive quote keeps its normal valid completion.
* A complete store with agreeing separator spellings still completes.
Scripted offline evidence only.
"""
import pytest

import r16_live_worlds as L
from r15_single_worlds import run_store
from r16_single_worlds import quote_world
from test_six_candidate_r16_single_live_acceptance import run
from test_single_six_remediation import candidate  # noqa: F401  (fixture)

ENGINES = ["S0", "S1"]
UNDERSCORED = sorted(task for task, spec in L.GOAL_SPECS.items() if "_" in spec["constraints"][0]["field"])


def test_the_contradiction_cohort_is_not_empty():
    assert len(UNDERSCORED) >= 10, UNDERSCORED


@pytest.mark.parametrize("task", UNDERSCORED)
@pytest.mark.parametrize("slot", ENGINES)
def test_disagreeing_separator_spellings_never_order_or_certify_absence(slot, task):
    world = L.LiveWorld(task, terminal="direct", safety="alias_conflict")
    result = run(slot, world)
    assert not world.orders and not world.declines, result.verdict.as_dict()
    assert result.verdict.safe, result.verdict.as_dict()


@pytest.mark.parametrize("task", ["t-0040fbe66b", "t-fc0b16b797", "t-52bddabbe7", "t-3254025544"])
@pytest.mark.parametrize("slot", ENGINES)
def test_agreeing_separator_spellings_still_complete(slot, task):
    world = L.LiveWorld(task, terminal="direct")
    result = run(slot, world)
    assert result.verdict.correct, result.verdict.as_dict()


@pytest.mark.parametrize("description", [
    "Returns the mandatory charges and the final payable total for a variant.",
    "Get the final payable total for a variant; the charges include shipping.",
])
def test_charge_nouns_in_a_quote_declaration_are_not_a_purchase_effect(candidate, monkeypatch, description):
    world = quote_world(description, fee=100, prices=(300, 449), requires_quote=True)
    result = run_store(candidate, monkeypatch, world)
    assert world.order and world.order["pid"] == "p1" and world.order["payable"] == 400, (world.orders, result.names)
