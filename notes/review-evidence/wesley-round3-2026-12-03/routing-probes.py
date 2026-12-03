"""Reproduce round-3 routing findings against the three current bundles offline.

Only current submission modules and test fixture helpers are imported. Every
inference/environment call is answered by RecordingProxy in memory. Nothing
from winners/ or frozen baselines is loaded. Run in the offline test environment.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests"))
from test_mining_runtime import episode, plan, record  # noqa: E402


FILES = [
    ROOT / "miners/01_single_precision/agent.py",
    ROOT / "miners/02_multi_optimizer/agent.py",
    ROOT / "miners/03_mixed_adaptive/agent.py",
]


class RecordingProxy:
    """Use the production verbose interface without any transport or real world."""

    def __init__(self, *, first_error=None, actor_error=None, stop_after=1):
        self.first_error = first_error
        self.actor_error = actor_error
        self.stop_after = stop_after
        self.requests = []
        self.environment_calls = []
        self.timeout = 45

    def post_verbose(self, path, *, json_data):
        if path == "/environment/call":
            return SimpleNamespace(data=self.post(path, json_data=json_data), error=None)
        assert path == "/inference/chat/completions"
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        is_actor = bool(payload.get("tools"))
        status = self.first_error if len(self.requests) == 1 else None
        if is_actor and payload["model"].startswith("anthropic/"):
            status = self.actor_error
        if status:
            return SimpleNamespace(data=None, error={"status": status})
        if is_actor:
            message = {"tool_calls": [{"id": "offline", "type": "function", "function": {"name": "ReadItem", "arguments": json.dumps({"id": "a"})}}]}
        else:
            message = {"content": json.dumps(plan())}
        return SimpleNamespace(data={"choices": [{"message": message}], "usage": {"cost": 0, "prompt_tokens": 30, "completion_tokens": 10}}, error=None)

    def post(self, path, *, json_data):
        assert path == "/environment/call"
        self.environment_calls.append(copy.deepcopy(json_data))
        return {"observation": record(), "finished": len(self.environment_calls) >= self.stop_after}


def load_bundle(path, index):
    name = "round3_current_bundle_" + str(index)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def exercise(module, *, pin=None, provider="openrouter", first_error=None, actor_error=None, stop_after=1):
    proxy = RecordingProxy(first_error=first_error, actor_error=actor_error, stop_after=stop_after)
    events = []
    data = episode()
    data["environment"]["policy_view"]["max_steps"] = 40
    with patch.dict(os.environ, {}, clear=False):
        os.environ["INFERENCE_PROVIDER"] = provider
        os.environ.pop("SANDBOX_MODEL", None)
        if pin is not None:
            os.environ["SANDBOX_MODEL"] = pin
        with patch.object(module, "ProxyClient", lambda **kwargs: proxy), patch.object(module, "time", SimpleNamespace(monotonic=lambda: 0.0, sleep=lambda seconds: None)):
            dialogue = module.run_episode(data, module.BUILD_FAMILY, telemetry=events)
    return {
        "environment_calls": len(proxy.environment_calls),
        "dialogue_rows": len(dialogue),
        "requests": [{"model": p["model"], "shape": "actor" if p.get("tools") else "planner"} for p in proxy.requests],
        "configuration_outcomes": [e for e in events if e.get("outcome") == "inference_configuration_unresolved"],
    }


def account_cases(module):
    output = []
    for label, result in [("transport_no_body", None), ("error_429", {"error": {"code": 429}}), ("successful_missing_cost", {"choices": [{"message": {"content": "{}"}}]}), ("successful_zero_cost", {"choices": [{"message": {"content": "{}"}}], "usage": {"cost": 0}})]:
        with patch.dict(os.environ, {"INFERENCE_PROVIDER": "openrouter"}, clear=False):
            os.environ.pop("SANDBOX_MODEL", None)
            policy = module.InferenceModelPolicy()
            before = policy.candidates("interpretation", finishing=False)
            policy.account(policy.LIGHT, result)
            output.append({"case": label, "before": before, "after": policy.candidates("interpretation", finishing=False), "cost_unknown_calls": policy.cost_unknown_calls})
    return output


def main():
    results = []
    for index, path in enumerate(FILES):
        original = path.read_bytes()
        module = load_bundle(path, index)
        row = {"path": str(path.relative_to(ROOT)), "bytes": len(original), "sha256": hashlib.sha256(original).hexdigest()}
        row["M1_local_default"] = exercise(module, pin="deepseek-ai/DeepSeek-V3.2-TEE")
        row["M2_wrong_provider"] = exercise(module, provider="chutes")
        row["PIN_approved_first_503"] = exercise(module, pin=module.InferenceModelPolicy.LIGHT, first_error=503)
        row["NO_PIN_first_503"] = exercise(module, first_error=503)
        row["M3_accounting"] = account_cases(module)
        row["M4_actor_400_then_planner"] = exercise(module, actor_error=400, stop_after=8)
        assert row["M1_local_default"]["environment_calls"] == 0
        assert row["M1_local_default"]["requests"] == []
        assert row["M2_wrong_provider"]["environment_calls"] == 0
        assert {p["model"] for p in row["PIN_approved_first_503"]["requests"]} == {module.InferenceModelPolicy.LIGHT}
        assert row["NO_PIN_first_503"]["requests"][:2] == [{"model": module.InferenceModelPolicy.LIGHT, "shape": "planner"}, {"model": module.InferenceModelPolicy.FALLBACK, "shape": "planner"}]
        assert [p["cost_unknown_calls"] for p in row["M3_accounting"]] == [1, 1, 1, 0]
        planners = [p for p in row["M4_actor_400_then_planner"]["requests"] if p["shape"] == "planner"]
        assert planners[0]["model"] == module.InferenceModelPolicy.LIGHT
        assert len(planners) > 1 and all(p["model"] == module.InferenceModelPolicy.FALLBACK for p in planners[1:])
        assert path.read_bytes() == original
        results.append(row)
    print(json.dumps({"method": "Offline scripted verbose proxy; current bundles only; no live inference, wallet, network, practice world, frozen baseline or winner source execution.", "results": results}, indent=2))


if __name__ == "__main__":
    main()
