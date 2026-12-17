"""One v26 pass over the December 17 matched assignments. The default only checks staging."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time


HERE = Path(__file__).resolve().parent
OLD = runpy.run_path(str(HERE.parent / "v25-paid/run-Codex.py"))
ROOT, RUNNER, CELLS = OLD["ROOT"], OLD["RUNNER"], OLD["CELLS"]
COMMIT = "db1c050757b434cb11a8afceeff6d3c99eed9a96"
SOURCE = "forks/fork_2/agent.py"
VERSION = "forks/fork_2/agent_v26.py"
PIN = "11dd9b19c0b06ebb5de83baff9fe1bcd2d4bcbc4818a196cdbebe90dd969e221"
HASHES = {"v26": PIN}
read = OLD["read"]
REFERENCE = read(HERE.parent / "v25-paid/results-Codex.json")


def check_plan(folder, reference, name):
    origin = reference / (name+"-v25-s0") / "plan.json"
    assert sha256(origin.read_bytes()).hexdigest() == REFERENCE["cells"][name]["v25"]["records_sha256"]["plan.json"]
    base, plan = read(origin), read(folder / "plan.json")
    assert all(plan[k] == base[k] for k in ("jobs", "workers", "limit_usd", "per_episode_calls"))
    assert plan["build"] == COMMIT and plan["artifacts"]["X0"] == [SOURCE, PIN]
    staged, = (folder/"artifacts").glob("X0-*.py")
    assert staged.read_bytes() == (ROOT/VERSION).read_bytes()


def check_dry(folder, previous, name):
    check_plan(folder, previous, name)
    assert read(folder / "plan.json")["dry"]
    with (folder / "calls.jsonl").open() as calls:
        first = json.loads(next(calls))
    assert first["response"]["id"] == "dry" and first["cost"] == 0


def simulate(cmd, folder, env, log):
    # A dummy empty model answer causes long outage retries. Only verify the first zero-cost call.
    with subprocess.Popen(cmd + ["--dry"], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT) as process:
        try:
            calls = folder / "calls.jsonl"
            limit = time.monotonic() + 90
            while time.monotonic() < limit and process.poll() is None:
                if calls.is_file() and b"\n" in calls.read_bytes():
                    return
                time.sleep(.2)
            if process.poll() != 0:
                raise RuntimeError(f"Staging failed in {folder.name}")
        finally:
            if process.poll() is None:
                process.terminate()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("previous", type=Path)
    parser.add_argument("--paid", action="store_true")
    parser.add_argument("--key-file", type=Path)
    args = parser.parse_args()
    if args.paid and not (args.key_file and args.key_file.is_file()):
        parser.error("Supply the local evaluation key file for a paid run.")
    if not __debug__:
        parser.error("Validation requires assertions enabled.")
    raw = (ROOT / VERSION).read_bytes()
    record = read((ROOT / VERSION).with_suffix(".json"))
    assert record["version"] == 26 and record["gates"]["ok"]
    assert sha256(raw).hexdigest() == record["artifact"]["sha256"] == PIN
    assert len(raw) == record["artifact"]["bytes"] == 899988
    for commit in {COMMIT, record["build_commit"]}:
        assert raw == subprocess.check_output(["git", "show", f"{commit}:{SOURCE}"], cwd=ROOT)
    runner_sha = sha256(RUNNER.read_bytes()).hexdigest()
    assert REFERENCE["manifest"]["runner_sha256"] == runner_sha
    assert REFERENCE["manifest"]["cells"] == {k:list(v) for k,v in CELLS.items()}
    ceiling = sum(Decimal(c[3]) for c in CELLS.values())
    assert ceiling == Decimal("4.39") <= Decimal(REFERENCE["ledger"]["remaining_usd"])
    dest = args.out.resolve()
    if args.paid:
        for name in CELLS:
            check_dry(dest.parent / "dry" / (name + "-v26-s0"), args.previous, name)
    os.umask(0o077)
    dest.mkdir(exist_ok=False)
    env = {k: v for k, v in os.environ.items() if not k.startswith("REPLICA_")}
    env["REPLICA_SHOPPER_SEED"] = "0"
    (dest / "manifest.json").write_text(json.dumps(dict(
        start=datetime.now(timezone.utc).isoformat(), paid=args.paid, cells=CELLS, seed=0,
        build=COMMIT, frozen=VERSION, source=SOURCE, hashes=HASHES, runner_sha256=runner_sha,
        reservation_usd=str(ceiling)), indent=2))

    def run(name):
        size, count, workers, limit, variants = CELLS[name]
        output = dest / (name + "-v26-s0")
        cmd = [sys.executable, "-I", "-B", str(RUNNER), "--out", str(output), "--slots", "X0",
               "--build", COMMIT, "--path", f"X0={SOURCE}", "--artifact", f"X0={PIN}",
               "--limit-usd", limit, "--workers", str(workers), "--per-episode-calls", "160" if size == 6 else "120"]
        cmd += (["--replica-basket", str(size), "--replica-variants", variants] if size > 1
                else ["--store-variants", variants])
        with output.with_suffix(".log").open("x") as log:
            if not args.paid:
                simulate(cmd, output, env, log)
                check_dry(output, args.previous, name)
                print(output.name, count, "staged", flush=True)
                return
            subprocess.run(cmd + ["--key-file", str(args.key_file.resolve())], cwd=ROOT,
                           env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        check_plan(output, args.previous, name)
        summary = read(output / "summary.json")
        assert not summary["dry"] and summary["slots"]["X0"]["episodes"] == count
        assert not summary["refused_by_limit"] and summary["spent_usd"] <= float(limit)
        print(output.name, count, summary["calls"], summary["spent_usd"], flush=True)

    with ThreadPoolExecutor(max_workers=len(CELLS)) as pool:
        list(pool.map(run, CELLS))


if __name__ == "__main__":
    main()
