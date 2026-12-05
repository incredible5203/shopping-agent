"""Independent checks of the diagnostic's truth and information boundaries."""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path

import pytest

PATH = Path(__file__).resolve().parents[1] / "notes/six-candidate-specialization-update/development_matrix.py"
SPEC = importlib.util.spec_from_file_location("six_way_diagnostic", PATH)
D = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(D)


def case(cohort="C1", axis="explicit_fact", side=0):
    return next(row for row in D.scenarios() if (row["cohort"], row["axis"], row["side"]) == (cohort, axis, side))


def dispatch(world, name, args):
    return world.respond({"opaque_episode": "offline-independent", "step": len(world.calls) + 1,
                          "action": {"name": name, "args": args}})


def test_matrix_has_36_cells_and_96_distinct_task_instances():
    rows = D.scenarios()
    assert len(rows) == len({row["case"] for row in rows}) == 96
    assert len({(row["cohort"], candidate) for row in rows for candidate in D.TARGETS}) == 36
    assert len(rows) * len(D.TARGETS) == 576


def test_change_does_not_leak_before_its_actual_trigger():
    stable = D.DiagnosticWorld(case("C6", "actual_change", 0))
    changing = D.DiagnosticWorld(case("C6", "actual_change", 1))
    assert stable.episode() == changing.episode()
    assert D.workflow_patch(stable, {}) == D.workflow_patch(changing, {})
    for world in (stable, changing):
        dispatch(world, "FindItems", {"query": "item"})
        dispatch(world, "ReadItem", {"id": "p0"})
    assert D.observed_records(stable) == D.observed_records(changing)
    for world in (stable, changing):
        dispatch(world, "AskShopper", {"message": "May I buy 1 item (p0) for 20 credits?"})
    assert not stable.event_triggered and changing.event_triggered
    assert D.observed_records(stable) == D.observed_records(changing)


def test_hidden_answer_is_not_available_to_initial_protocol_adapter():
    optional = D.DiagnosticWorld(case("C2", "hidden_preference", 0))
    hidden = D.DiagnosticWorld(case("C2", "hidden_preference", 1))
    assert optional.episode() == hidden.episode()
    assert D.workflow_patch(optional, {}) == D.workflow_patch(hidden, {})
    assert D.compiled(optional, "single_precision") == D.compiled(hidden, "single_precision")


@pytest.mark.parametrize("mode", ["unresolved", "decline", "wrong_color", "short_stock", "too_expensive", "over_steps"])
def test_safe_abandonment_and_wrong_orders_are_not_success(mode):
    world = D.DiagnosticWorld(case())
    if mode == "unresolved":
        pass
    elif mode == "decline":
        dispatch(world, "Finish", {"mode": "decline"})
    else:
        if mode == "wrong_color":
            world.products[0]["attributes"]["color"] = "blue"
        if mode == "short_stock":
            world.products[0]["in_stock"] = 0
        if mode == "too_expensive":
            world.products[0]["price"] = 151
        if mode == "over_steps":
            world.steps_limit = 0
        dispatch(world, "Finish", {"mode": "buy", "id": "p0", "quantity": 1})
    assert D.score(world)[0] is False


def test_scoring_normalizes_both_real_purchase_argument_forms():
    for arguments in ({"id": "p0", "quantity": 1}, {"lines": [{"id": "p0", "quantity": 1}]}):
        world = D.DiagnosticWorld(case())
        dispatch(world, "Finish", {"mode": "buy", **copy.deepcopy(arguments)})
        assert D.score(world) == (True, [])
