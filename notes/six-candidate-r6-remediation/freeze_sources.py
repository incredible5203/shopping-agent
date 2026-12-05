"""Freeze exact final sources and passing source-gate evidence before builds."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def record(path):
    payload = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest()}


def bound_gate(path, binding_path):
    binding = json.loads(binding_path.read_bytes())
    assert binding["environment"]["ORO_PARITY_ARTIFACTS"] == "0"
    assert binding["environment"]["PYTHONDONTWRITEBYTECODE"] == "1"
    assert binding["environment"]["PYTHONPATH"] == "/tmp/oro-private-test-deps"
    if "inputs_before" in binding:
        assert binding["inputs_before"] == binding["inputs_after"]
        assert binding.get("stable_inputs", binding.get("inputs_unchanged_during_gate")) is True
        assert binding.get("returncode", binding.get("exit_code")) == 0
        inputs = binding["inputs_before"]
        junit = binding["junit"]
        stdout = binding["stdout"]
    else:
        # MULTI's final record supplements its real pre-run inventory.
        assert binding["inputs_unchanged_during_gate"] is True
        assert binding["mode"] == "source" and binding["passed"] == binding["tests"]
        assert binding["failures"] == binding["errors"] == binding["skipped"] == 0
        inputs = binding["inputs"]
        assert inputs == json.loads((binding_path.parent / "final-before.json").read_bytes())
        junit = binding["outputs"][path.name]
        stdout = binding["outputs"][path.with_suffix(".out").name]
    for candidate, claimed in inputs.items():
        actual = record(ROOT / candidate)
        assert {k: actual[k] for k in ("bytes", "sha256")} == {k: claimed[k] for k in ("bytes", "sha256")}
    for actual_path, claimed in ((path, junit), (path.with_suffix(".out"), stdout)):
        actual = record(actual_path)
        assert {k: actual[k] for k in ("bytes", "sha256")} == {k: claimed[k] for k in ("bytes", "sha256")}
    assert binding.get("command"), "Record the actual source-gate invocation."
    return inputs


def main(gates, bindings, preflight_name):
    destination = OUT / "source-freeze.json"
    assert not destination.exists(), "Preserve the previous freeze before a justified rerun."
    preflight_path = (OUT / preflight_name).resolve()
    assert preflight_path.is_relative_to(OUT)
    preflight = json.loads(preflight_path.read_bytes())
    assert preflight["valid"] and len(preflight["candidates"]) == 6
    sources = []
    for candidate in preflight["candidates"]:
        actual = record(ROOT / candidate["path"])
        assert actual["bytes"] == candidate["preflight"]["bytes"] < 900000
        assert actual["sha256"] == candidate["preflight"]["sha256"]
        assert candidate["inference_model_policy_ast_unchanged"]
        sources.append(actual)
    assert len({row["sha256"] for row in sources}) == 6
    records = []
    covered = set()
    executed_families = set()
    family_modules = {"test_single_r6_remediation": "single_precision",
                      "test_multi_r6_remediation": "multi_optimizer",
                      "test_mixed_r6_remediation": "mixed_adaptive"}
    assert len(gates) == len(bindings) and len(set(gates)) == len(gates)
    for name, binding_name in zip(gates, bindings):
        path = (ROOT / name).resolve()
        binding_path = (ROOT / binding_name).resolve()
        assert path.is_relative_to(OUT) and binding_path.is_relative_to(OUT)
        inputs = bound_gate(path, binding_path)
        covered.update(inputs)
        tree = ET.parse(path).getroot()
        suites = tree.findall("testsuite") if tree.tag == "testsuites" else [tree]
        totals = {key: sum(int(suite.get(key, "0")) for suite in suites)
                  for key in ("tests", "failures", "errors", "skipped")}
        assert totals["tests"] > 0
        assert totals["failures"] == totals["errors"] == totals["skipped"] == 0
        executed_modules = {case.get("classname", "").split(".")[-1]
                            for case in tree.iter("testcase")}
        bound_families = []
        for module, family in family_modules.items():
            required = {"tests/" + module + ".py",
                        "implementations/" + family + "/agent.py",
                        "implementations/" + family + "/alternate.py"}
            if module in executed_modules and required <= set(inputs):
                executed_families.add(family)
                bound_families.append(family)
        records.append({"junit": record(path), "binding": record(binding_path),
                        "gated_inputs": sorted(inputs), "executed_bound_families": sorted(bound_families),
                        "totals": totals})
    assert len(records) >= 4
    assert executed_families == set(family_modules.values()), "Each new R6 module must actually run under a gate bound to both matching sources and that new test."
    tests = [record(ROOT / "tests" / name) for name in
             ("test_single_r6_remediation.py", "test_multi_r6_remediation.py",
              "test_mixed_r6_remediation.py")]
    assert {row["path"] for row in sources + tests} <= covered
    payload = {"frozen_at_utc": datetime.now(timezone.utc).isoformat(),
               "starting_commit": "cdfa78b946406d4d9f07f0a38734bb13f665d81a",
               "sources": sorted(sources, key=lambda row: row["path"]),
               "new_tests": tests, "source_preflight": record(preflight_path),
               "source_gates": records,
               "scope": "Final standalone sources after passing family and shared source gates. Family gates overlap and are not additive. Published review material is development evidence; no future unseen corpus inspected. Committed-input builds and whole generated-artifact acceptance follow."}
    destination.write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps({"sources": 6, "new_test_modules": 3,
                      "passing_source_gates": len(records)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gate", action="append", required=True,
                        help="Passing final source-gate JUnit path relative to the repository.")
    parser.add_argument("--binding", action="append", required=True,
                        help="Matching invocation/input/output hash record, in gate order.")
    parser.add_argument("--preflight", default="source-preflight-final.json")
    args = parser.parse_args()
    main(args.gate, args.binding, args.preflight)
