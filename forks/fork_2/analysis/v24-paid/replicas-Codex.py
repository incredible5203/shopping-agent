"""Run matched replica cells on the frozen fork_2 agents. Default to a dry run."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
RUNNER = ROOT / "notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/run_logged.py"
COMMIT = "6a11fb36f331e84de99233030eca5fe309006153"
HASHES = {
    "v18": "9ea1bde8769a937686a5c316140eea3629138006986c6cf15c098f341716b8d7",
    "v24": "21f30e2bfe00ee56b644112d3dd88d03ec3267c2adc7ec1bf97122f6436fcd51",
}
# Items per task, episodes, workers, reservation cap in USD and replica variants.
CELLS = {
    "AE": (1, 30, 6, "1.35", "subject_shopper,checkout_events"),
    "smoke-single": (1, 30, 5, "1.15", "subject_shopper"),
    "KE6": (6, 4, 3, "0.67", "race48_contract,subject_shopper,checkout_events"),
    "K6": (6, 4, 3, "0.67", "race48_contract,subject_shopper"),
    "smoke-basket": (4, 6, 3, "0.55", "subject_shopper"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--paid", action="store_true")
    parser.add_argument("--key-file", type=Path)
    args = parser.parse_args()
    if args.paid and not (args.key_file and args.key_file.is_file()):
        parser.error("Supply the local evaluation key file for a paid run.")
    for version, sha in HASHES.items():
        raw = subprocess.check_output(["git", "show", f"{COMMIT}:forks/fork_2/agent_{version}.py"], cwd=ROOT)
        if hashlib.sha256(raw).hexdigest() != sha:
            raise ValueError(f"{version} artifact mismatch")
    os.umask(0o077)
    dest = args.out.resolve()
    dest.mkdir(exist_ok=False)
    env = {k: v for k, v in os.environ.items() if not k.startswith("REPLICA_")}
    env["REPLICA_SHOPPER_SEED"] = "0"
    (dest / "manifest.json").write_text(json.dumps(dict(
        start=datetime.now(timezone.utc).isoformat(), paid=args.paid, cells=CELLS, seed=0,
        build=COMMIT, hashes=HASHES, runner_sha256=hashlib.sha256(RUNNER.read_bytes()).hexdigest()), indent=2))

    def run(job):
        version, name = job
        size, count, workers, limit, variants = CELLS[name]
        output = dest / f"{name}-{version}-s0"
        cmd = [sys.executable, "-I", "-B", str(RUNNER), "--out", str(output), "--slots", "X0",
               "--build", COMMIT, "--path", f"X0=forks/fork_2/agent_{version}.py", "--artifact", f"X0={HASHES[version]}",
               "--limit-usd", limit, "--workers", str(workers), "--per-episode-calls", "160" if size == 6 else "120"]
        cmd += (["--replica-basket", str(size), "--replica-variants", variants] if size > 1
                else ["--store-variants", variants])
        cmd += ["--key-file", str(args.key_file.resolve())] if args.paid else ["--dry"]
        with output.with_suffix(".log").open("x") as log:
            subprocess.run(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        summary = json.loads((output / "summary.json").read_text())
        if summary["slots"]["X0"]["episodes"] != count or summary["refused_by_limit"]:
            raise ValueError(f"{output.name} incomplete or refused")
        print(output.name, count, summary["calls"], summary["spent_usd"], flush=True)

    # Keep both versions of each cell in the same time window.
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(run, [(v, c) for c in CELLS for v in HASHES]))


if __name__ == "__main__":
    main()
