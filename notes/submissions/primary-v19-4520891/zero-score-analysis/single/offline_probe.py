"""Probe immutable submitted SINGLE code with no network or paid inference.

These are boundary reproductions, not replayed provider answers. The observation
is copied from an actual public feedback receipt. The policy wrapper and model
answers are explicitly synthetic because public feedback omits those inputs.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types


REPO = Path(__file__).resolve().parents[5]
COMMIT = "452089163f19fa14ab5908fdff54bccdbc550e28"
ARTIFACT = "miners/01_single_precision/agent.py"
EXPECTED_SHA256 = "05d0da80be7d67033d30c30a3202892c755c4b1fdcd7cf53f0aa818a7bcea3b5"
ANALYSIS = Path(__file__).resolve().parents[1]


class NoNetworkProxy:
    def __init__(self, *, timeout=40, max_retries=1):
        self.timeout = timeout

    def post(self, *args, **kwargs):
        raise AssertionError("Network/inference calls are forbidden in this probe")

    post_verbose = post


def load_frozen():
    source = subprocess.check_output(
        ["git", "show", f"{COMMIT}:{ARTIFACT}"], cwd=REPO
    )
    assert hashlib.sha256(source).hexdigest() == EXPECTED_SHA256
    proxy = types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient = NoNetworkProxy
    sys.modules["src"] = types.ModuleType("src")
    sys.modules["src.agent"] = types.ModuleType("src.agent")
    sys.modules["src.agent.proxy_client"] = proxy
    with tempfile.TemporaryDirectory(prefix="oro-frozen-single-") as temporary:
        path = Path(temporary) / "agent.py"
        path.write_bytes(source)
        spec = importlib.util.spec_from_file_location("frozen_single_probe", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    return module


class IncompleteCompiler:
    """Explicitly synthetic unaccepted semantic outputs, not live LLM output."""
    def __init__(self):
        self.calls = 0

    def extract(self, proxy, task, data, deadline, emit, **kwargs):
        self.calls += 1
        return {"complete": False, "items": [], "tools": []}


def data_for(goal):
    # This descriptor preserves the observed name and argument, while its
    # description/parameter schema are synthetic and provide no live witness.
    return {
        "environment": {
            "binding": {},
            "policy_view": {
                "query": goal,
                "max_steps": 38,
                "tools": [{"function": {
                    "name": "find_goods",
                    "description": "Search for products matching a supplied phrase.",
                    "parameters": {
                        "type": "object",
                        "properties": {"free_search_for": {"type": "string"}},
                        "required": ["free_search_for"],
                    },
                }}],
            },
        },
    }


def main():
    module = load_frozen()
    episode = "08713c8c-3761-4894-8fd8-f390eb8925d0"
    receipt = json.loads((ANALYSIS / "raw/free/feedback" / (episode + ".json")).read_text())
    feedback = receipt["response"]
    problems = json.loads((ANALYSIS / "raw/free/problems.json").read_text())["response"]
    goal = next(row["goal_text"] for row in problems["qualifying_tasks"]
                if row["task_id"] == feedback["task_id"])
    source_call = feedback["interaction"][0]["calls"][0]
    observation = copy.deepcopy(source_call["observation"])

    telemetry = []
    compiler = IncompleteCompiler()
    machine = module.VerificationFSM(data_for(goal), compiler, telemetry)
    dialogue = machine.run()
    assert dialogue == [] and machine.step == 0 and compiler.calls == 2
    assert telemetry[-1]["reason"] == "request_compilation_failed"

    observation_cases = []
    for label, extracted in [
        ("synthetic_missing_model_record_bindings", {}),
        ("synthetic_grounded_actual_record_bindings", {"records": [
            {"path": ["listings_set", index], "id_path": ["id"],
             "title_path": ["name"], "category_path": ["aisle_name"],
             "price_path": ["price"], "stock_path": ["stock_ok"]}
            for index in range(len(observation["listings_set"]))
        ]}),
    ]:
        observer = module.VerificationFSM(data_for(goal), IncompleteCompiler(), [])
        observer.step = 1
        observer.sources[1] = {"role": "search", "tool": "find_goods",
                               "args": copy.deepcopy(source_call["args"])}
        observer.extract = lambda *args, value=extracted, **kwargs: copy.deepcopy(value)
        observer.observe(copy.deepcopy(observation), {"name": "find_goods"}, "search")
        observation_cases.append({"case": label, "discovered_count": len(observer.discovered),
                                  "discovered_ids": sorted(observer.discovered)})
    assert observation_cases[0]["discovered_count"] == 0
    assert observation_cases[1]["discovered_count"] == 4
    print(json.dumps({
        "artifact_commit": COMMIT, "artifact_path": ARTIFACT,
        "artifact_sha256": EXPECTED_SHA256,
        "network_calls": 0, "paid_inference_calls": 0,
        "actual_observation_episode": episode,
        "source_policy_schema": "unavailable; synthetic wrapper is not a live contract witness",
        "compile_case": {"provider_answers": "synthetic complete:false",
                         "model_calls": compiler.calls, "environment_steps": machine.step,
                         "returned_dialogue": dialogue, "last_event": telemetry[-1]},
        "observation_cases": observation_cases,
        "causal_limit": "Shows reachable failure boundaries, not which missing private model outputs caused the live stops.",
    }, indent=2))


if __name__ == "__main__":
    main()
