"""Offline current-artifact specialization audit; no provider/network calls.

Existing scripted worlds decide tool proposals. These traces measure controller
overhead and exposed policy/context, not natural-language extraction or score.
"""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests"))
from test_mixed_round4_remediation import CartWorld, ScriptedProxy, record
from test_mixed_alternate_contracts import TransactionProxy, converted
from test_mixed_semantic_update import CoupledWorld


def load(filename):
    target = ROOT / "miners/03_mixed_adaptive" / filename
    spec = importlib.util.spec_from_file_location("specialization_mixed_" + filename.replace(".", "_"), target)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module, target


def run(filename, name, factory):
    module, target = load(filename)
    world = factory()
    proxy = ScriptedProxy if filename == "agent.py" else TransactionProxy
    module.ProxyClient = lambda **kwargs: proxy(world)
    telemetry = []
    dialogue = module.run_episode(world.episode(), telemetry=telemetry)
    contexts = []
    for request in world.requests:
        contexts.append(json.loads(request["messages"][-1]["content"]))
    return {
        "target": str(target.relative_to(ROOT)),
        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        "identity": module.IMPLEMENTATION_ID,
        "fixture": name,
        "finished": world.finished,
        "bought": copy.deepcopy(world.bought),
        "environment_steps": len(world.calls),
        "inference_requests": len(world.requests),
        "all_nonthinking": all(request["reasoning"] == module.InferenceModelPolicy.OPENROUTER_CONTROLS[request["model"]] for request in world.requests),
        "actions": copy.deepcopy(world.calls),
        "context_policy": [{key: value for key, value in context.items() if key in {"family", "work_order", "initial_sample_target", "sampling_now", "phase", "recovery", "profile", "store", "steps_left", "reserve"}} for context in contexts],
        "telemetry": telemetry,
        "dialogue_count": len(dialogue),
    }


def profile_reobservation():
    primary, _ = load("agent.py")
    alternative, _ = load("agent_v1.py")
    first = record(id="a", attributes={"color": "red", "surface": "A"})
    second = record(id="a", attributes={"color": "red", "surface": "B"})
    profile = primary.StoreProfile()
    profile.ingest(first, role="detail", source="initial", args={"id": "a"})
    assert profile.set_label("a", "observed_A", ["surface"])
    primary_before = profile.summary()
    profile.ingest(second, role="detail", source="changed", args={"id": "a"})
    world = CartWorld()
    workflow = alternative.TransactionWorkflow(world.episode()["environment"]["policy_view"])
    proposal = converted(world, workflow.snapshot())
    workflow.install(proposal)
    interface = next(row for row in workflow.interfaces if row["effect"] == "inspect")
    action = {"tool": interface["tool"], "args": {"id": "a"}}
    workflow.observe(action, interface, first, False)
    workflow.install({"profile": [{"id": "a", "label": "observed_A", "fields": ["surface"]}]})
    alternative_before = workflow.snapshot()["profile"]
    workflow.observe(action, interface, second, False)
    return {"scope": "direct actual runtime observation/profile paths; not an agent_main completion test", "primary_before": primary_before, "primary_after": profile.summary(), "alternative_before": alternative_before, "alternative_after": workflow.snapshot()["profile"], "alternative_saved_label": workflow.profile_labels["a"], "alternative_latest_attributes": workflow.listings[("a", "")]["attributes"]}


if __name__ == "__main__":
    for key in ("INFERENCE_PROVIDER", "ORO_MINER_MODEL_PIN", "SANDBOX_MODEL"):
        os.environ.pop(key, None)
    cases = [
        ("ordinary_cart", lambda: CartWorld()),
        ("insertion_stockout", lambda: CartWorld("cart_stockout")),
        ("postapproval_stockout", lambda: CartWorld("after_approval")),
        ("coupled_shared_sku_seller_voucher", CoupledWorld),
    ]
    print(json.dumps({"method": __doc__, "runs": [run(filename, name, factory) for filename in ("agent.py", "agent_v1.py") for name, factory in cases], "profile_reobservation": profile_reobservation()}, indent=2, ensure_ascii=False))
