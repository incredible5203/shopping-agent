"""Bind the final shared source gate to unchanged six-source/test bytes."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import re

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def identity(path):
    raw = path.read_bytes()
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def main(label):
    assert re.fullmatch(r"[a-z0-9_-]+", label)
    stdout = OUT / (label + ".out")
    junit = OUT / (label + ".xml")
    binding = OUT / (label + ".json")
    assert not any(path.exists() for path in (stdout, junit, binding))
    sources = [ROOT / "implementations" / family / name
               for family in ("single_precision", "multi_optimizer", "mixed_adaptive")
               for name in ("agent.py", "alternate.py")]
    inputs = sources + sorted((ROOT / "tests").glob("*.py"))
    before = {str(path.relative_to(ROOT)): identity(path) for path in inputs}
    command = ["python3", "-m", "pytest", "-q", "tests/test_r3_recorded_tf6.py",
               "--tb=short", "--junitxml=" + str(junit.relative_to(ROOT)),
               "-o", "junit_family=legacy"]
    policy = {"ORO_PARITY_ARTIFACTS": "0", "PYTHONPATH": "/tmp/oro-private-test-deps",
              "PYTHONDONTWRITEBYTECODE": "1"}
    with stdout.open("wb") as stream:
        code = subprocess.call(command, cwd=ROOT, env={**os.environ, **policy},
                               stdout=stream, stderr=subprocess.STDOUT)
    after = {str(path.relative_to(ROOT)): identity(path) for path in inputs}
    report = {"command": command, "environment": policy, "returncode": code,
              "inputs_before": before, "inputs_after": after,
              "stable_inputs": before == after, "stdout": identity(stdout),
              "junit": identity(junit) if junit.exists() else None}
    binding.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"returncode": code, "stable_inputs": before == after}))
    assert code == 0 and before == after


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", default="common-source-tf6")
    main(parser.parse_args().label)
