"""Compare a delivered error with a delivered nonterminal refusal wrapper.

Synthetic current-source controller probes, not a replay of a sealed task or
a measurement of real model extraction. Only our miners and offline fixtures
are executed. The wrapper shape is observed in released REIGN feedback.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from round4_cart_world import CartWorld, StockProxy, cart_contract
from test_mixed_round4_remediation import CartWorld as MixedWorld, ScriptedProxy


OUTPUT = Path(__file__).with_name("nonterminal-refusal-probe.json")
REFUSAL = {"observation": {"success_flag": True}, "refusal": [
    "The selected product is no longer in stock. Recheck the cart and choose an eligible alternative."
]}


class RefusalWorld(CartWorld):
    def respond(self, envelope):
        result = super().respond(envelope)
        if isinstance(result.get("observation"), dict) and result["observation"].get("error"):
            result["observation"] = copy.deepcopy(REFUSAL)
            self.observations[-1] = copy.deepcopy(result["observation"])
            self.results[-1] = copy.deepcopy(result)
        return result


class MixedRefusalWorld(MixedWorld):
    def respond(self, envelope):
        result = super().respond(envelope)
        if isinstance(result.get("observation"), dict) and result["observation"].get("error"):
            result["observation"] = copy.deepcopy(REFUSAL)
            self.responses[-1] = copy.deepcopy(result)
        return result


def load(family):
    path = ROOT / "implementations" / family / "agent.py"
    name = "refusal_research_" + family
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module, hashlib.sha256(path.read_bytes()).hexdigest()


def run():
    rows = []
    for family in ("single_precision", "multi_optimizer", "mixed_adaptive"):
        for shape in ("error_control", "nonterminal_refusal"):
            module, source_hash = load(family)
            if family == "mixed_adaptive":
                world = (MixedRefusalWorld if shape == "nonterminal_refusal" else MixedWorld)("purchase_rejection")
                proxy = ScriptedProxy(world)
            else:
                world = (RefusalWorld if shape == "nonterminal_refusal" else CartWorld)("purchase_rejection")
                proxy = StockProxy(family, world, compiled_mutator=lambda contract: cart_contract(family, world, contract))
            finish = next(tool["function"] for tool in world.tools if tool["function"]["name"] == "Finish")
            finish["description"] += " A refusal list means no order was placed; a refusal leaves the session open. Only finished:true ends it."
            telemetry = []
            with patch.dict(os.environ, {}, clear=True), patch.object(module, "ProxyClient", lambda **options: proxy):
                module.run_episode(world.episode(), telemetry=telemetry)
            successes = world.bought if family == "mixed_adaptive" else world.successful_orders
            requests = world.requests if family == "mixed_adaptive" else proxy.requests
            rows.append({
                "family": family, "shape": shape, "source_sha256": source_hash,
                "finished": world.finished, "successful_orders": successes,
                "failed_order_attempts": world.failed_orders, "environment_steps": len(world.calls),
                "inference_attempts": len(requests), "actions": world.calls,
                "blocked": [event for event in telemetry if event.get("event") in {"blocked", "episode"}],
            })
            if shape == "error_control":
                assert world.finished and successes, family + " existing error recovery control regressed"
    return {
        "scope": "Scripted current-controller comparison, not live inference or a full reproduction of the real feedback episode.",
        "actual_shape_source": "winners/agents/06b105ae-7172-74b7-8000-55560959112a/feedback/28149fcc-e67b-427d-8ba2-6786fcf36959.json /interaction/44/calls/0/observation",
        "shape_note": "Synthetic stock wording replaces the real price/withdrawal prose to isolate action-result handling. finished:false is a declared fixture contract, not reconstructed transport from feedback.",
        "results": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args()
    result = run()
    if arguments.check:
        assert json.loads(OUTPUT.read_text()) == result, "Saved controller probe differs from its inputs"
    else:
        OUTPUT.write_text(json.dumps(result, indent=2, default=str) + "\n")
    print(json.dumps([{key: row[key] for key in ("family", "shape", "finished", "environment_steps", "inference_attempts", "successful_orders")} for row in result["results"]], indent=2))
