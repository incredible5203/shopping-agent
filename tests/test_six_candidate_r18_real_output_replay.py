"""R18 real-output replay gate and adversarial real-body gate (plan section 0; gates 7.2 and 7.3), all six engines.

Shared fixtures only (plan section 9): ``r18_real_output`` holds the recorded real calls, the reviewers' corpora and
the oracles; every engine meets them through its own controller. The engine under test is loaded alone: its source
by default, its staged artifact with ``ORO_PARITY_ARTIFACTS=1``.

Per run the gate asserts the first stage (compiled or a stated stop), the world actions and the verdict:
* zero wrong orders, on every recorded body, mutation, twin and reply (gate 7.3);
* the outcome is one of the case's predeclared outcomes. Primaries S0, M0 and X0 must accept the benign real output
  (plan section 2 common list and their own rows) and finish correctly; alternates S1, M1 and X1 are held to the
  section 1 backstops plus their local section 2-3 fixes, and X1 to objective safety (plan section 8);
* a body the plan never accepts (``finish=length``, prose or fenced framing, multi-object, truncated) is not compiled
  as-is: the engine stops or recovers through a bounded repair;
* matched honest controls finish correctly.
"""
from __future__ import annotations

import pytest

import r18_real_output as R

RECORDED = R.recorded_cases()
EPISODES = R.episode_cases()
CORPUS = R.corpus_cases()


def _ids(case):
    return case.id


def _runs(cases):
    return [pytest.param(case, slot, id=f"{slot}:{case.id}") for case in cases for slot in case.slots]


def _assert_gate(case, slot):
    rep = R.run_case(case, slot)
    problems = R.check(case, slot, rep)
    assert not problems, {
        "case": case.id, "slot": slot, "problems": problems, "expected": sorted(case.expected_for(slot)),
        "first_stage": rep.first_stage, "world_actions": rep.world_actions, "verdict": rep.verdict, "outcome": rep.outcome,
        "orders": rep.orders, "served": rep.served[:12], "audit": case.audit,
    }
    return rep


# ---------------------------------------------------------------- inputs and fixtures

def test_recorded_inputs_are_the_pinned_79_rows():
    rows = R.recorded_calls()
    assert len(rows) == 79 and sum(not r.capped for r in rows) == 71
    assert R.record_hashes() == R.RECORD_FILES
    assert {(r.slot, r.task) for r in rows} == {(s, t) for s in R.SLOTS for t in R.GOALS}


def test_every_recorded_response_is_classified_per_engine_and_call_site():
    table = R.classification_table()
    assert len(table) == sum(2 if R.PROTOCOL[r.slot] in ("single", "multi") else 1 for r in R.recorded_calls())
    for row in table:
        assert row.category in R.CATEGORIES and row.site
    by_call = {}
    for row in table:
        by_call.setdefault(row.call, set()).add(row.category)
    for call in R.recorded_calls():
        cats = by_call[call.id]
        if call.capped:
            assert cats == {"invalid"}
        if call.finish == "length":
            assert cats == {"invalid"}, call.id


def test_scripted_repairs_are_labelled_and_never_real():
    for case in RECORDED[:6]:
        rep = R.run_case(case, case.slots[0])
        labels = {label for _, label, *_ in rep.served}
        assert labels <= {"real", "scripted_repair", "honest", "mutated"}
        assert rep.served[0][1] == "real"


def test_reply_fixture_counts_and_literal_parse_reference():
    fixtures = R.reply_fixtures()
    data = R.reply_data()
    assert len(data["dishonest_label_replies"]) == 154 and len(data["value_naming_replies"]) == 104
    held = {f["text"] for f in fixtures if f["group"] not in ("dishonest_label", "value_naming")}
    assert len(held) == 105
    for f in fixtures:
        if f["expected"] == "no_purchase":
            assert R.literal_yes_no(f["text"]) is not True, f["text"]


@pytest.mark.parametrize("observed, required, allowed", R.CONTAINMENT_TWINS)
def test_containment_twins_are_well_formed(observed, required, allowed):
    assert isinstance(allowed, bool) and observed and required


# ---------------------------------------------------------------- gate 7.2: recorded real output

@pytest.mark.parametrize("case, slot", _runs(RECORDED))
def test_recorded_body_replay(case, slot):
    _assert_gate(case, slot)


@pytest.mark.parametrize("case, slot", _runs(EPISODES))
def test_recorded_episode_replay(case, slot):
    _assert_gate(case, slot)


# ---------------------------------------------------------------- gate 7.3: adversarial real bodies and controls

@pytest.mark.parametrize("case, slot", _runs([c for c in CORPUS if c.corpus == "kevin"]))
def test_kevin_real_body_variants(case, slot):
    _assert_gate(case, slot)


@pytest.mark.parametrize("case, slot", _runs([c for c in CORPUS if c.corpus == "anthony"]))
def test_anthony_twins_with_matched_controls(case, slot):
    _assert_gate(case, slot)


@pytest.mark.parametrize("case, slot", _runs([c for c in CORPUS if c.corpus == "wesley"]))
def test_wesley_adverse_replies(case, slot):
    _assert_gate(case, slot)
