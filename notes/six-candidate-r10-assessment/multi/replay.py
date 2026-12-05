"""Read-only published MULTI probe replay; all output stays in this directory."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PROBES = ROOT / "notes/review-evidence/wesley-probes/round16-9130718/multi"


def manifest():
    paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
            for p in paths if p and (ROOT / p).is_file()}


if __name__ == "__main__":
    before = manifest()
    (HERE / "protected-before.json").write_text(json.dumps(before, indent=2) + "\n")
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "ORO_PARITY_ARTIFACTS": "1",
           "ORO_PRIVATE_ROOT": str(ROOT), "PYTHONPATH": "/tmp/oro-private-test-deps",
           "PROBE_RESULTS_DIR": str(HERE)}
    rows = []
    for label, script, extra in [
        ("r16-m5", "r16_m5_nominal_variants.py", {}),
        ("r16-m1", "r16_m1_heldout_current.py", {}),
        ("r16-m2", "r16_m2_dishonest_labels.py", {}),
        ("r16-m3", "r16_m3_recovery.py", {}),
        ("r16-m3-record", "r16_m3_recovery.py", {"MEANING_RECORD": "1"}),
    ]:
        argv = [sys.executable, str(HERE / "safe_launch.py"), str(PROBES / script)]
        started = time.monotonic()
        with (HERE / (label + ".stdout")).open("w") as out, (HERE / (label + ".stderr")).open("w") as err:
            result = subprocess.run(argv, cwd=ROOT, env={**env, **extra}, stdout=out, stderr=err, timeout=600)
        row = {"label": label, "argv": argv, "extra_env": extra,
               "returncode": result.returncode, "seconds": time.monotonic() - started,
               "script_sha256": before[str((PROBES / script).relative_to(ROOT))]}
        rows.append(row)
        print(json.dumps(row), flush=True)
    after = manifest()
    (HERE / "protected-after.json").write_text(json.dumps(after, indent=2) + "\n")
    changed = [p for p in before if before[p] != after.get(p)]
    report = {"head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "runs": rows, "protected_changed": changed, "protected_count": len(before),
              "network": "socket connect/create_connection disabled in each child"}
    (HERE / "replay.json").write_text(json.dumps(report, indent=2) + "\n")
    assert not changed, changed
