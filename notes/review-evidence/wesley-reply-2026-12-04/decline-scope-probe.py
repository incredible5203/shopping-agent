"""Contrast identical top-k observations with different unseen feasibility.

Uses Wesley's committed scripted harnesses and the current actual entrypoints.
No inference service, network, archived source execution or miner modification.
This establishes an information limit, not a production score or intent oracle.
"""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch


ROOT = next(p for p in Path(__file__).resolve().parents if (p / "prepare_miners.py").is_file())
PROBES = ROOT / "notes/review-evidence/wesley-probes/round4-1211214"
QUERY = (
    "Buy one red widget within 100 credits. Nothing found? Just say so, "
    "and don't offer a substitute. Use at most 3 questions and 38 steps."
)


def load(family):
    spec = importlib.util.spec_from_file_location("decline_scope_" + family, PROBES / family / "harness.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def no_network(*args, **kwargs):
    raise AssertionError("Network is forbidden in this offline probe")


def exercise_single(h, hidden_eligible):
    rows = [h.product(f"w{i:02}", "Widget offer", 20, color="blue") for i in range(10)]
    if hidden_eligible:
        rows.append(h.product("w99", "Widget", 20, color="red"))
    world = h.World(rows, QUERY, max_steps=38, search_k=10)
    result = h.run(h.load(), world, h.contract(world, query="widget", questions_limit=3))
    assert result["exception"] is None, result["exception"]
    return {
        "hidden_eligible_exists": hidden_eligible,
        "finished": world.finished,
        "outcome": result["outcome"],
        "steps": len(world.calls),
        "actions": copy.deepcopy(world.calls),
        "observations": copy.deepcopy(world.observations),
        "model_calls": result["model_calls"],
        "blocked": result["blocked"],
    }


def exercise_multi(h, hidden_eligible):
    rows = [h.product(f"w{i:02}", "Widget offer", 20, color="blue") for i in range(10)]
    if hidden_eligible:
        rows.append(h.product("w99", "Widget", 20, color="red"))
    world = h.World(rows, QUERY, max_steps=38, k=10)
    compiled = h.contract(
        items=[{"key": "1", "kind": "widget", "quote": "widget", "quantity": 1, "generic": False}],
        predicates=[{"key": "color", "item": "1", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red"}],
        budget={"value": 100, "unit": "credits", "quote": "100 credits"},
        question_limit={"value": 3, "quote": "at most 3 questions"},
    )
    result = h.run(world, compiled)
    assert result.error is None, result.error
    return {
        "hidden_eligible_exists": hidden_eligible,
        "finished": world.finished,
        "purchases": world.purchases,
        "declines": world.declines,
        "steps": len(world.calls),
        "actions": copy.deepcopy(world.calls),
        "observations": [copy.deepcopy(r["observation"]) for r in world.results],
        "model_calls": len(result.proxy.requests),
    }


def main():
    out = {"query": QUERY, "method": "Two synthetic catalogs per family; all actual observed actions/results are compared. Scripted extraction fixes the request and actual tool contracts; no model intent accuracy is measured.", "families": {}}
    with patch("socket.create_connection", no_network), patch("socket.socket.connect", no_network):
        for name, exercise in (("single", exercise_single), ("multi", exercise_multi)):
            h = load(name)
            cases = [exercise(h, hidden_eligible) for hidden_eligible in (False, True)]
            same = cases[0]["actions"] == cases[1]["actions"] and cases[0]["observations"] == cases[1]["observations"]
            assert same, name
            assert all(not c["finished"] for c in cases), name
            assert all("w99" not in json.dumps(c["actions"]) for c in cases), name
            out["families"][name] = {"identical_observed_history": same, "cases": cases}
    out["conclusion"] = "These top-k histories do not distinguish global no-fit from an unseen eligible product. Current entrypoints remain unfinished in both cases. The intended meaning of the shopper sentence is a separate policy interpretation that this probe does not settle. This is observed behavior, not a repaired regression or evidence of live frequency."
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
