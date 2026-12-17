"""Verify the frozen v26 wave and three earlier controls against the same five shop assignments."""
from collections import Counter, defaultdict
from decimal import Decimal
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v25-paid"
PRIOR = runpy.run_path(str(OLD / "audit-Codex.py"))
RUN = runpy.run_path(str(HERE / "run-Codex.py"))
LIB = PRIOR["LIB"]
sha, read, require = LIB["sha"], LIB["judge"].read, LIB["require"]
CONTROLS = PRIOR["VERSIONS"]
CELLS = RUN["CELLS"]
VERSIONS = CONTROLS + ("v26",)
SHARE = LIB["SHARE"]
CEILING = min(Decimal(cap) / n - SHARE for cap, n in [(2, 30), (5, 90)])


def controls(first, previous):
    archive = defaultdict(list)
    for folder in (PRIOR["OLD"], OLD):
        for line in (folder / "episodes-Codex.jsonl").read_text().splitlines():
            item = json.loads(line)
            archive[item.pop("cell"), item.pop("version")].append(item)
    reference = RUN["REFERENCE"]
    results, rows = {}, {}
    for name in CELLS:
        results[name], rows[name] = {}, {}
        for v in CONTROLS:
            if v == "v25":
                summary, cases = LIB["read_cell"](previous, v, name, launch=RUN["OLD"], source=RUN["SOURCE"])
            else:
                summary, cases = LIB["read_cell"](first, v, name)
            require(json.loads(json.dumps(summary)) == reference["cells"][name][v], (name, v, "summary"))
            require(cases == archive[name, v], (name, v, "episodes"))
            results[name][v], rows[name][v] = summary, cases
    require(sum(len(r) for r in archive.values()) == 222, "control sample")
    return results, rows


def metrics(rows):
    report = PRIOR["aggregate"](rows)
    mean = Decimal(report["cost_usd"]) / len(rows)
    report["projection_usd"] = {n: str(round(n * (mean + SHARE), 6)) for n in (30, 90)}
    report["above_exact_ceiling"] = [r["task"] for r in rows if Decimal(r["usd"]) > CEILING]
    report["unfinished_tasks"] = [r["task"] for r in rows if r["ending"] == "unfinished"]
    return report


def audit(first, previous, paid, out):
    manifest = read(paid / "manifest.json")
    reference = RUN["REFERENCE"]
    path = RUN["ROOT"] / RUN["VERSION"]
    record = read(path.with_suffix(".json"))
    require(sha(path) == record["artifact"]["sha256"] == RUN["PIN"] and record["gates"]["ok"], "artifact")
    require(manifest["paid"] and manifest["seed"] == 0 and manifest["hashes"] == RUN["HASHES"], "identity")
    require(manifest["build"] == RUN["COMMIT"] and manifest["source"] == RUN["SOURCE"] and
            manifest["frozen"] == RUN["VERSION"] and manifest["cells"] == reference["manifest"]["cells"] and
            manifest["runner_sha256"] == sha(RUN["RUNNER"]) == reference["manifest"]["runner_sha256"], "plan")
    summaries, rows = controls(first, previous)
    pairs = {}
    for name in CELLS:
        folder = paid / (name+"-v26-s0")
        RUN["check_plan"](folder, previous, name)
        require(not read(folder/"plan.json")["dry"], name)
        end = json.loads(folder.with_suffix(".log").read_text().splitlines()[-1])
        require(end["key_material_files"] == [] and end["calls"] == read(folder/"summary.json")["calls"], name)
        summary, cases = LIB["read_cell"](paid, "v26", name, launch=RUN, source=RUN["SOURCE"])
        summaries[name]["v26"], rows[name]["v26"] = summary, cases
        pairs[name] = {v: PRIOR["compare"](rows[name][v], cases) for v in CONTROLS}
    parts = {"all": list(CELLS), "baskets": [k for k in CELLS if CELLS[k][0] > 1]}
    totals = {key: {v: metrics([r for c in names for r in rows[c][v]]) for v in VERSIONS}
              for key, names in parts.items()}
    for key in parts:
        for v in CONTROLS:
            require(all(totals[key][v][k] == value for k, value in reference["totals"][key][v].items()),
                    (key, v, "totals"))
    cost = Decimal(totals["all"]["v26"]["cost_usd"])
    opening = Decimal(reference["ledger"]["closing_usd"])
    reserved = sum(Decimal(c[3]) for c in CELLS.values())
    require(cost <= reserved == Decimal(manifest["reservation_usd"]) and opening + reserved <= 55, "spend")
    ledger = dict(opening_usd=str(opening), v26_usd=str(cost), closing_usd=str(opening+cost),
                  remaining_usd=str(55-opening-cost))
    goals = {"all": 52, "smoke-single": 28, "AE": 20, "baskets": 4, "positions": 41}
    scores = {"all": totals["all"]["v26"]["credited"], "baskets": totals["baskets"]["v26"]["credited"],
              "positions": totals["baskets"]["v26"]["items"],
              **{name: summaries[name]["v26"]["exact"] for name in ("smoke-single", "AE")}}
    floor = {k: scores[k] >= n for k, n in goals.items()}
    gain = any(scores[k] > goals[k] for k in ("baskets", "positions"))
    results = dict(manifest=manifest, ledger=ledger, totals=totals, cells=summaries, pairs=pairs,
                   thresholds=dict(required=goals, scores=scores, passed=floor, basket_improved=gain,
                                   performance_floor_met=all(floor.values()) and gain),
                   episode_ceiling_usd=str(CEILING), validator_estimate_per_task_usd=str(SHARE))
    out.mkdir(exist_ok=True, parents=True)
    (out/"results-Codex.json").write_text(json.dumps(results, indent=2)+"\n")
    with (out/"episodes-Codex.jsonl").open("w") as stream:
        for name in CELLS:
            for row in rows[name]["v26"]:
                print(json.dumps(dict(cell=name, version="v26", **row)), file=stream)
    print(json.dumps(dict(scores=scores, ledger=ledger)))


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
