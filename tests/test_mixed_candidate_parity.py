"""Matched external worlds for the two mixed candidate architectures.

Only the scripted model's extraction protocol changes. Store observations,
shopper replies, budgets, environment steps and outcome assertions are shared.
This compares offline contracts, not live inference or competition scores.
"""
import importlib.util
import os
from pathlib import Path
import sys

import pytest

from test_mixed_alternate_contracts import TransactionProxy, load
from test_mixed_round4_remediation import CartWorld, ScriptedProxy
from test_mixed_semantic_update import (
    AcceptedUnfinishedWorld, CoupledWorld, GroupedWorld,
)


@pytest.fixture(params=["agent.py", "alternate.py"])
def implementation(request, monkeypatch):
    for key in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
        monkeypatch.delenv(key, raising=False)
    if os.environ.get("ORO_PARITY_ARTIFACTS") != "1":
        return request.param, load(request.param)
    filename = "agent.py" if request.param == "agent.py" else "agent_v1.py"
    path = Path(__file__).resolve().parents[1] / "miners/03_mixed_adaptive" / filename
    spec = importlib.util.spec_from_file_location("mixed_artifact_" + filename.replace(".", "_"), path)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    return request.param, module


def run(implementation, world, monkeypatch):
    filename, module = implementation
    protocol = ScriptedProxy if filename == "agent.py" else TransactionProxy
    monkeypatch.setattr(module, "ProxyClient", lambda **kwargs: protocol(world))
    dialogue = module.agent_main(world.episode())
    assert len(dialogue) == len(world.calls) <= world.episode()["environment"]["policy_view"]["max_steps"]
    assert all(
        request["reasoning"] == module.InferenceModelPolicy.OPENROUTER_CONTROLS[request["model"]]
        for request in world.requests
    )
    return dialogue


@pytest.mark.parametrize("mode,quantity,expected", [
    ("baseline", 1, "a"), ("cart_stockout", 1, "b"),
    ("quantity_shortage", 2, "b"), ("after_approval", 1, "b"),
    ("purchase_rejection", 1, "b"), ("price_increase", 1, "b"),
])
def test_cart_recovery(implementation, monkeypatch, mode, quantity, expected):
    world = CartWorld(mode, quantity=quantity)
    run(implementation, world, monkeypatch)
    assert world.finished and world.bought == [expected]


@pytest.mark.parametrize("reply", [
    "Yes, but not red.", "Only if under 50 credits.",
    {"answer": "Yes.", "condition": "but not red"},
])
def test_conditional_consent(implementation, monkeypatch, reply):
    world = CartWorld(reply=reply)
    run(implementation, world, monkeypatch)
    assert not world.bought


def test_grouped_component_choice(implementation, monkeypatch):
    world = GroupedWorld()
    run(implementation, world, monkeypatch)
    assert world.finished and world.bought == ["b"]


def test_shared_sku_seller_voucher_budget(implementation, monkeypatch):
    world = CoupledWorld()
    run(implementation, world, monkeypatch)
    assert world.finished
    assert world.bought == [
        {"id": "c", "item": "1", "quantity": 1},
        {"id": "c", "item": "2", "quantity": 1},
    ]
    assert world.last_quote["total"] == 60


def test_accepted_unfinished_order_is_not_repeated(implementation, monkeypatch):
    world = AcceptedUnfinishedWorld()
    run(implementation, world, monkeypatch)
    assert world.bought == ["a"]
    assert len([call for call in world.calls if call["name"] == "Finish"]) == 1
