"""Reproduce the published static metrics without importing archived agents."""
from __future__ import annotations

import ast
from concurrent.futures import ThreadPoolExecutor
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "independence"
SCRIPTS = {
    "structure": "notes/review-evidence/wesley-probes/round7-5447b8e/independence/fast.py",
    "prompts": "notes/review-evidence/wesley-probes/round7-5447b8e/independence/prompts.py",
    "winners": "notes/review-evidence/wesley-probes/round7-5447b8e/independence/winners_alt.py",
}
LABELS = ("S0", "S1", "M0", "M1", "X0", "X1")


def binding(path: Path) -> dict:
    payload = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest()}


def replay(entry: tuple[str, str]) -> dict:
    name, relative = entry
    process = subprocess.run([sys.executable, relative], cwd=ROOT, capture_output=True)
    stdout, stderr = OUT / (name + ".out"), OUT / (name + ".err")
    stdout.write_bytes(process.stdout)
    stderr.write_bytes(process.stderr)
    expected = ROOT / "notes/review-evidence/wesley-probes/round8-e139b4b/independence" / stdout.name
    return {"script": binding(ROOT / relative), "returncode": process.returncode,
            "stdout": binding(stdout), "stderr": binding(stderr),
            "published_round8_stdout": binding(expected),
            "matches_published_stdout": process.stdout == expected.read_bytes()}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as executor:
        reports = list(executor.map(replay, SCRIPTS.items()))
    inventory = json.loads((ROOT / "miners/six-candidates.json").read_bytes())
    constants = {}
    artifacts = {}
    for label, candidate in zip(LABELS, inventory["candidates"]):
        path = ROOT / candidate["artifact"]
        tree = ast.parse(path.read_bytes())
        constants[label] = {node.value for node in ast.walk(tree)
                            if isinstance(node, ast.Constant)
                            and isinstance(node.value, str) and len(node.value) >= 60}
        artifacts[label] = binding(path)
    intersections = []
    for left, right in itertools.combinations(LABELS, 2):
        shared = constants[left] & constants[right]
        intersections.append({"left": left, "right": right,
                              "identical_distinct_constants_at_least_60_characters": len(shared),
                              "shared_constants": [{"characters": len(value),
                                                    "sha256": hashlib.sha256(value.encode()).hexdigest()}
                                                   for value in sorted(shared)]})
    report = {"schema_version": 1, "artifacts": artifacts, "replays": reports,
              "long_string_intersections": intersections,
              "archived_sources_imported_or_executed": False,
              "scope": "Exact local whole-file AST/string metrics, including unreachable code and non-prompt long constants. Not the server detector, an intent finding, live frequency or submission clearance."}
    (OUT / "replay.json").write_text(json.dumps(report, indent=2) + "\n")
    assert all(r["returncode"] == 0 for r in reports)
    print(json.dumps({"scripts": len(reports),
                      "exact_stdout_matches": sum(r["matches_published_stdout"] for r in reports),
                      "artifact_count": len(artifacts)}))


if __name__ == "__main__":
    main()
