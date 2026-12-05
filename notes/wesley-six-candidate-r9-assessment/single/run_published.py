"""Read-only replay of the published R15 SINGLE probes, saving fresh evidence."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parents[2]
PROBES = PRIVATE / "notes/review-evidence/wesley-probes/round15-5ae4be8/single"
NAMES = [
    "r15_s3_heldout_property.py",
    "r15_s3c_heldout_property_reworded.py",
    "r15_s2_heldout_budget.py",
    "r15_s1c_heldout_replies_reworded.py",
    "r15_s4c_dishonest_labels_reworded.py",
]
env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", ORO_PARITY_ARTIFACTS="1")
env["PYTHONPATH"] = "/tmp/oro-private-test-deps" + (":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
rows = []
for name in NAMES:
    started = time.monotonic()
    command = [sys.executable, str(PROBES / name)]
    result = subprocess.run(command, cwd=PRIVATE, env=env, capture_output=True, timeout=180)
    out = HERE / (name.removesuffix(".py") + ".fresh.stdout")
    err = HERE / (name.removesuffix(".py") + ".fresh.stderr")
    out.write_bytes(result.stdout)
    err.write_bytes(result.stderr)
    row = {"command": command, "cwd": str(PRIVATE), "exit_code": result.returncode,
           "elapsed_seconds": round(time.monotonic() - started, 3),
           "script_sha256": hashlib.sha256((PROBES / name).read_bytes()).hexdigest(),
           "stdout": str(out.relative_to(PRIVATE)), "stderr": str(err.relative_to(PRIVATE)),
           "stdout_sha256": hashlib.sha256(result.stdout).hexdigest(),
           "stderr_sha256": hashlib.sha256(result.stderr).hexdigest()}
    rows.append(row)
    print(json.dumps(row), flush=True)
    if result.returncode:
        print(result.stderr.decode(errors="replace"), flush=True)
(HERE / "published-invocations.json").write_text(json.dumps(rows, indent=2) + "\n")
