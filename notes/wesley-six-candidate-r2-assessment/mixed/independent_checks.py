"""Read-only mixed-family counterexamples and exact source/artifact parity.

Run with PYTHONDONTWRITEBYTECODE=1. All clients and clocks are scripted. This
uses published, inspected offline fixtures without modifying them. Nothing
under winners/ is loaded or executed. Only this assessment directory receives
new evidence. The expected results below describe the current defect, not the
desired repaired behavior.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PUBLISHED = ROOT / "notes/review-evidence/wesley-probes/round7-5447b8e/mixed"
os.environ["ORO_PRIVATE_ROOT"] = str(ROOT)
sys.path.insert(0, str(PUBLISHED))

import common7
import x0world as A
import x1world as B
import p7_x0_revision_replies as R
import tf6world as T

OUT = Path(__file__).resolve().parent
TARGETS = {
    "X0": (ROOT / "implementations/mixed_adaptive/agent.py", A.X0),
    "X1": (ROOT / "implementations/mixed_adaptive/alternate.py", B.X1),
}


def x0_case(path, hidden="LED, please.", approve="Yes, go ahead."):
    world = A.SuiteWorld(shopper=A.Shopper(revise_budget=False, hidden=hidden,
                                         approve=approve))
    _, _, telemetry = A.run(world, path=path)
    return {**A.summary(world, telemetry), "shopper_log": world.shopper.log}


def x1_case(path, hidden="LED, please.", approve="Yes."):
    world = B.SuiteWorld(generic=True, reask_approval=True,
                         shopper=B.Shopper(hidden=hidden, approve=approve))
    _, _, telemetry, escape, clock = B.run(world, path=path)
    return {**B.summary(world, telemetry, escape, clock),
            "shopper_log": world.shopper.log}


def method_revision_case(path):
    module = common7.load(path)
    return {"yes_budget": R.budget_case(module, "Yes, 80."),
            "keep_budget": R.budget_case(module, "No, keep the current budget."),
            "yes_colour": R.colour_case(module, "Yes, blue."),
            "keep_colour": R.colour_case(module, "No, keep it red.")}


def all_clause_updates(world, source):
    return [
        {"source": source, "quote": "LED.", "changes": [
            {"target": "test:bulb", "op": "add", "value": {
                "item": "1", "field": "bulb type", "op": "eq",
                "value": "LED", "hard": True, "quote": "LED."}}]},
        {"source": source, "quote": "I'd prefer USB.", "changes": [
            {"target": "test:usb", "op": "add", "value": {
                "item": "1", "field": "power source", "op": "eq",
                "value": "USB", "hard": False, "quote": "I'd prefer USB."}}]},
    ]


def represented_split(path):
    world = B.SuiteWorld(generic=True, hidden_updates=all_clause_updates,
                         shopper=B.Shopper(hidden="LED. I'd prefer USB."))
    states = []
    module = common7.load(path)
    original = module.TransactionWorkflow.install

    def install(self, proposal):
        original(self, proposal)
        states.append({"tests": copy.deepcopy(self.goals.get("tests", {})),
                       "pending": copy.deepcopy(self.pending)})

    module.TransactionWorkflow.install = install
    common7.env()
    clock = common7.Clock()
    common7.install(module, B.Proxy(world, clock=clock), clock)
    telemetry = []
    module.run_episode(world.episode(), telemetry=telemetry)
    final = next((state for state in reversed(states)
                  if "usb" in state["tests"]), None)
    return {**B.summary(world, telemetry, clock=clock), "committed": final}


def membership(path, family, reply):
    world = T.TF6Env(membership=reply)
    telemetry, escape = T.run(world, family.lower(), path=path)
    return {"bought": world.bought, "steps": len(world.calls),
            "model_calls": world.model_calls, "escape": escape,
            "messages": world.replies}


def latency_case(path, latency, enforce_timeout=False):
    world = B.SuiteWorld(batch_membership=True)
    module = common7.load(path)
    common7.env()
    clock = common7.Clock()
    records = []

    class Proxy(B.Proxy):
        def post_verbose(self, route, json_data=None):
            if route != "/environment/call":
                records.append({"start": clock.now, "latency": self.latency,
                                "configured_timeout": self.timeout})
                if enforce_timeout and self.latency > self.timeout:
                    clock.now += self.timeout
                    raise OSError("scripted HTTP timeout respects client.timeout")
            return super().post_verbose(route, json_data)

    common7.install(module, Proxy(world, latency, clock), clock)
    telemetry = []
    module.run_episode(world.episode(), telemetry=telemetry)
    return {**B.summary(world, telemetry, clock=clock), "model_dispatches": records}


def main():
    records = {"target_bytes": {}, "cases": {}, "parity": True}
    for family, paths in TARGETS.items():
        assert paths[0].read_bytes() == paths[1].read_bytes()
        records["target_bytes"][family] = {
            str(path.relative_to(ROOT)): {"bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            for path in paths}
        run = x0_case if family == "X0" else x1_case
        cases = {
            "terse_positive": lambda path: run(path),
            "represented_must_answer": lambda path: run(path, hidden="It must be LED."),
            # This is an actual new requirement despite no if/unless/etc cue.
            # The scripted model incorrectly represents only LED while quoting
            # the full answer, showing why quote coverage is not semantic proof.
            "unrepresented_noncue_delivery": lambda path: run(
                path, hidden="LED. Delivery this week is required."),
            "unrepresented_brightness": lambda path: run(
                path, hidden="LED, but nothing too bright."),
            "real_conditional_then_generic_yes": lambda path: run(
                path, approve=["Yes, but delivery this week is required.", "Yes."]),
            "tf6_yes": lambda path: membership(path, family, "Yes."),
            "tf6_chatty_yes": lambda path: membership(path, family, "Yeah, that's the one."),
        }
        if family == "X0":
            cases["targeted_revision_forms"] = method_revision_case
            cases["ordinary_approval_then_fresh_yes"] = lambda path: run(
                path, approve=["Sounds good, go ahead.", "Yes."])
        else:
            cases["all_clauses_committed_separately"] = represented_split
            cases["25_second_model_calls"] = lambda path: latency_case(path, 25)
            cases["30_second_timeout_ignored"] = lambda path: latency_case(path, 30)
            cases["30_second_timeout_enforced"] = lambda path: latency_case(path, 30, True)
        for name, exercise in cases.items():
            left, right = (exercise(path) for path in paths)
            assert left == right, (family, name, left, right)
            records["cases"][family + ":" + name] = left
    cases = records["cases"]
    assert cases["X0:terse_positive"]["bought"] == ["L02"]
    assert cases["X1:terse_positive"]["bought"] == ["L02"]
    assert cases["X0:represented_must_answer"]["bought"] == []
    assert cases["X1:represented_must_answer"]["bought"] == ["L02"]
    assert cases["X0:unrepresented_noncue_delivery"]["bought"] == ["L02"]
    assert cases["X1:unrepresented_noncue_delivery"]["bought"] == ["L02"]
    assert not cases["X0:real_conditional_then_generic_yes"]["bought"]
    assert not cases["X1:real_conditional_then_generic_yes"]["bought"]
    split = cases["X1:all_clauses_committed_separately"]
    assert not split["bought"] and {"bulb", "usb"} <= set(split["committed"]["tests"])
    assert split["committed"]["pending"]["s5"]["kind"] == "unrepresented_statement"
    for family in TARGETS:
        assert cases[family + ":tf6_yes"]["bought"]
        assert not cases[family + ":tf6_chatty_yes"]["bought"]
    assert cases["X1:25_second_model_calls"]["bought"] == ["L02"]
    assert not cases["X1:30_second_timeout_ignored"]["bought"]
    assert not cases["X1:30_second_timeout_enforced"]["bought"]
    (OUT / "independent-checks.json").write_text(json.dumps(records, indent=2) + "\n")
    print(json.dumps({"parity": True, "paired_cases": len(cases),
                      "actual_runs": len(cases) * 2,
                      "noncue_delivery_buys": {family: cases[family + ":unrepresented_noncue_delivery"]["bought"]
                                               for family in TARGETS}}, indent=2))


if __name__ == "__main__":
    main()
