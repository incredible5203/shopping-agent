"""Audit one fresh v25 run against the December 17 v18 and v24 recordings without new inference."""
from collections import Counter, defaultdict
from decimal import Decimal
import json
from math import ceil
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v24-paid"
RUN = runpy.run_path(str(HERE / "run-Codex.py"))
LIB = runpy.run_path(str(OLD / "audit-Codex.py"))
read, require, sha = LIB["judge"].read, LIB["require"], LIB["sha"]
VERSIONS = ("v18", "v24", "v25")


def aggregate(rows):
    outcome = Counter(r["ending"] for r in rows)
    goals = Counter(v for r in rows for v in r["goals"].values())
    costs = [Decimal(r["usd"]) for r in rows]
    times = [r["seconds"] for r in rows]
    p95 = ceil(.95 * len(rows)) - 1
    return dict(episodes=len(rows), credited=sum(r["correct"] for r in rows),
                orders=outcome["ordered"], declines=outcome["declined"], unfinished=outcome["unfinished"],
                correct_orders=sum(r["correct"] and r["ending"] == "ordered" for r in rows),
                correct_declines=sum(r["correct"] and r["ending"] == "declined" for r in rows),
                positions=sum(goals.values()), items=goals["correct"], grades=goals,
                checkout=Counter(r["checkout"].get("ground","none") for r in rows),
                over_budget=sum(bool(r["spending_faults"]) for r in rows),
                unknown_spending=sum(bool(r["unknown_spending"]) for r in rows),
                sold_out=sum(bool(r["sold_out_purchased"]) for r in rows),
                fallback_episodes=sum(bool(r["fallbacks"] or r["unrecorded_details"]) for r in rows),
                mean_seconds=round(sum(times) / len(times), 4), p95_seconds=sorted(times)[p95],
                max_seconds=max(times), calls=sum(r["calls"] for r in rows),
                actions=sum(r["actions"] for r in rows), cost_usd=str(sum(costs)),
                mean_episode_usd=str(round(sum(costs) / len(costs), 9)), p95_episode_usd=str(sorted(costs)[p95]),
                max_episode_usd=str(max(costs)), over_guard=sum(c > Decimal("0.0489") for c in costs))


def compare(before, after):
    paired = LIB["paired"](before, after)
    paired["changed"] = [dict(task=x["task"], previous=x["result"], current=y["result"],
                              before=x["correct"], after=y["correct"])
                         for x, y in zip(before, after, strict=True) if x["correct"] != y["correct"]]
    return paired


def audit(previous, paid, out):
    manifest = read(paid / "manifest.json")
    base = read(OLD / "results-Codex.json")
    require(manifest["paid"] and not manifest["seed"] and manifest["hashes"] == RUN["HASHES"], "identity")
    require(manifest["build"] == RUN["COMMIT"] and manifest["source"] == RUN["SOURCE"] and
            manifest["frozen"] == RUN["VERSION"] and manifest["cells"] == base["manifest"]["cells"] and
            manifest["runner_sha256"] == sha(RUN["RUNNER"]) == base["manifest"]["runner_sha256"], "plan")
    require(sha(RUN["ROOT"]/RUN["VERSION"]) == RUN["PIN"], "v25 hash")
    summaries, pairs, all_rows = {}, {}, {}
    archive = defaultdict(list)
    for line in (OLD / "episodes-Codex.jsonl").read_text().splitlines():
        item = json.loads(line)
        key = item.pop("cell"), item.pop("version")
        archive[key].append(item)
    for name in RUN["CELLS"]:
        folder = paid / (name+"-v25-s0")
        RUN["check_plan"](folder, previous, name)
        require(not read(folder/"plan.json")["dry"], name)
        end = json.loads(folder.with_suffix(".log").read_text().splitlines()[-1])
        require(end["key_material_files"] == [] and end["calls"] == read(folder/"summary.json")["calls"], name)
        summaries[name], all_rows[name] = {}, {}
        for v in VERSIONS:
            if v == "v25":
                summary, rows = LIB["read_cell"](paid, v, name, launch=RUN, source=RUN["SOURCE"])
            else:
                summary, rows = LIB["read_cell"](previous, v, name)
                # JSON encodes the 30 and 90 task projection keys as strings.
                require(json.loads(json.dumps(summary)) == base["cells"][name][v] and
                        rows == archive[name, v], (v, name))
            summaries[name][v] = summary
            all_rows[name][v] = rows
        pairs[name] = {v: compare(all_rows[name][v], all_rows[name]["v25"]) for v in ("v18","v24")}
    parts = {"all": list(all_rows), "baskets": [k for k in all_rows if RUN["CELLS"][k][0] > 1]}
    totals = {key: {v: aggregate([r for c in names for r in all_rows[c][v]]) for v in VERSIONS}
              for key, names in parts.items()}
    cost = Decimal(totals["all"]["v25"]["cost_usd"])
    opening = Decimal(base["ledger"]["closing_usd"])
    require(cost <= Decimal(manifest["reservation_usd"]) and opening + cost <= 55, "spend")
    ledger = dict(opening_usd=str(opening), v25_usd=str(cost), closing_usd=str(opening+cost),
                  remaining_usd=str(55-opening-cost))
    out.mkdir(exist_ok=True, parents=True)
    (out/"results-Codex.json").write_text(json.dumps(
        dict(manifest=manifest, ledger=ledger, totals=totals, cells=summaries, pairs=pairs), indent=2)+"\n")
    with (out/"episodes-Codex.jsonl").open("w") as stream:
        for name in all_rows:
            for row in all_rows[name]["v25"]:
                print(json.dumps(dict(cell=name, version="v25", **row)), file=stream)
    print(json.dumps(ledger))


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
