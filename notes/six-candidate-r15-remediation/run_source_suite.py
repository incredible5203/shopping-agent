"""Run source behavioral contracts in six authenticated, file-disjoint shards.

Collection is checked twice; every collected node must execute exactly once.
Each process retains raw collection/run output and JUnit results. Test assertions,
fixtures and artifact mode are unchanged. Cache/temp directories are independent.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from _pytest.junitxml import bin_xml_escape


def main():
    root = Path.cwd()
    output = Path(sys.argv[1]).resolve()
    output.mkdir(parents=True, exist_ok=False)
    assert os.environ.get("ORO_PARITY_ARTIFACTS") == "0"
    scratch = Path(tempfile.mkdtemp(prefix="oro-suite-"))

    def collect(paths, label):
        command = [sys.executable, "-m", "pytest", "--collect-only", "-q",
                   "-o", "cache_dir=" + str(scratch / (label + "-cache")), *paths]
        started = time.monotonic()
        with (output / (label + "-collection.log")).open("xb") as handle:
            run = subprocess.run(command, cwd=root, stdout=handle, stderr=subprocess.STDOUT)
        text = (output / (label + "-collection.log")).read_text()
        nodes = [line for line in text.splitlines() if line.startswith("tests/") and "::" in line]
        assert run.returncode == 0 and nodes and len(nodes) == len(set(nodes)), label
        return nodes, {"command": command, "returncode": run.returncode,
                       "elapsed_seconds": time.monotonic() - started, "nodes": len(nodes)}

    # Reuse the R14 source gate selection plus every R14 and R15 file.
    # The post-build gate collects ALL tests.
    paths = [
        'tests/test_active_model_contract.py',
        'tests/test_ken_model_routing.py',
        'tests/test_mixed_alternate_contracts.py',
        'tests/test_mixed_candidate_parity.py',
        'tests/test_mixed_r11_remediation.py',
        'tests/test_mixed_r12_remediation.py',
        'tests/test_mixed_specialization_common.py',
        'tests/test_mixed_specialization_policy.py',
        'tests/test_multi_alternate_contracts.py',
        'tests/test_multi_r11_remediation.py',
        'tests/test_multi_r11_remediation_interfaces.py',
        'tests/test_multi_r12_remediation.py',
        'tests/test_multi_r12_interfaces.py',
        'tests/test_multi_r12_source_ownership_regressions.py',
        'tests/test_multi_r3_remediation.py',
        'tests/test_multi_r5_remediation.py',
        'tests/test_multi_r6_remediation.py',
        'tests/test_multi_r7_remediation.py',
        'tests/test_multi_r8_remediation.py',
        'tests/test_multi_six_remediation.py',
        'tests/test_multi_specialization_common.py',
        'tests/test_multi_specialization_policy.py',
        'tests/test_multi_v2_remediation.py',
        'tests/test_r11_incomplete_inventory_contract.py',
        'tests/test_r13_independent_safety_audit.py',
        'tests/test_single_r11_remediation.py',
        'tests/test_single_r12_remediation.py',
        'tests/test_single_specialization_common.py',
        'tests/test_single_specialization_policy.py',
        'tests/test_six_candidate_r13_mixed_contracts.py',
        'tests/test_six_candidate_r13_mixed_delivery.py',
        'tests/test_six_candidate_r13_mixed_protocol.py',
        'tests/test_six_candidate_r13_mixed_sku.py',
        'tests/test_six_candidate_r13_multi_boundaries.py',
        'tests/test_six_candidate_r13_multi_contingencies.py',
        'tests/test_six_candidate_r13_multi_contracts.py',
        'tests/test_six_candidate_r13_single_acceptance.py',
        'tests/test_six_candidate_r13_single_boundaries.py',
        'tests/test_specialist_candidate_parity.py',
    ]
    paths = sorted(set(paths) | {str(path) for pattern in ("test_six_candidate_r14*.py", "test_six_candidate_r15*.py")
                                 for path in Path("tests").glob(pattern)})
    all_nodes, full_collect = collect(paths, "all")
    groups = {}
    for node in all_nodes:
        groups.setdefault(node.split("::", 1)[0], []).append(node)
    shards = [{"paths": [], "nodes": []} for _ in range(6)]
    for path, nodes in sorted(groups.items(), key=lambda row: (-len(row[1]), row[0])):
        shard = min(shards, key=lambda row: len(row["nodes"]))
        shard["paths"].append(path)
        shard["nodes"].extend(nodes)

    def execute(index):
        shard = shards[index]
        label = "shard-" + str(index)
        nodes, inventory = collect(shard["paths"], label)
        assert sorted(nodes) == sorted(shard["nodes"]), label + " collection drift"
        xml = output / (label + ".xml")
        command = [sys.executable, "-m", "pytest", "-q", "-o",
                   "cache_dir=" + str(scratch / (label + "-cache")),
                   "--basetemp=" + str(scratch / (label + "-temp")),
                   "--junitxml=" + str(xml), *shard["paths"]]
        started = time.monotonic()
        with (output / (label + ".log")).open("xb") as handle:
            run = subprocess.run(command, cwd=root, stdout=handle, stderr=subprocess.STDOUT)
        cases = ET.parse(xml).getroot().findall(".//testcase")
        counts = {"executed": len(cases), "failures": sum(c.find("failure") is not None for c in cases),
                  "errors": sum(c.find("error") is not None for c in cases),
                  "skipped": sum(c.find("skipped") is not None for c in cases)}
        assert counts["executed"] == len(nodes), label + " execution coverage drift"
        expected_cases = []
        for node in nodes:
            prefix, bracket, parameters = node.partition("[")
            parts = prefix.split("::")
            classname = parts[0][:-3].replace("/", ".")
            if len(parts) > 2:
                classname += "." + ".".join(parts[1:-1])
            expected_cases.append((bin_xml_escape(classname),
                                   bin_xml_escape(parts[-1] + bracket + parameters)))
        actual_cases = [(case.get("classname"), case.get("name")) for case in cases]
        assert len(set(expected_cases)) == len(expected_cases), label + " ambiguous JUnit identity"
        assert Counter(actual_cases) == Counter(expected_cases), label + " executed node identity drift"
        record = {"index": index, "collection": inventory, "command": command,
                  "returncode": run.returncode, "elapsed_seconds": time.monotonic() - started,
                  "paths": shard["paths"], "nodes": nodes, "counts": counts,
                  "exact_executed_node_identities": True}
        (output / (label + ".json")).write_text(json.dumps(record, indent=2) + "\n")
        print(json.dumps({key: record[key] for key in ("index", "returncode", "elapsed_seconds", "counts")}), flush=True)
        return record

    with ThreadPoolExecutor(max_workers=6) as executor:
        rows = list(executor.map(execute, range(6)))
    union = [node for row in rows for node in row["nodes"]]
    assert len(union) == len(set(union)) and sorted(union) == sorted(all_nodes)
    report = {"full_collection": full_collect, "full_nodes": all_nodes,
              "file_disjoint": True, "exact_node_union": True,
              "exact_executed_node_identities": all(row["exact_executed_node_identities"] for row in rows), "shards": rows,
              "counts": {key: sum(row["counts"][key] for row in rows)
                         for key in ("executed", "failures", "errors", "skipped")}}
    (output / "suite.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"complete_source_selection": True, "counts": report["counts"], "report": str(output / "suite.json")}), flush=True)
    return 0 if all(row["returncode"] == 0 and not any(row["counts"][key] for key in ("failures", "errors", "skipped")) for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
