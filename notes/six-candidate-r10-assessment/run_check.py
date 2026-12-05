"""Record one read-only offline assessment command without replacing evidence."""
from __future__ import annotations

import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def bindings():
    record = json.loads((HERE / "before.json").read_text())
    names = {row[key] for row in record["targets"] for key in ("source", "artifact")}
    names.update(("prepare_miners.py", "prepare_six_miners.py", "candidate_structure.py",
                  "review_history.py", "verify_strategy_delivery.py", "miners/six-candidates.json"))
    names.update(str(path.relative_to(ROOT)) for path in HERE.glob("*.py"))
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in sorted(names)}


def main():
    label, *command = sys.argv[1:]
    if command[:1] == ["--"]:
        command = command[1:]
    assert label.replace("-", "").isalnum() and command
    output, log = HERE / (label + ".json"), HERE / (label + ".log")
    assert not output.exists() and not log.exists()
    report = {"command": command, "cwd": str(ROOT), "before": bindings(),
              "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "environment": {key: os.environ.get(key) for key in ("PYTHONDONTWRITEBYTECODE", "PYTHONPATH", "ORO_PARITY_ARTIFACTS")},
              "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    started = time.monotonic()
    with log.open("xb") as handle:
        result = subprocess.run(command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT)
    report.update(returncode=result.returncode, elapsed_seconds=time.monotonic() - started,
                  after=bindings(), log_sha256=hashlib.sha256(log.read_bytes()).hexdigest())
    with output.open("x") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    print(json.dumps({"label": label, "returncode": result.returncode, "inputs_stable": report["before"] == report["after"]}))
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
