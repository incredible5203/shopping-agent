"""Run frozen v25 once on the same 74 assignments as the December 17 evaluation."""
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

HERE = Path(__file__).resolve().parent
OLD = runpy.run_path(str(HERE.parent / "v24-paid/replicas-Codex.py"))
ROOT, RUNNER, CELLS = OLD["ROOT"], OLD["RUNNER"], OLD["CELLS"]
COMMIT = "e23b72812f781f99da335880df338a733ca85248"
SOURCE = "forks/fork_2/agent.py"
VERSION = "forks/fork_2/agent_v25.py"
PIN = "3bcd9f4e0fd144fd3905eb4f9d7ab0b03c2ea121a1b11d8d34faf9422ff02df3"
HASHES = {"v25": PIN}


def read(path):
    return json.loads(path.read_bytes())


def check_plan(folder, reference, name):
    plan = read(folder / "plan.json")
    origin = reference / (name+"-v24-s0") / "plan.json"
    previous = read(HERE.parent / "v24-paid/results-Codex.json")
    assert sha256(origin.read_bytes()).hexdigest() == previous["cells"][name]["v24"]["records_sha256"]["plan.json"]
    base = read(origin)
    assert all(plan[k] == base[k] for k in ("jobs", "workers", "limit_usd", "per_episode_calls"))
    assert plan["build"] == COMMIT and plan["artifacts"]["X0"] == [SOURCE, PIN]
    assert next((folder/"artifacts").glob("X0-*.py")).read_bytes() == (ROOT/VERSION).read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("previous", type=Path)
    parser.add_argument("--paid", action="store_true")
    parser.add_argument("--key-file", type=Path)
    args = parser.parse_args()
    if args.paid and not (args.key_file and args.key_file.is_file()):
        parser.error("Supply the local evaluation key file for a paid run.")
    raw = (ROOT / VERSION).read_bytes()
    record = read((ROOT / VERSION).with_suffix(".json"))
    assert record["version"] == 25 and record["gates"]["ok"]
    assert sha256(raw).hexdigest() == record["artifact"]["sha256"] == PIN
    assert len(raw) == record["artifact"]["bytes"] == 899846
    assert raw == subprocess.check_output(["git", "show", f"{COMMIT}:{SOURCE}"], cwd=ROOT)
    previous = read(HERE.parent / "v24-paid/results-Codex.json")
    runner_sha = sha256(RUNNER.read_bytes()).hexdigest()
    assert previous["manifest"]["runner_sha256"] == runner_sha
    assert previous["manifest"]["cells"] == {k:list(v) for k,v in CELLS.items()}
    ceiling = sum(Decimal(c[3]) for c in CELLS.values())
    assert ceiling == Decimal("4.39") <= Decimal(previous["ledger"]["remaining_usd"])
    dest = args.out.resolve()
    if args.paid:
        for name in CELLS:
            dry = dest.parent / "dry" / (name + "-v25-s0")
            check_plan(dry, args.previous, name)
            # Validate the staged assignments as soon as the runner sends its first simulated call.
            # The dummy reply is empty, so waiting for every retry would only measure the outage timer.
            assert read(dry / "plan.json")["dry"]
            with (dry / "calls.jsonl").open() as calls:
                first = json.loads(next(calls))
            assert first["response"]["id"] == "dry" and first["cost"] == 0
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
        output = dest / (name + "-v25-s0")
        cmd = [sys.executable, "-I", "-B", str(RUNNER), "--out", str(output), "--slots", "X0",
               "--build", COMMIT, "--path", f"X0={SOURCE}", "--artifact", f"X0={PIN}",
               "--limit-usd", limit, "--workers", str(workers), "--per-episode-calls", "160" if size == 6 else "120"]
        cmd += (["--replica-basket", str(size), "--replica-variants", variants] if size > 1
                else ["--store-variants", variants])
        cmd += ["--key-file", str(args.key_file.resolve())] if args.paid else ["--dry"]
        with output.with_suffix(".log").open("x") as log:
            subprocess.run(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        check_plan(output, args.previous, name)
        summary = read(output / "summary.json")
        assert summary["dry"] != args.paid and summary["slots"]["X0"]["episodes"] == count
        assert not summary["refused_by_limit"] and summary["spent_usd"] <= float(limit)
        print(output.name, count, summary["calls"], summary["spent_usd"], flush=True)

    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(run, CELLS))


if __name__ == "__main__":
    main()
