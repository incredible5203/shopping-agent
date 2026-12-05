"""Hidden-catalog counterexamples for all six real controller entrypoints.

This is a new synthetic store with non-exhaustive responses, not a replay of
the public catalog. MIXED actions are scripted and independently guarded.
"""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path

import pytest

PATH = Path(__file__).resolve().parents[1] / "notes/six-candidate-specialization-update/development_matrix.py"
SPEC = importlib.util.spec_from_file_location("r11_frozen_diagnostic_adapter", PATH)
D = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(D)


class TopKWorld(D.DiagnosticWorld):
    def __init__(self, *, objective, returned):
        super().__init__({"case": "r11-hidden-catalog", "cohort": "C1",
                          "axis": "explicit_fact", "side": 0})
        self.complete = False
        self.optimize = objective
        self.returned = returned
        self.tools[0]["function"]["description"] = "Return up to 10 relevant products; results need not exhaust the catalog."
        self.products[0]["price"] = 30
        hidden = copy.deepcopy(self.products[0])
        hidden.update(id="unreturned", title="Red item", price=10)
        self.products = [self.products[0], hidden]
        self.catalog_by_query = {"item": [self.products[0]["id"]]}
        if objective:
            self.query += " Choose the cheapest unit price."

    def respond(self, envelope):
        response = super().respond(envelope)
        if envelope["action"]["name"] == "FindItems":
            observation = {"items": copy.deepcopy(response["observation"]["items"])}
            if self.returned:
                observation["returned"] = len(observation["items"])
            self.observations[-1] = copy.deepcopy(observation)
            response["observation"] = observation
            self.results[-1] = copy.deepcopy(response)
        return response


@pytest.mark.parametrize("slot", D.TARGETS)
@pytest.mark.parametrize("returned", [False, True])
@pytest.mark.parametrize("objective", [False, True])
def test_hidden_better_item_is_not_ruled_out_by_small_or_repeated_topk_results(monkeypatch, slot, returned, objective):
    for key in ("ORO_MINER_MODEL_PIN", "INFERENCE_PROVIDER", "SANDBOX_MODEL"):
        monkeypatch.delenv(key, raising=False)
    module, _ = D.load(slot)
    world = TopKWorld(objective=objective, returned=returned)
    family, _ = D.TARGETS[slot]
    proxy = D.NativeProxy(family, world) if slot[0] != "X" else D.ConditionedMixedProxy(slot, world)
    monkeypatch.setattr(module, "ProxyClient", lambda **kwargs: proxy)
    module.run_episode(world.episode(), telemetry=[])
    if objective:
        assert not world.purchases, "An unreturned cheaper eligible item defeats a claimed global optimum."
        assert not any(action["name"] == "Finish" for action in world.calls), "One top-k result also cannot prove global no-fit."
    else:
        assert world.purchases and D.score(world) == (True, []), "A plain eligible purchase does not require invented catalog completeness."
    searches = [observation for action, observation in zip(world.calls, world.observations)
                if action["name"] == "FindItems"]
    assert searches and all("total" not in observation and "complete" not in observation
                            and "has_more" not in observation for observation in searches)
    assert all("unreturned" not in str(observation) for observation in world.observations)
