"""Matched task/control traces of four current specialists; all inference scripted."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
import test_independent_family_contracts as F


def run(family, slot, label, params):
    folder = F.DIRECTORIES[family]
    path = ROOT / "miners" / folder / slot
    name = "matched_specialization_" + family + slot.replace(".", "_")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    optimize = params.get("optimize", False)
    rows = [F.product(f"p{i:02}", price=30-i if optimize else 30) for i in range(8)]
    world = F.World(products=rows, optimize=optimize, approval=False)
    proxy = F.TraceProxy(family, world)
    module.ProxyClient = lambda **kwargs: proxy
    episode = world.episode()
    episode["environment"]["policy_view"]["max_steps"] = params.get("steps", 28)
    events = []
    failure = None
    try:
        module.run_episode(episode, telemetry=events)
    except Exception as exc:
        failure = repr(exc)
    expected_ids = {row["id"] for row in rows} if not optimize else {"p07"}
    order_lines = []
    for order in world.purchases:
        order_lines.extend(order.get("lines", [order]))
    correct = (world.finished and len(world.purchases) == 1
               and len(order_lines) == 1
               and order_lines[0]["id"] in expected_ids
               and order_lines[0].get("quantity", 1) == 1)
    return {"case": label, "family": family, "slot": slot,
            "artifact_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "parameters": params, "query": world.query, "purchases": world.purchases,
            "finished": world.finished, "correct_completion": correct,
            "expected_product_ids": sorted(expected_ids),
            "environment_steps": len(world.calls), "inference_calls": len(proxy.requests),
            "questions": world.reply_count, "opened": sorted(world.opened),
            "actions": world.calls, "events": events, "failure": failure}


def main():
    for key in ("ORO_MINER_MODEL_PIN", "INFERENCE_PROVIDER", "SANDBOX_MODEL"):
        os.environ.pop(key, None)
    cases = [("one_hard_property", {}), ("one_hard_property_tight", {"steps": 5}),
             ("explicit_cheapest", {"optimize": True}),
             ("explicit_cheapest_tight", {"optimize": True, "steps": 9})]
    results = [run(family, slot, label, copy.deepcopy(params))
               for family in F.FAMILIES for slot in ("agent.py", "agent_v1.py")
               for label, params in cases]
    print(json.dumps({"scope": "Same source requests, tools, catalogs, budgets and scripted semantic truth; protocol adapters differ. Not a live score, language-accuracy or billed-cost benchmark.",
                      "results": results}, indent=2, default=str))


if __name__ == "__main__":
    main()
