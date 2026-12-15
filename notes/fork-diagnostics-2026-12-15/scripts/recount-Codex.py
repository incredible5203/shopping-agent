"""Recount saved verdicts. Optional --local reads the large trace folders outside Git.
All input is JSON from prior runs. No agents, stores, or graders run here.
"""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LOCAL = ROOT.parents[1] / "local-runs"
F2 = ROOT / "forks/fork_2/eval"
F3 = ROOT / "forks/fork_3/eval"
with gzip.open(ROOT / "notes/qualifying-replica/data/tasks.json.gz", "rt") as stream:
    TASKS = json.load(stream)

# Only previously judged correct, one-unit, one-line orders count as positive witnesses.
WITNESSES = {}
for task, spec in TASKS.items():
    WITNESSES[task] = set()
    for key, label in spec["labels"]["orders"].items():
        lines = json.loads(key)
        if label["category"] == "correct" and len(lines) == 1 and lines[0][1] == 1:
            WITNESSES[task].add(lines[0][0])


def records(folders):
    for folder in folders:
        with (folder / "episodes.jsonl").open() as stream:
            for row in map(json.loads, stream):
                yield folder, row


def parts(row):
    verdict = row["verdict"]
    if "+" not in row["task"]:
        return {row["task"]: verdict["category"]}
    basket = verdict["details"][0]
    labels = {p["task"]: p["category"] for p in basket["parts"]}
    if not labels:
        assert basket["declined"]
        return dict.fromkeys(basket["tasks"], "declined")
    assert set(labels) == set(basket["tasks"])
    return labels


def summarize(label, folders, *, single=None):
    all_rows = list(records(folders))
    assert all_rows
    by_hidden = {True: Counter(), False: Counter()}
    wins = near = 0
    for folder, row in all_rows:
        goals = parts(row)
        errors = 0
        for task, result in goals.items():
            by_hidden[bool(TASKS[task]["hidden_needs"])][result] += 1
            errors += result != "correct"
        wins += row["verdict"]["correct"]
        near += errors == 1 and len(goals) > 1
    total = by_hidden[True] + by_hidden[False]
    print(label, f"passes {wins}/{len(all_rows)}", f"goals {total['correct']}/{total.total()}",
          f"one short {near}", "marked", dict(by_hidden[True]), "unmarked", dict(by_hidden[False]))
    if single:
        ref = {r["task"]: r["verdict"]["category"] for _, r in records([single])}
        transitions = Counter()
        for _, row in all_rows:
            for task, result in parts(row).items():
                transitions[bool(TASKS[task]["hidden_needs"]), ref[task], result] += 1
        print("Marked, single result, basket result (one count per slot)", transitions)


def inspect(folders):
    exposure = defaultdict(Counter)
    reached = defaultdict(Counter)
    messages, distinct, first, checks, replies = Counter(), Counter(), Counter(), Counter(), Counter()
    stops = defaultdict(Counter)
    for folder, row in records(folders):
        name = f"X0-{row['task']}.json"
        data = json.loads((folder / "worlds" / name).read_text())
        basket = data.get("basket_verdict")
        if basket:
            assert basket["tasks"] == row["task"].split("+")
            messages.update([basket["messages"]])
            distinct.update([len(set(basket["routed"]))])
            first.update([data["shopper_log"][0]["kind"]])
            replies.update(q["kind"] for q in data["shopper_log"])
        if folder.name.startswith("K6-"):
            events = json.loads((folder / "events" / name).read_text())
            starved = any(e["kind"] == "starved" for e in events)
            stops[starved].update(parts(row).values())
            judged = [e for e in events if e["kind"] == "check"]
            if judged and row["orders"]:
                final = {line["id"] for line in row["orders"][-1]["lines"]}
                if judged[-1]["got"].get("ok") is True and set(judged[-1]["cart"]) == final:
                    checks[basket["complete"]] += 1
        if not row["orders"]:
            continue
        seen, detail = set(), set()
        for call, obs in zip(data["canonical_calls"], data["canonical_observations"], strict=True):
            if call["name"] == "find_goods":
                seen.update(x.get("id") for x in obs.get("listings_set", []))
            elif call["name"] == "contrast_products":
                detail.update(x.get("id") for x in obs.get("listings_set", []))
            elif call["name"] == "detail_product":
                detail.add(obs.get("id"))
        for task, result in parts(row).items():
            correct = WITNESSES[task]
            stage = "detail" if detail & correct else "search only" if seen & correct else "no witness"
            exposure[result][stage] += 1
            if basket:
                reached[result][task in basket["routed"]] += 1
    print("Order exposures", dict(exposure))
    if messages:
        print("Messages per basket", messages, "distinct destinations", distinct,
              "first reply", first, "all replies", replies)
        print("Router touched goal", dict(reached))
    if stops:
        print("Starved", dict(stops), "last check OK on final IDs, by completeness", checks)


def persistence():
    history = defaultdict(Counter)
    reference = json.loads((F2 / "run81-f2v19-basket4-subject/plan.json").read_text())
    for version in [8, *range(11, 20)]:
        folder, = F2.glob(f"run*-f2v{version}-basket4-subject")
        plan = json.loads((folder / "plan.json").read_text())
        artifact = F2.parent / f"agent_v{version}.py"
        assert plan["artifacts"]["X0"][1] == hashlib.sha256(artifact.read_bytes()).hexdigest()
        assert plan["jobs"] == reference["jobs"]
        rows = list(records([folder]))
        assert len(rows) == 6
        for _, row in rows:
            for task, category in parts(row).items():
                history[task][category] += 1
        print(folder.name, "whole", sum(r["verdict"]["correct"] for _, r in rows))
    for task, labels in history.items():
        if labels["needs_not_found"] >= 9:
            print("Persistent K4 miss", task, labels)
    for task in ("t-20fcb00ff0", "t-fc0b16b797"):
        labels = Counter()
        for i in range(4):
            folders = (F3 / f"j34-f3v{i}-s0").glob("[A-DK]*")
            for _, row in records(folders):
                if task in parts(row):
                    labels[parts(row)[task]] += 1
        print("fork_3 across versions", task, labels)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true")
    args = parser.parse_args()
    for i in range(4):
        base = F3 / f"j34-f3v{i}-s0"
        for cells in ("ABCD", ("K2", "K3"), ("K4", "K5")):
            reference = base / "C" if i == 3 and cells == ("K4", "K5") else None
            summarize(f"fork_3 v{i} {''.join(cells)}", [base / cell for cell in cells], single=reference)
    for number in range(78, 82):
        reference = F2 / "run80-f2v19-subject-replica" if number == 81 else None
        summarize(f"fork_2 run{number}", F2.glob(f"run{number}-*"), single=reference)
    persistence()
    if not args.local:
        return
    f3 = LOCAL / "kevin-2026-12-15/f3v3"
    k6 = sorted((LOCAL / "anthony-2026-12-15/v19k6").glob("K6-v19-s[0-3]"))
    assert len(k6) == 4
    summarize("fork_2 v19 K6", k6)
    for folders in (k6, sorted(f3.glob("K[45]-f3v3-s0")), sorted(f3.glob("[ABCD]-f3v3-s0"))):
        print(folders[0].parent, [p.name for p in folders])
        inspect(folders)
    race = json.loads((LOCAL / "wesley-2026-12-15/race54-status.json").read_text())
    for item in race.values():
        if item["agent_name"] in {"train", "sasu_v8", "me", "XING"}:
            row = next(r for r in item["window"] if r["race_number"] == 54)
            print(item["agent_name"], item["agent_version_id"], "raw", row["raw_score"],
                  "rank", row["rank"], "weighted", item["weighted_score"])


if __name__ == "__main__":
    main()
