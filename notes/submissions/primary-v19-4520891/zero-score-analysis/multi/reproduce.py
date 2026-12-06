"""Offline mechanism witnesses, not a reconstruction of unavailable live LLM output.

Run with Python's standard library. The submitted artifact and fixture adapter
are read from immutable Git objects. SDK access is replaced by a scripted proxy;
pytest decorators are inert solely to import that fixture adapter without pytest.
No original tests are run, changed or represented as a passing test suite.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[5]
COMMIT = "452089163f19fa14ab5908fdff54bccdbc550e28"
ARTIFACT = "miners/02_multi_optimizer/agent.py"
HELPER = "tests/test_independent_family_contracts.py"
EXPECTED = "b84e1d7dc3e2613e4ce1ea392cf147c0aa4d0478d93f539e2178e80989419abc"


def git_bytes(path):
    return subprocess.check_output(["git", "show", f"{COMMIT}:{path}"], cwd=ROOT)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    for key in ("INFERENCE_PROVIDER", "ORO_MINER_MODEL_PIN", "SANDBOX_MODEL"):
        os.environ.pop(key, None)
    sdk = ModuleType("src.agent.proxy_client")
    def forbidden(*args, **kwargs):
        raise AssertionError("Real SDK/network access is forbidden in this replay")
    sdk.ProxyClient = forbidden
    for name in ("src", "src.agent"):
        sys.modules[name] = ModuleType(name)
    sys.modules["src.agent.proxy_client"] = sdk
    pytest = ModuleType("pytest")
    pytest.fixture = lambda *args, **kwargs: lambda function: function
    pytest.mark = SimpleNamespace(parametrize=lambda *args, **kwargs: lambda function: function)
    sys.modules["pytest"] = pytest
    artifact, helper = git_bytes(ARTIFACT), git_bytes(HELPER)
    assert hashlib.sha256(artifact).hexdigest() == EXPECTED
    results = []
    with tempfile.TemporaryDirectory(prefix="oro-zero-multi-offline-") as temporary:
        folder = Path(temporary)
        (folder / "agent.py").write_bytes(artifact)
        fixture_path = folder / "fixture_sandbox/private/oro/tests/fixtures.py"
        fixture_path.parent.mkdir(parents=True)
        fixture_path.write_bytes(helper)
        fixtures = load("zero_multi_fixture_adapter", fixture_path)
        miner = load("zero_multi_frozen_v19", folder / "agent.py")
        for scenario in ("valid_scripted_control", "incomplete_compilation", "missing_read_and_message_actions"):
            world = fixtures.World()
            def mutate(contract):
                if scenario == "incomplete_compilation":
                    contract["complete"] = False
                elif scenario == "missing_read_and_message_actions":
                    contract["actions"] = [a for a in contract["actions"] if a["role"] not in {"detail", "message"}]
            proxy = fixtures.TraceProxy("multi_optimizer", world, compiled_mutator=mutate)
            miner.ProxyClient = lambda **options: proxy
            telemetry = []
            dialogue = miner.run_episode(world.episode(), telemetry=telemetry)
            terminal = [call for call in world.calls if call["name"] == "Finish"]
            repairs = []
            for request in proxy.requests:
                context = json.loads(request["messages"][-1]["content"])
                if context.get("repair"):
                    repairs.append(context["repair"])
            row = {"scenario": scenario, "scripted_model_replies": len(proxy.requests),
                   "environment_calls": copy.deepcopy(world.calls), "dialogue_rows": len(dialogue),
                   "terminal_action_count": len(terminal), "repair_diagnostics": repairs,
                   "final_telemetry": telemetry[-1] if telemetry else None,
                   "transport_success_events": sum(r.get("event") == "inference" and r.get("outcome") == "successful" for r in telemetry)}
            if scenario == "valid_scripted_control":
                assert len(world.calls) == 3 and len(terminal) == 1
            elif scenario == "incomplete_compilation":
                assert not world.calls and len(proxy.requests) == 2 and not dialogue
                assert repairs[0]["detail"] == "request compilation is incomplete"
                assert row["transport_success_events"] == 2
            else:
                assert len(world.calls) == 2 and all(call["name"] == "FindItems" for call in world.calls)
                assert not terminal and row["final_telemetry"]["reason"] == "no verified feasible basket"
            results.append(row)
    print(json.dumps({"scope": "offline synthetic mechanisms; live model replies unavailable",
                      "artifact_commit": COMMIT, "artifact_sha256": EXPECTED,
                      "fixture_sha256": hashlib.sha256(helper).hexdigest(), "cases": results}, indent=2))


if __name__ == "__main__":
    main()
