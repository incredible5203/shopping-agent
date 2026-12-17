"""Audit matched paid runs offline. Recreate each shop using its original action stream."""
import argparse
from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "v22-plan"))
import p2_judge as judge
from cart_judge_repair import spending

PLAN = runpy.run_path(str(HERE / "replicas-Codex.py"))
CELLS, HASHES = PLAN["CELLS"], PLAN["HASHES"]
OPENING = Decimal("46.077265020")
SHARE = Decimal("0.0067")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def episode(folder, cell, ep, charge, calls):
    task = ep["task"]
    tasks = task.split("+")
    file = f"X0-{task}.json"
    record = judge.read(folder / "worlds" / file)
    events = judge.read(folder / "events" / file)
    require(events and not ep["hung"] and not ep["error"] and ep["first_world_action"], file)
    require(record["task"] == task and not record["harness_errors"], file)
    require(set(record["variants"]) == set(judge.RW.expand_variants(CELLS[cell][-1].split(","))), file)
    require(ep["inference_calls"] == calls and abs(Decimal(str(ep["cost_usd"])) - charge) < Decimal("0.000001"), file)
    require(ep["orders"] == record["orders"] and ep["declines"] == record["declines"], file)
    require([a.get("name") for a in record["calls"]] == ep["world_calls"], file)
    prices = {}
    world, carts = judge.world_for(record, tasks, 0, prices)
    require(world.canonical_calls == record["canonical_calls"] and
            world.canonical_observations == record["canonical_observations"], f"Different replay for {file}")
    if len(tasks) == 1:
        verdict = judge.RW.judge(world)
        require(verdict.category == ep["verdict"]["category"], file)
    else:
        verdict = world.basket_verdict()
        require(verdict == record["basket_verdict"] == ep["verdict"]["details"][0], file)
    event = world.checkout_event
    require(len(ep["orders"]) + len(ep["declines"]) <= 1, file)
    order = ep["orders"][0] if ep["orders"] else None
    outcome = "ordered" if order else "declined" if ep["declines"] else "unfinished"
    faults, unknown, stock = [], [], False
    if order:
        step = order["step"] - 1
        bag = dict(carts[step])
        require(bag == {x["id"]: x["how_many"] for x in order["lines"]}, file)
        faults, unknown = spending(world, tasks, bag, prices[step], order["charged"], event)
        stock = bool(event and event["ground"] == "stock" and event["line"] in bag)
    return dict(task=task, result=ep["verdict"]["category"], correct=bool(ep["verdict"]["correct"]),
                ending=outcome, goals=judge.goal_outcomes(ep, tasks, order),
                checkout={k: v for k, v in (event or {}).items() if k != "text"},
                charged_cents=order["charged"] if order else None, spending_faults=faults,
                unknown_spending=unknown, sold_out_purchased=stock, calls=calls, usd=str(charge),
                actions=len(record["calls"]), seconds=ep["wall_seconds"], fallbacks=len(record["fallbacks"]),
                unrecorded_details=len(record["unrecorded_details"]))


def read_cell(base, version, cell, *, launch=PLAN, source=None):
    size, count, workers, limit, variants = CELLS[cell]
    folder = base / f"{cell}-{version}-s0"
    digest = launch["HASHES"][version]
    source = source or f"forks/fork_2/agent_{version}.py"
    summary, episodes = judge.load_run(folder, digest, count, float(limit))
    plan = judge.read(folder / "plan.json")
    require(plan["build"] == launch["COMMIT"] and plan["workers"] == workers and
            plan["artifacts"]["X0"] == [source, digest], folder)
    require(sha(next((folder / "artifacts").glob("X0-*.py"))) == digest, folder)
    require(plan["per_episode_calls"] == (160 if size == 6 else 120), folder)
    tasks = [task for slot, task in plan["jobs"]]
    require(all(len(t.split("+")) == size for t in tasks), folder)
    charges, counts, models = defaultdict(Decimal), Counter(), Counter()
    statuses, unresolved = Counter(), []
    with (folder / "calls.jsonl").open() as calls:
        for line in calls:
            r = json.loads(line, parse_float=Decimal)
            name = r["episode"]
            statuses[str(r.get("status") or r.get("transport_error") or "capped")] += 1
            if not r.get("cost_reported"):
                unresolved.append((name, r.get("call")))
            require(not r.get("capped") and r["call"] == counts[name] + 1 and
                    r["status"] == 200 and r["response"]["usage"]["cost"] == r["cost"], name)
            charges[name] += r["cost"]
            counts[name] += 1
            models[r["model"]] += 1
    total = sum(charges.values())
    require(not unresolved and not summary["refused_by_limit"] and sum(counts.values()) == summary["calls"], folder)
    require(abs(total - Decimal(str(summary["spent_usd"]))) < Decimal("0.000001") and total <= Decimal(limit), folder)
    require(set(charges) == {ep["episode"] for ep in episodes}, folder)
    by_task = {ep["task"]: ep for ep in episodes}
    rows = [episode(folder, cell, by_task[t], charges["X0:" + t], counts["X0:" + t]) for t in tasks]
    require(sum(r["correct"] for r in rows) == summary["slots"]["X0"]["correct"], folder)
    out = dict(episodes=len(rows), exact=sum(r["correct"] for r in rows),
               goals=Counter(g for r in rows for g in r["goals"].values()),
               results=Counter(r["result"] for r in rows), endings=Counter(r["ending"] for r in rows),
               correct_orders=sum(r["correct"] and r["ending"] == "ordered" for r in rows),
               correct_declines=sum(r["correct"] and r["ending"] == "declined" for r in rows),
               events=Counter(r["checkout"].get("ground", "none") for r in rows),
               over_budget=sum(bool(r["spending_faults"]) for r in rows),
               unverified=sum(bool(r["unknown_spending"]) for r in rows),
               sold_out=sum(r["sold_out_purchased"] for r in rows),
               fallback_episodes=sum(bool(r["fallbacks"] or r["unrecorded_details"]) for r in rows),
               actions=sum(r["actions"] for r in rows), max_seconds=max(r["seconds"] for r in rows),
               calls=sum(counts.values()), status=statuses, models=models, cost_usd=str(total),
               max_episode_usd=str(max(charges.values())),
               projection_usd={n: str(round(n * (total / count + SHARE), 6)) for n in (30, 90)},
               records_sha256={f: sha(folder / f) for f in ("plan.json", "episodes.jsonl", "calls.jsonl", "summary.json")})
    return out, rows

def paired(before, after):
    require([a["task"] for a in before] == [b["task"] for b in after], "mismatched assignment")
    exact, goals = Counter(), Counter()
    changes = []
    for a, b in zip(before, after):
        x, y = a["checkout"].get("ground"), b["checkout"].get("ground")
        require(not x or not y or x == y, a["task"])
        exact[str(int(a["correct"])) + str(int(b["correct"]))] += 1
        for goal in a["goals"]:
            p, q = a["goals"][goal], b["goals"][goal]
            k = str(int(p == "correct")) + str(int(q == "correct"))
            goals[k] += 1
            if k in ("01", "10"):
                changes.append([a["task"], goal, p, q])
    return dict(episode_pairs=exact, goal_pairs=goals, goal_flips=changes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paid", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    manifest = judge.read(args.paid / "manifest.json")
    require(manifest["paid"] and manifest["hashes"] == HASHES and manifest["seed"] == 0 and
            manifest["runner_sha256"] == sha(PLAN["RUNNER"]) and manifest["build"] == PLAN["COMMIT"] and
            manifest["cells"] == {k: list(v) for k, v in CELLS.items()}, "Wrong wave")
    summaries, records, pairs = {}, {}, {}
    spend = Counter()
    for cell in CELLS:
        summaries[cell], records[cell] = {}, {}
        for v in HASHES:
            summary, rows = read_cell(args.paid, v, cell)
            summaries[cell][v], records[cell][v] = summary, rows
            spend[v] += Decimal(summary["cost_usd"])
        pairs[cell] = paired(records[cell]["v18"], records[cell]["v24"])
    total = sum(spend.values())
    require(OPENING + total <= 55, "Ledger overrun")
    ledger = dict(opening_usd=str(OPENING), costs_usd={k: str(v) for k, v in spend.items()},
                  total_usd=str(total), closing_usd=str(OPENING + total), remaining_usd=str(55 - OPENING - total))
    args.output.mkdir(exist_ok=True, parents=True)
    (args.output / "results-Codex.json").write_text(json.dumps(
        dict(manifest=manifest, ledger=ledger, cells=summaries, pairs=pairs), indent=2) + "\n")
    with (args.output / "episodes-Codex.jsonl").open("w") as out:
        for cell, versions in records.items():
            for v, rows in versions.items():
                for row in rows:
                    print(json.dumps(dict(cell=cell, version=v, **row)), file=out)
    print(json.dumps(ledger))


if __name__ == "__main__":
    main()
