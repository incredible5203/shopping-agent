"""One v27 pass over the December 17 matched assignments. The default only checks staging."""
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
OLD = runpy.run_path(str(HERE.parent / "v26-paid/run-Codex.py"))
ROOT, RUNNER, CELLS = OLD["ROOT"], OLD["RUNNER"], OLD["CELLS"]
COMMIT = "1d129dc8d320095f8676a5d40fd6d9455eb69f1e"
SOURCE = "forks/fork_2/agent.py"
VERSION = "forks/fork_2/agent_v27.py"
PIN = "0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940"
HASHES = {"v27": PIN}
read = OLD["read"]
REFERENCE = read(HERE.parent / "v26-paid/results-Codex.json")


def check_plan(folder, reference, name):
    origin = reference / (name+"-v26-s0") / "plan.json"
    assert sha256(origin.read_bytes()).hexdigest() == REFERENCE["cells"][name]["v26"]["records_sha256"]["plan.json"]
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


simulate = OLD["simulate"]


def settle(folder, limit):
    summary = read(folder / "summary.json")
    end = json.loads(folder.with_suffix(".log").read_text().splitlines()[-1])
    assert end["key_material_files"] == [] and end["calls"] == summary["calls"]
    cost = Decimal(0)
    count = 0
    with (folder / "calls.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line, parse_float=Decimal)
            assert row["status"] == 200 and row["cost_reported"] and not row.get("capped")
            assert row["cost"] == row["response"]["usage"]["cost"] >= 0
            cost += row["cost"]
            count += 1
    assert count == summary["calls"] and cost <= Decimal(limit)
    assert abs(cost - Decimal(str(summary["spent_usd"]))) < Decimal("0.000001")
    return cost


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
    assert record["version"] == 27 and record["gates"]["ok"]
    assert sha256(raw).hexdigest() == record["artifact"]["sha256"] == PIN
    assert len(raw) == record["artifact"]["bytes"] == 899961
    for commit in {COMMIT, record["build_commit"]}:
        assert raw == subprocess.check_output(["git", "show", f"{commit}:{SOURCE}"], cwd=ROOT)
    runner_sha = sha256(RUNNER.read_bytes()).hexdigest()
    assert REFERENCE["manifest"]["runner_sha256"] == runner_sha
    assert REFERENCE["manifest"]["cells"] == {k:list(v) for k,v in CELLS.items()}
    ceiling = sum(Decimal(c[3]) for c in CELLS.values())
    assert ceiling == Decimal("4.39")
    balance = Decimal(REFERENCE["ledger"]["remaining_usd"])
    assert balance == 55 - Decimal(REFERENCE["ledger"]["closing_usd"]) == Decimal("3.919433675")
    batches = [[k for k, v in CELLS.items() if (v[0] == 1) == single] for single in (True, False)]
    assert [sum(CELLS[k][1] for k in group) for group in batches] == [60, 14]
    dest = args.out.resolve()
    if args.paid:
        for name in CELLS:
            check_dry(dest.parent / "dry" / (name + "-v27-s0"), args.previous, name)
    os.umask(0o077)
    dest.mkdir(exist_ok=False)
    env = {k: v for k, v in os.environ.items() if not k.startswith("REPLICA_")}
    env["REPLICA_SHOPPER_SEED"] = "0"
    (dest / "manifest.json").write_text(json.dumps(dict(
        start=datetime.now(timezone.utc).isoformat(), paid=args.paid, cells=CELLS, seed=0,
        build=COMMIT, frozen=VERSION, source=SOURCE, hashes=HASHES, runner_sha256=runner_sha,
        sum_cell_limits_usd=str(ceiling), opening_balance_usd=str(balance), batches=batches), indent=2))

    def run(name):
        size, count, workers, limit, variants = CELLS[name]
        output = dest / (name + "-v27-s0")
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
        cost = settle(output, limit)
        print(output.name, count, summary["calls"], str(cost), flush=True)
        return cost

    if not args.paid:
        with ThreadPoolExecutor(max_workers=len(CELLS)) as pool:
            list(pool.map(run, CELLS))
        return
    with (dest / "reservations.jsonl").open("x") as log:
        for names in batches:
            limit = sum(Decimal(CELLS[k][3]) for k in names)
            assert limit <= balance, "Insufficient balance for this group"
            print(json.dumps(dict(start=datetime.now(timezone.utc).isoformat(), cells=names,
                                  opening_usd=str(balance), reserved_usd=str(limit))), file=log, flush=True)
            with ThreadPoolExecutor(max_workers=len(names)) as pool:
                costs = dict(zip(names, pool.map(run, names), strict=True))
            balance -= sum(costs.values())
            assert balance >= 0
            print(json.dumps(dict(end=datetime.now(timezone.utc).isoformat(), cells=names,
                                  costs_usd={k: str(v) for k,v in costs.items()},
                                  closing_usd=str(balance))), file=log, flush=True)
            print("Settled", names, "remaining USD", balance, flush=True)


if __name__ == "__main__":
    main()
