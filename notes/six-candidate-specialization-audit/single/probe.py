"""Offline current-artifact specialization traces; no source or policy mutation."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests"))
from test_independent_family_contracts import World, TraceProxy, product


class ShopperProxy(TraceProxy):
    def output(self, payload):
        value = super().output(payload)
        context = json.loads(payload["messages"][-1]["content"])
        if "question" in context and "reply" in context:
            reply = str(context["reply"])
            if reply == "No preference.":
                value.update(answers=[], changes=[], conditions=[], no_preference=True,
                             source_clauses=[{"quote": reply, "kind": "no_preference", "targets": []}])
        return value


def load(slot):
    path = ROOT / "miners/01_single_precision" / slot
    name = "single_specialization_" + slot.replace(".", "_")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module, path


def run(slot, *, n=1, noise=0, optimize=False, approval=False, steps=28, complete=True, order="forward"):
    module, path = load(slot)
    rows = [product(chr(97+i), price=30-i if optimize else 30) for i in range(n)]
    for i, row in enumerate(rows):
        for field in range(noise):
            row["attributes"][f"observed_extra_{field:02}"] = f"value-{i}"
    if order == "reverse":
        rows.reverse()
    world = World(products=rows, optimize=optimize, approval=approval, complete=complete)
    world.shopper = lambda message: "Yes." if message.startswith("May I buy") else "No preference."
    proxy = ShopperProxy("single_precision", world)
    module.ProxyClient = lambda **kwargs: proxy
    episode = world.episode()
    episode["environment"]["policy_view"]["max_steps"] = steps
    events = []
    module.run_episode(episode, telemetry=events)
    return {
        "slot": slot, "artifact_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "parameters": {"n": n, "noise": noise, "optimize": optimize, "approval": approval,
                       "steps": steps, "complete": complete, "order": order},
        "query": world.query, "purchases": world.purchases, "finished": world.finished,
        "environment_steps": len(world.calls), "inference_calls": len(proxy.requests),
        "questions": world.reply_count, "opened": sorted(world.opened),
        "actions": world.calls, "events": events,
        "inference_tasks": [json.loads(p["messages"][-1]["content"]).keys().__iter__().__next__()
                            for p in proxy.requests],
    }


if __name__ == "__main__":
    for key in ("ORO_MINER_MODEL_PIN", "INFERENCE_PROVIDER", "SANDBOX_MODEL"):
        os.environ.pop(key, None)
    cases = [
        ("simple_one", {}), ("simple_eight", {"n": 8}),
        ("simple_eight_tight", {"n": 8, "steps": 5}),
        ("irrelevant_observed_distinctions", {"n": 3, "noise": 3, "approval": True}),
        ("irrelevant_distinctions_tight", {"n": 3, "noise": 3, "approval": True, "steps": 8}),
        ("required_cheapest", {"n": 8, "optimize": True}),
        ("incomplete_cheapest", {"n": 3, "optimize": True, "complete": False}),
    ]
    results = [{"case": name, **run(slot, **kwargs)}
               for slot in ("agent.py", "agent_v1.py") for name, kwargs in cases]
    print(json.dumps({"description": "Scripted synthetic store and inference; action counts are not measured live scores.",
                      "results": results}, indent=2))
