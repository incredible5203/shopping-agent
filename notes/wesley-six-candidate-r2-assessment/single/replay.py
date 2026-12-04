"""Read-only offline replay of Wesley's published single-family probes.

Existing probes, historical implementations, review records and evidence are
never changed. Output goes only to this new assessment directory. This is a
review helper, not a miner and not a live inference experiment.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[3]
PROBES = ROOT / "notes/review-evidence/wesley-probes/round7-5447b8e/single"
OUTPUT = Path(__file__).resolve().parent
NAMES = (
    "q02_tf6_faithful", "q03_new_condition", "q04_semantics", "q04b_parent", "q05_liveness", "q06_compile",
    "q07_routing", "q08b_negated", "q09_order_errors", "q10_nobudget",
    "q12_decline_reason", "r01_residual_isolate", "r02_consent_tails",
    "r03_not_polarity", "r04_parent_facts", "r05_literal_value_check",
    "r06_cart_cost", "r07_nulls_and_caps", "r08_time_and_ranking",
    "r09_status_checks", "r10_member_order_cheapest", "e2e7",
)


def one(name: str, source: bool) -> dict:
    # Preload the original helper, then replace only its current module handles
    # when testing source entrypoints. Historical versions still come from Git.
    launch = """
import importlib.util, pathlib, runpy, sys
probe_root, root, name, source = sys.argv[1:]
sys.path.insert(0, probe_root)
import base7 as b
if source == '1':
    for role, filename in [('S0', 'agent.py'), ('S1', 'alternate.py')]:
        path = pathlib.Path(root) / 'implementations/single_precision' / filename
        module_name = 'assessment_source_' + role
        spec = importlib.util.spec_from_file_location(module_name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        b.AGENTS[role] = module
runpy.run_path(str(pathlib.Path(probe_root) / (name + '.py')), run_name='__main__')
"""
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
                       ORO_PRIVATE_ROOT=str(ROOT),
                       ORO_PUBLIC_ROOT=str(ROOT.parents[1] / "public/oro"))
    dependency_root = Path("/tmp/oro-private-test-deps")
    if dependency_root.is_dir():
        environment["PYTHONPATH"] = str(dependency_root) + os.pathsep + environment.get("PYTHONPATH", "")
    result = subprocess.run(
        [sys.executable, "-c", launch, str(PROBES), str(ROOT), name,
         "1" if source else "0"], cwd=ROOT, env=environment,
        capture_output=True, text=True, timeout=120,
    )
    suffix = ".source.out" if source else ".artifact.out"
    (OUTPUT / (name + suffix)).write_text(result.stdout + result.stderr)
    return {"probe": name, "target": "source" if source else "artifact",
            "returncode": result.returncode, "output": name + suffix}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", action="store_true")
    parser.add_argument("names", nargs="*", choices=NAMES)
    args = parser.parse_args()
    names = args.names or NAMES
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        rows = list(executor.map(lambda name: one(name, args.source), names))
    target = "source" if args.source else "artifact"
    (OUTPUT / (target + "-replay.json")).write_text(json.dumps(rows, indent=2) + "\n")
    for row in rows:
        print(row)
    if any(row["returncode"] != 0 for row in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
