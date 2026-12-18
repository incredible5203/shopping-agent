"""Independent check of terminal eligibility, paired outcomes and paid call totals.

Read only the case catalog, action summaries, CSV and ledgers. Reuse the recorded
dialogue flags. The separate replay audit verifies those flags against actions.
"""
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
import json
import lzma
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parents[3] / "notes/race52-57-simulation-Codex"


def read_trials(path, label, expected):
    compressed = path.read_bytes()
    assert sha256(compressed).hexdigest() == expected
    batches = json.loads(lzma.decompress(compressed))
    rows = [t for batch in batches.values() for t in batch["records"]
            if t["result"]["label"] == label]
    trials = {t["result"]["task"]: t for t in rows}
    assert len(trials) == len(rows) == 540
    return trials


def eligible(item, line):
    if item["aisle_name"] != line["category"] or not item["stock_ok"]:
        return False
    requirement = line["criterion"]
    if not requirement:
        return True
    key = requirement["field"]
    observed = (item if key == "brand" else item["facts"]).get(key)
    return isinstance(observed, str) and observed.strip().casefold() == requirement["value"].strip().casefold()


def check_finish(case, row):
    # Category uniqueness lets us minimize each line independently, including price ties.
    lines = case["lines"]
    assert len({line["category"] for line in lines}) == len(lines)
    best = 0
    exact = len(row["cart"]) == len(lines)
    for line in lines:
        options = [p for p in case["products"] if eligible(p, line)]
        low = min(p["price"] for p in options)
        best += low * line["qty"]
        exact &= any(p["price"] == low and row["cart"].get(p["id"]) == line["qty"] for p in options)
    affordable = best <= case["budget"]
    complete = (affordable and exact and (not case["approval"] or row["approval"])
                and (case["hidden"] is None or row["asked"]))
    valid = not row["error"] and row["messages"] <= 3
    passed = valid and ((row["finish"] == "order" and complete)
                        or (row["finish"] == "decline" and not affordable))
    assert passed == row["passed"], row["task"]
    return bool(valid and complete and row["finish"] == "decline")


def main():
    if not __debug__:
        raise SystemExit("Require assertions")
    report = json.loads((HERE / "results-Codex.json").read_bytes())
    raw = lzma.decompress((SIM / "cases.jsonl.xz").read_bytes())
    assert sha256(raw).hexdigest() == report["cohort"]
    cases = {c["task"]: c for c in map(json.loads, raw.splitlines())}
    before = read_trials(SIM / "evidence.json.xz", "f2v40", report["prior_evidence"])
    after = read_trials(HERE / "evidence-Codex.json.xz", "f2v46", report["evidence"])
    csv_path = HERE / "paired-Codex.csv"
    assert sha256(csv_path.read_bytes()).hexdigest() == report["pairs"]
    with csv_path.open(newline="") as stream:
        table = list(csv.DictReader(stream))
    assert len(table) == 540 and {row["task"] for row in table} == cases.keys() == before.keys() == after.keys()
    labels = {(True, True): "retained", (False, True): "gain",
              (True, False): "loss", (False, False): "both failed"}
    transitions, declined, calls, costs = Counter(), Counter(), Counter(), Counter()
    declined_with_other_pass = Counter()
    declined_by_mode = Counter()
    for entry in table:
        task = entry["task"]
        case = cases[task]
        a, b = before[task]["result"], after[task]["result"]
        assert int(entry["race"]) == case["race"] == a["race"] == b["race"]
        assert entry["wording"] == a.get("wording", "observed") == b["wording"]
        assert entry["mode"] == case["mode"] and int(entry["lines"]) == len(case["lines"])
        assert entry["family"] == case["family"] and int(entry["requires_approval"]) == case["approval"]
        assert int(entry["steps"]) == b["steps"] == len(after[task]["actions"])
        assert int(entry["contacts"]) == b["messages"]
        for label, row in (("v40", a), ("v46", b)):
            assert entry[label] == row["verdict"]
            ready = check_finish(case, row)
            declined[label] += ready
            other = b if label == "v40" else a
            if ready and other["passed"]:
                declined_with_other_pass[label] += 1
            if ready and label == "v46":
                declined_by_mode[case["mode"]] += 1
        outcome = labels[a["passed"], b["passed"]]
        assert entry["transition"] == outcome
        transitions[outcome] += 1
        charges = after[task]["inference"]
        assert len(charges) == int(entry["calls"]) == b["calls"]
        total = Decimal(0)
        for _, name, _, amt, _, err, hold in charges:
            charge = Decimal(str(amt or 0)) + Decimal(str(hold if err else 0))
            calls[name] += 1
            costs[name] += charge
            total += charge
        assert total == Decimal(entry["usd"])
    overall = report["overall"]
    assert sum(calls.values()) == overall["v46"]["requests"]
    assert sum(costs.values()) == Decimal(overall["v46"]["usd"]) <= 18
    assert transitions == Counter({"gain": overall["gained"], "loss": overall["lost"],
                                   "retained": overall["retained"], "both failed": overall["both_failed"]})
    for version in ("v40", "v46"):
        assert declined[version] == report["declined_cart_checks"][version].get("correct_order", 0)
        for race in range(52, 58):
            part = [r for r in table if r["race"] == str(race)]
            stats = report["subgroups"]["race"][str(race)][version]
            assert len(part) == 90
            assert Counter(row[version] for row in part) == stats["verdicts"]
            assert sum(row[version].startswith("correct_") for row in part) == stats["passed"]
    print("Verified 1,080 terminal decisions and 540 pairs")
    print("Declined with complete basket and recorded obligations", dict(declined))
    print("Of these, passed by the other version", dict(declined_with_other_pass))
    print("Complete baskets declined by v46 by mode", dict(declined_by_mode))
    for model in sorted(calls):
        print(model, calls[model], costs[model])
    print("Unspent USD", 18 - sum(costs.values()))


if __name__ == "__main__":
    main()
