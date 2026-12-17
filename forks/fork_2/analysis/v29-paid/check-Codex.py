"""Cross-check the compact reports and isolate changed grades on the same assignments."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]


def read(name, folder=HERE):
    return json.loads((folder / (name+"-Codex.json")).read_bytes())


def table(rows):
    by_key = {(r["cell"], r["task"]):r for r in rows}
    assert len(by_key) == len(rows) == 74
    return by_key


def main():
    report, details, replay = (read(n) for n in ("results", "details", "impact"))
    versions = ("v27", "v29")
    for v in ("v27","v28","v29"):
        pin = sha256((FORK / ("agent_"+v+".py")).read_bytes()).hexdigest()
        assert replay["sources"][v] == pin
    assert replay["native"] == "v29" and "v28" not in report["totals"]["all"]
    data = [table(list(map(json.loads, (HERE.parent/(v+"-paid")/"episodes-Codex.jsonl").read_text().splitlines())))
            for v in versions]
    old, new = data
    changes, observed = table(details["episodes"]), table(replay["episodes"])
    assert old.keys() == new.keys() == changes.keys() == observed.keys()
    cases, pairs, delta = [], Counter(), Counter()
    equivalent, skips = 0, []
    for key, row in new.items():
        prev, diff, obs = old[key], changes[key], observed[key]
        assert row["correct"] == diff["correct"] == obs["credited"]
        assert prev["correct"] == obs["v27_credit"] and diff["credit_delta"] == row["correct"] - prev["correct"]
        assert row["calls"] == obs["requests"] and row["actions"] == obs["actions"]
        assert diff["contacts"] == obs["contacts"] and diff["ending"] == [prev["ending"],row["ending"]]
        assert diff["cents"] == [prev["charged_cents"],row["charged_cents"]]
        comparable = []
        for version in ("v27", "v28", "v29"):
            sample = obs[version]
            assert sample["exact"]
            counters = sample["observed"].copy()
            n = counters.pop("skipped_preparation", 0)
            if n:
                assert version == "v29" and n == counters["reserve_window"]
                skips.append(dict(cell=key[0], task=key[1], count=n))
            comparable.append(dict(sample, observed=counters))
        assert comparable[0] == comparable[1] == comparable[2]
        equivalent += 1
        assert prev["goals"].keys() == row["goals"].keys() == set(key[1].split("+"))
        pair = f'{int(prev["correct"])}{int(row["correct"])}'
        pairs[pair] += 1
        if "+" in key[1]:
            for product, grade in row["goals"].items():
                before = prev["goals"][product]
                if (before == "correct") != (grade == "correct"):
                    delta["gain" if grade == "correct" else "loss"] += 1
        if diff["credit_delta"]:
            cases.append(dict(cell=key[0], task=key[1], pair=pair, first=diff["difference"],
                              matched=[v for v in ("v29","v28","v27") if obs.get(v,{}).get("exact")]))
    assert pairs == replay["totals"]["paid_pairs"]
    assert sum(x["gained"] for x in details["basket_transitions"].values()) == delta["gain"]
    assert sum(x["lost"] for x in details["basket_transitions"].values()) == delta["loss"]
    totals = report["totals"]
    assert totals["baskets"]["v29"]["items"] - totals["baskets"]["v27"]["items"] == delta["gain"] - delta["loss"]
    for v, episodes in zip(versions, data, strict=True):
        t = totals["all"][v]
        assert t["credited"] == sum(x["correct"] for x in episodes.values())
        assert t["calls"] == sum(x["calls"] for x in episodes.values())
        assert Decimal(t["cost_usd"]) == sum(Decimal(x["usd"]) for x in episodes.values())
    t = totals["all"]["v29"]
    ledger = report["ledger"]
    assert Decimal(ledger["v29_usd"]) == Decimal(t["cost_usd"])
    assert Decimal(ledger["closing_usd"]) + Decimal(ledger["remaining_usd"]) == 55
    assert t["orders"] == details["orders"] == replay["totals"]["purchases"]
    assert details["contacts"] == replay["totals"]["contacts"]
    assert replay["totals"]["replay"]["v29"]["complete"] == sum(r["v29"]["exact"] for r in observed.values())
    assert len(cases) == details["full_credit_changes"]
    assert sum(r["count"] for r in skips) == replay["totals"]["replay"]["v29"]["events"]["skipped_preparation"]
    return dict(paid_pairs=pairs, basket_position_changes=delta, changed_grades=cases,
                matched_except_skipped_preparation=equivalent, skips=skips,
                replayed_changed_grades={v:sum(v in r["matched"] for r in cases) for v in ("v29","v28","v27")})


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    print(json.dumps(main(), indent=1))
