"""Recheck orders and compare product lines and visible answers between independent recordings."""
from collections import Counter
from contextlib import nullcontext
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v26-paid"
TOOLS = runpy.run_path(str(OLD / "changes-Codex.py"))
view = runpy.run_path(str(HERE / "order-Codex.py"))["view"]
D = TOOLS["DETAIL"]
read = TOOLS["read"]


def order(folder, task):
    disk = read(folder / "worlds" / ("X0-" + task + ".json"))
    tasks = task.split("+")
    result = [[] for _ in tasks]
    prices = {}
    world, carts = D["JUDGE"].world_for(disk, tasks, 0, prices)
    endings = []
    for i, call in enumerate(world.canonical_calls):
        if call["name"] not in ("decline", "submit_purchase"):
            continue
        cart = dict(carts[i])
        total = sum(D["cents"](prices[i][k])*q for k, q in cart.items()) if cart.keys() <= prices[i].keys() else None
        endings.append(dict(action=call["name"], step=i+1, lines=len(cart), cart_cents=total))
    summary = dict(actions=Counter(c["name"] for c in world.canonical_calls), attempts=endings,
                   checkout={k: v for k, v in (world.checkout_event or {}).items() if k != "text"})
    if disk["orders"]:
        for line in disk["orders"][0]["lines"]:
            i = tasks.index(D["owner"](world, tasks, line["id"]))
            result[i].append([line["id"], line["how_many"], line["variant"]])
    return [sorted(lines, key=json.dumps) for lines in result], summary


def evidence(previous, current, version):
    versions = ("v26", "v27") if version == "v27" else ("v25", "v26")
    folder = HERE.parent / (version + "-paid")
    summaries = read(folder / "results-Codex.json")["cells"]
    tables = [D["table"](HERE.parent / (v+"-paid") / "episodes-Codex.jsonl", v) for v in versions]
    assert tables[0].keys() == tables[1].keys()
    for name in summaries:
        before, after = [path / f"{name}-{v}-s0" for path, v in zip((previous, current), versions, strict=True)]
        old = TOOLS["extract"](before, summaries[name][versions[0]]["records_sha256"])
        hashes = dict(summaries[name][version]["records_sha256"])
        sample = {task: r for (cell, task), r in tables[1].items() if cell == name}
        scope = view(current, name, hashes["calls.jsonl"]) if version == "v27" else nullcontext((current, None))
        with scope as (base, proof):
            if proof:
                assert proof == summaries[name][version]["dispatch_order"]
                hashes["calls.jsonl"] = proof["dispatch_sha256"]
            new = TOOLS["extract"](base / after.name, hashes)
            notes = D["notices"](base / after.name, sample)
        assert old.keys() == new.keys()
        for task, r in sample.items():
            a = tables[0][name, task]
            ep = "X0:" + task
            assert len(old[ep]) == a["calls"] and len(new[ep]) == r["calls"]
            check = D["inspect"](after, r, notes[task])
            prior, prior_activity = order(before, task)
            now, activity = order(after, task)
            line_changes = [dict(position=i, previous=x, current=y)
                            for i, (x, y) in enumerate(zip(prior, now, strict=True), 1) if x != y]
            grades = D["grades"](r)
            yield dict(cell=name, task=task, **TOOLS["divergence"](old[ep], new[ep]),
                       activity=[prior_activity, activity] if "+" in task or not r["correct"] else None,
                       grades=grades, previous_grades=D["grades"](a), positions=D["changes"](a, r),
                       credit_delta=int(r["correct"])-int(a["correct"]), correct=r["correct"],
                       outcome=[a["result"], r["result"]], ending=[a["ending"], r["ending"]],
                       event=r["checkout"].get("ground", "none"), line_changes=line_changes,
                       cents=[a["charged_cents"], r["charged_cents"]], **check)


def main(previous, current, version):
    rows = list(evidence(previous, current, version))
    changes = [r for r in rows if r["credit_delta"]]
    baskets = [r for r in rows if "+" in r["task"]]
    orders = [r for r in rows if r["ending"][1] == "ordered"]
    repeated = [r for r in orders if r["attempts"] > 1]
    assert len(rows) == 74 and len(baskets) == 14
    transitions = {}
    for pair in sorted({tuple(r["ending"]) for r in baskets}):
        matched = [r for r in baskets if tuple(r["ending"]) == pair]
        transitions[" to ".join(pair)] = dict(
            episodes=len(matched), complete_change=sum(r["credit_delta"] for r in matched),
            gained=sum(len(r["positions"]["gained"]) for r in matched),
            lost=sum(len(r["positions"]["lost"]) for r in matched))
    return dict(version=version, total=len(rows), full_credit_changes=len(changes),
                first_difference=Counter(r["difference"] for r in rows),
                changed_credit_first_difference=Counter(r["difference"] for r in changes),
                basket_transitions=transitions, contacts=sum(r["contacts"] for r in rows),
                issues=Counter(s for r in rows for s in r["issues"]),
                advisories=sum(len(r["notices"]) for r in rows),
                orders=len(orders), repeated_orders=len(repeated), repeated_wins=sum(r["correct"] for r in repeated),
                ordered_lines={k: sum(r[k] for r in orders)
                               for k in ("lines", "fallback_first", "fallback_only", "unrecorded", "no_search")},
                unfilled_orders=[r["task"] for r in orders if len(r["last_cart"]) < len(r["grades"])],
                episodes=rows)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled.")
    args = sys.argv[1:]
    version = "v26" if args[0] == "--self-test" else "v27"
    result = main(*map(Path, args[1:] if version == "v26" else args), version)
    if version == "v26":
        changes, details = (read(OLD / (name+"-Codex.json")) for name in ("changes", "details"))
        assert result["first_difference"] == changes["first_difference"]
        assert result["changed_credit_first_difference"] == changes["changed_full_credit"]
        assert not result["issues"] and not result["advisories"] and not result["unfilled_orders"]
        assert result["orders"] == len(details["orders"]) and result["repeated_wins"] == 18
        assert result["ordered_lines"]["lines"] == sum(row[6] for row in details["orders"])
    print(json.dumps(result, indent=2))
