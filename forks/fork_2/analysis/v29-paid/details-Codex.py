"""Compare v29 with the last paid v27 run, checking call order in both archives.

Use --self-test with the v26 and v27 roots to reproduce the complete v27 report.
All model responses and store interactions come from local files.
"""
import argparse
from collections import Counter
from pathlib import Path
import json
import runpy


HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v27-paid"
PREVIOUS = runpy.run_path(str(OLD / "details-Codex.py"))
D, TOOLS, read, order = (PREVIOUS[k] for k in ("D", "TOOLS", "read", "order"))


def calls(root, name, version, record, sample):
    """Verify raw and normalized hashes before comparing visible answer sequences."""
    hashes = dict(record["records_sha256"])
    folder = f"{name}-{version}-s0"
    if version == "v26":
        return TOOLS["extract"](root / folder, hashes), None
    view = runpy.run_path(str(HERE.parent / (version + "-paid") / "order-Codex.py"))["view"]
    with view(root, name, hashes["calls.jsonl"]) as (base, proof):
        assert proof == record["dispatch_order"]
        hashes["calls.jsonl"] = proof["dispatch_sha256"]
        return TOOLS["extract"](base / folder, hashes), D["notices"](base / folder, sample)


def evidence(previous, current, versions):
    prior, version = versions
    folders = [HERE.parent / (v + "-paid") for v in versions]
    reference, results = [read(f / "results-Codex.json")["cells"] for f in folders]
    tables = [D["table"](f / "episodes-Codex.jsonl", v) for f, v in zip(folders, versions, strict=True)]
    assert reference.keys() == results.keys() and tables[0].keys() == tables[1].keys()
    for name in results:
        before, after = [path / f"{name}-{v}-s0" for path, v in zip((previous, current), versions, strict=True)]
        assert reference[name][prior] == results[name][prior]
        a, b = [{task: r for (cell, task), r in t.items() if cell == name} for t in tables]
        old, _ = calls(previous, name, prior, reference[name][prior], a)
        new, notes = calls(current, name, version, results[name][version], b)
        assert old.keys() == new.keys() == {"X0:" + task for task in b}
        for task, r in b.items():
            earlier = a[task]
            ep = "X0:" + task
            assert len(old[ep]) == earlier["calls"] and len(new[ep]) == r["calls"]
            check = D["inspect"](after, r, notes[task])
            previous_lines, prior_activity = order(before, task)
            now, activity = order(after, task)
            line_changes = [dict(position=i, previous=x, current=y)
                            for i, (x, y) in enumerate(zip(previous_lines, now, strict=True), 1) if x != y]
            yield dict(cell=name, task=task, **TOOLS["divergence"](old[ep], new[ep]),
                       activity=[prior_activity, activity] if "+" in task or not r["correct"] else None,
                       grades=D["grades"](r), previous_grades=D["grades"](earlier), positions=D["changes"](earlier, r),
                       credit_delta=int(r["correct"])-int(earlier["correct"]), correct=r["correct"],
                       outcome=[earlier["result"], r["result"]], ending=[earlier["ending"], r["ending"]],
                       event=r["checkout"].get("ground", "none"), line_changes=line_changes,
                       cents=[earlier["charged_cents"], r["charged_cents"]], **check)


def main(previous, current, self_test):
    versions = ("v26", "v27") if self_test else ("v27", "v29")
    rows = list(evidence(previous, current, versions))
    changes = [r for r in rows if r["credit_delta"]]
    baskets = [r for r in rows if "+" in r["task"]]
    orders = [r for r in rows if r["ending"][1] == "ordered"]
    repeated = [r for r in orders if r["attempts"] > 1]
    assert len(rows) == 74 and len(baskets) == 14 and sum(len(r["grades"]) for r in baskets) == 72
    transitions = {}
    for pair in sorted({tuple(r["ending"]) for r in baskets}):
        matched = [r for r in baskets if tuple(r["ending"]) == pair]
        transitions[" to ".join(pair)] = dict(
            episodes=len(matched), complete_change=sum(r["credit_delta"] for r in matched),
            gained=sum(len(r["positions"]["gained"]) for r in matched),
            lost=sum(len(r["positions"]["lost"]) for r in matched))
    result = dict(version=versions[1], total=len(rows), full_credit_changes=len(changes),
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
    if self_test:
        assert json.loads(json.dumps(result)) == read(OLD / "details-Codex.json")
    else:
        result["previous"] = versions[0]
    return result


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("previous", type=Path)
    parser.add_argument("current", type=Path)
    args = parser.parse_args()
    print(json.dumps(main(args.previous, args.current, args.self_test), indent=2))
