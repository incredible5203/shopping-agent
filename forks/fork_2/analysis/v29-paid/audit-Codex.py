"""Verify the frozen v29 wave, earlier controls, payments and planned thresholds offline."""
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v27-paid"
PRIOR = runpy.run_path(str(OLD / "audit-Codex.py"))
RUN = runpy.run_path(str(HERE / "run-Codex.py"))
view = runpy.run_path(str(HERE / "order-Codex.py"))["view"]
REFERENCE = RUN["REFERENCE"]
read, require, sha = (PRIOR[k] for k in ("read", "require", "sha"))
read_cell, metrics = PRIOR["read_cell"], PRIOR["metrics"]
compare = PRIOR["compare"]
CONTROLS = PRIOR["VERSIONS"]
CELLS = RUN["CELLS"]
VERSIONS = CONTROLS + ("v29",)


def controls(first, second, third, previous):
    summaries, rows = PRIOR["controls"](first, second, third)
    archive = [json.loads(line) for line in (OLD / "episodes-Codex.jsonl").read_text().splitlines()]
    require(len(archive) == 74, "previous sample")
    for name in CELLS:
        reference = REFERENCE["cells"][name]["v27"]
        with PRIOR["view"](previous, name, reference["records_sha256"]["calls.jsonl"]) as (ordered, proof):
            summary, cases = read_cell(ordered, "v27", name, launch=RUN["OLD"], source=RUN["SOURCE"])
            require(summary["records_sha256"]["calls.jsonl"] == proof["dispatch_sha256"], name)
        summary["records_sha256"]["calls.jsonl"] = proof["raw_sha256"]
        summary["dispatch_order"] = proof
        expected = [r for r in archive if r["cell"] == name]
        require([dict(cell=name, version="v27", **r) for r in cases] == expected, (name, "v27 rows"))
        summaries[name]["v27"], rows[name]["v27"] = summary, cases
        for v in CONTROLS:
            require(json.loads(json.dumps(summaries[name][v])) == REFERENCE["cells"][name][v], (name, v))
    require(sum(len(r) for cell in rows.values() for r in cell.values()) == 370, "controls")
    return summaries, rows


def reconcile(manifest, entries, summaries, total):
    opening = Decimal(REFERENCE["ledger"]["closing_usd"])
    balance = Decimal(manifest["opening_balance_usd"])
    require(opening + balance == 55 and balance == Decimal(REFERENCE["ledger"]["remaining_usd"]), "balance")
    require(manifest["planned_batches"] == RUN["BATCHES"], "assignment")
    pending = list(RUN["BATCHES"])
    end = datetime.fromisoformat(manifest["start"])
    limits = []
    while pending:
        group = pending.pop(0)
        if sum(Decimal(CELLS[k][3]) for k in group) > balance and len(group) > 1:
            pending[:0] = [[name] for name in group]
            continue
        i = len(limits)
        require(2*i+1 < len(entries), "incomplete reservations")
        start, stop = entries[2*i:2*i+2]
        require(start["cells"] == stop["cells"] == group, "cell names")
        require(end <= datetime.fromisoformat(start["start"]) <= datetime.fromisoformat(stop["end"]), "overlap")
        end = datetime.fromisoformat(stop["end"])
        limit = sum(Decimal(CELLS[k][3]) for k in group)
        limits.append(limit)
        require(Decimal(start["opening_usd"]) == balance >= limit == Decimal(start["reserved_usd"]), "reserve")
        require(set(stop["costs_usd"]) == set(group), "settlement")
        for name in group:
            charge = Decimal(summaries[name]["v29"]["cost_usd"])
            require(0 <= charge == Decimal(stop["costs_usd"][name]) <= Decimal(CELLS[name][3]), name)
            balance -= charge
        require(balance == Decimal(stop["closing_usd"]) >= 0, "settled balance")
    require(len(entries) == 2*len(limits), "extra settlements")
    require(sum(limits) == Decimal(manifest["sum_cell_limits_usd"]) == Decimal("4.39"), "cell limits")
    require(balance == 55 - opening - total, "total")
    return dict(opening_usd=str(opening), v29_usd=str(total), closing_usd=str(opening+total),
                remaining_usd=str(balance), peak_reserved_usd=str(max(limits)), settlements=entries)


def audit(first, second, third, previous, paid, out):
    manifest = read(paid / "manifest.json")
    path = RUN["ROOT"] / RUN["VERSION"]
    record = read(path.with_suffix(".json"))
    require(sha(path) == record["artifact"]["sha256"] == RUN["PIN"] and record["gates"]["ok"], "artifact")
    require(record["build_commit"] == manifest["freeze_head"] and record["version"] == 29 and
            path.stat().st_size == record["artifact"]["bytes"] == 895921, "freeze")
    require(manifest["paid"] and manifest["seed"] == 0 and manifest["hashes"] == RUN["HASHES"], "identity")
    require(manifest["build"] == RUN["COMMIT"] and manifest["source"] == RUN["SOURCE"] and
            manifest["frozen"] == RUN["VERSION"] and manifest["cells"] == REFERENCE["manifest"]["cells"] and
            manifest["runner_sha256"] == sha(RUN["RUNNER"]) == REFERENCE["manifest"]["runner_sha256"], "plan")
    summaries, rows = controls(first, second, third, previous)
    pairs = {}
    for name in CELLS:
        folder = paid / (name+"-v29-s0")
        RUN["check_plan"](folder, previous, name)
        require(not read(folder/"plan.json")["dry"], name)
        with view(paid, name) as (ordered, proof):
            summary, cases = read_cell(ordered, "v29", name, launch=RUN, source=RUN["SOURCE"])
            require(summary["records_sha256"]["calls.jsonl"] == proof["dispatch_sha256"], name)
        require(sha(folder/"calls.jsonl") == proof["raw_sha256"], name)
        summary["records_sha256"]["calls.jsonl"] = proof["raw_sha256"]
        summary["dispatch_order"] = proof
        require(RUN["settle"](folder, CELLS[name][3]) == Decimal(summary["cost_usd"]), name)
        summaries[name]["v29"], rows[name]["v29"] = summary, cases
        pairs[name] = {v: compare(rows[name][v], cases) for v in CONTROLS}
    parts = {"all": list(CELLS), "baskets": [k for k in CELLS if CELLS[k][0] > 1]}
    totals = {key: {v: metrics([r for c in names for r in rows[c][v]]) for v in VERSIONS}
              for key, names in parts.items()}
    for key in parts:
        for v in CONTROLS:
            require(json.loads(json.dumps(totals[key][v])) == REFERENCE["totals"][key][v], (key, v, "totals"))
    cost = Decimal(totals["all"]["v29"]["cost_usd"])
    entries = [json.loads(line) for line in (paid / "reservations.jsonl").read_text().splitlines()]
    ledger = reconcile(manifest, entries, summaries, cost)
    goals = {"all": 52, "smoke-single": 28, "AE": 20, "baskets": 5, "positions": 48}
    scores = {"all": totals["all"]["v29"]["credited"], "baskets": totals["baskets"]["v29"]["credited"],
              "positions": totals["baskets"]["v29"]["items"],
              **{name: summaries[name]["v29"]["exact"] for name in ("smoke-single", "AE")}}
    floor = {k: scores[k] >= n for k, n in goals.items()}
    results = dict(manifest=manifest, ledger=ledger, totals=totals, cells=summaries, pairs=pairs,
                   thresholds=dict(required=goals, scores=scores, passed=floor, performance_floor_met=all(floor.values()),
                                   positions_vs_v18=scores["positions"]-totals["baskets"]["v18"]["items"]),
                   episode_ceiling_usd=str(PRIOR["PRIOR"]["CEILING"]), validator_estimate_per_task_usd=str(PRIOR["PRIOR"]["SHARE"]))
    out.mkdir(exist_ok=True, parents=True)
    (out/"results-Codex.json").write_text(json.dumps(results, indent=2)+"\n")
    with (out/"episodes-Codex.jsonl").open("w") as stream:
        for name in CELLS:
            for row in rows[name]["v29"]:
                print(json.dumps(dict(cell=name, version="v29", **row)), file=stream)
    print(json.dumps(dict(scores=scores, ledger=ledger)))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled.")
    audit(*map(Path, sys.argv[1:]))
