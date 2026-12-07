"""Replay audited SINGLE planning controls without editing miners or old outputs."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--output", type=Path, required=True)
    output = args.parse_args().output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    own = Path(__file__).resolve().parent
    repo = own.parents[2]
    anthony = repo / "notes/review-evidence/anthony-probes/r16-497a90f0/single"
    kevin = repo / "notes/review-evidence/kevin-probes/r16-497a90f0/review-single"
    temp = Path(tempfile.mkdtemp(prefix="oro-r16-single-replay-"))
    for folder in ("controls", "submitted", "single", "review-single/probes", "review-single/old"):
        (temp / folder).mkdir(parents=True, exist_ok=True)
    pins = [
        ("497a90f0", "miners/01_single_precision/agent.py", "controls/S0current.py", "13ac3680eda8"),
        ("497a90f0", "miners/01_single_precision/agent_v1.py", "controls/S1current.py", "1bd6938830b7"),
        ("4520891", "miners/01_single_precision/agent.py", "submitted/01_single_precision.agent.py", "05d0da80be7d"),
        ("62b7640", "miners/01_single_precision/agent.py", "review-single/old/S0_v18.py", "ae0c8764"),
        ("62b7640", "miners/01_single_precision/agent_v1.py", "review-single/old/S1_v16.py", "4265d887"),
        ("4520891", "miners/01_single_precision/agent.py", "review-single/old/S0_sub.py", "05d0da80be7d"),
    ]
    inventory = []
    for commit, path, target, expected in pins:
        raw = subprocess.check_output(["git", "show", f"{commit}:{path}"], cwd=repo)
        sha = hashlib.sha256(raw).hexdigest()
        assert sha.startswith(expected), (target, sha)
        (temp / target).write_bytes(raw)
        inventory.append({"git": f"{commit}:{path}", "sha256": sha, "bytes": len(raw)})
    for name in ("llib.py", "a04_compile_deviations.py", "a05_live_signature.py", "a06_post_compile.py", "a07_reply_templates.py"):
        source = (anthony / name).read_text()
        if name == "llib.py":
            for old, target in (("agent.py", "S0current.py"), ("agent_v1.py", "S1current.py")):
                source = source.replace(f'MINERS / "{old}"', "Path(" + repr(str(temp / "controls" / target)) + ")")
        (temp / "single" / name).write_text(source)
    for name in ("lib16.py", "live16.py", "goals16.py", "probes/r16_gates.py", "probes/r16_gates2.py", "probes/fresh16.py", "probes/r16_quote_control.py", "probes/live_indiff.py"):
        source = (kevin / name).read_text().replace(str(kevin), str(temp / "review-single"))
        if name == "lib16.py":
            for old, target in (("agent.py", "S0current.py"), ("agent_v1.py", "S1current.py")):
                source = source.replace(f'PRIV + "/miners/01_single_precision/{old}"', repr(str(temp / "controls" / target)))
        (temp / "review-single" / name).write_text(source)
    env = {**os.environ, "PYTHONPATH": "/tmp/oro-private-test-deps", "PYTHONDONTWRITEBYTECODE": "1"}
    commands = [(temp / "single" / name, []) for name in ("a04_compile_deviations.py", "a05_live_signature.py", "a06_post_compile.py", "a07_reply_templates.py")]
    commands += [(temp / "review-single/probes" / name, []) for name in ("r16_gates2.py", "r16_quote_control.py", "live_indiff.py")]
    commands += [(own / "focused-unit-probe.py", [str(temp / "single")])]
    results = []
    for script, extra in commands:
        run = subprocess.run(["python3", "-B", str(script), *extra], cwd=temp, env=env, capture_output=True, text=True)
        for kind, body in (("stdout", run.stdout), ("stderr", run.stderr)):
            with (output / f"{script.stem}.{kind}.txt").open("x") as handle:
                handle.write(body)
        results.append({"script": script.name, "returncode": run.returncode})
    with (output / "inventory.json").open("x") as handle:
        json.dump({"controls": inventory, "results": results, "temporary_root": str(temp)}, handle, indent=2)
        handle.write("\n")
    assert all(row["returncode"] == 0 for row in results), results


if __name__ == "__main__":
    main()
