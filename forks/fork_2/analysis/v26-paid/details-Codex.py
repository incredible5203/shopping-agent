"""Offline v26 order and coverage audit. Run from private/oro with the paid root.

Pass --fixture with the v25 paid root to test on the existing recordings.
The only model data inspected are archived request tails. No client is started.
Position numbers are one-based in task order. Held positions describe aisle
coverage in the last cart, independent of order acceptance and item credit.
Search attribution describes exposure. It cannot establish causation.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
AUDIT = runpy.run_path(str(HERE.parent / "v24-paid/audit-Codex.py"))
JUDGE = AUDIT["judge"]
from cart_judge_repair import cents, owner, rules

NOTE = re.compile(r"Item ([1-9]\d*) comparison\. ([\w.-]+) in stock at [\d.]+\. Verify fit and permission\. Cart unchanged\.")
VERSIONS = ("v18", "v24", "v25", "v26")
CELLS = {"AE": 30, "smoke-single": 30, "K6": 4, "KE6": 4, "smoke-basket": 6}


def table(path, version):
    rows = [r for r in map(json.loads, path.read_text().splitlines()) if r["version"] == version]
    result = {(r["cell"], r["task"]): r for r in rows}
    assert len(result) == len(rows) == 74 and Counter(r["cell"] for r in rows) == CELLS
    for r in rows:
        assert set(r["task"].split("+")) == set(r["goals"])
    return result


def notices(folder, episodes):
    found, counts = defaultdict(list), Counter()
    with (folder / "calls.jsonl").open() as stream:
        for record in map(json.loads, stream):
            task = record["episode"].removeprefix("X0:")
            counts[task] += 1
            assert counts[task] == record["call"]
            last = record["request"]["messages"][-1]
            if last["role"] != "user":
                continue
            content = last.get("content") or ""
            if isinstance(content, list):
                content = "".join(block.get("text", "") for block in content)
            m = NOTE.fullmatch(content)
            if m:
                found[task].append((record["call"], int(m[1]), m[2]))
    assert counts == {k: v["calls"] for k, v in episodes.items()}
    return found


def search_evidence(disk):
    # Attribution is restricted to search results. The same item can also be
    # discovered through a different store tool, a shopper or an earlier turn.
    steps = {entry["step"] for entry in disk["fallbacks"]}
    first, fallback, ordinary = {}, set(), set()
    for i, (call, obs) in enumerate(zip(disk["canonical_calls"], disk["canonical_observations"], strict=True), 1):
        if i in steps:
            assert call["name"] == "find_goods"
        if call["name"] != "find_goods":
            continue
        for row in obs.get("listings_set", []):
            ident = row["id"]
            first.setdefault(ident, i in steps)
            (fallback if i in steps else ordinary).add(ident)
    return set(first), {i for i in first if first[i]}, fallback - ordinary, {r["id"] for r in disk["unrecorded_details"]}


def inspect(folder, r, advisories):
    tasks = r["task"].split("+")
    disk = JUDGE.read(folder / "worlds" / ("X0-" + r["task"] + ".json"))
    assert disk["task"] == r["task"] and not disk["harness_errors"]
    assert (len(disk["calls"]), len(disk["fallbacks"]), len(disk["unrecorded_details"])) == (
        r["actions"], r["fallbacks"], r["unrecorded_details"])
    prices = {}
    world, carts = JUDGE.world_for(disk, tasks, 0, prices)
    assert world.canonical_calls == disk["canonical_calls"] and world.canonical_observations == disk["canonical_observations"]
    assert len(world.orders) + len(world.declines) <= 1
    assert (world.messages, world.replies) == (disk["messages"], disk["replies"])
    assert len(world.messages) <= world.message_limit and len(world.calls) <= world.max_steps
    event = world.checkout_event or {}
    assert {k: v for k, v in event.items() if k != "text"} == r["checkout"]
    order = world.orders[0] if world.orders else None
    assert r["ending"] == ("ordered" if order else "declined" if world.declines else "unfinished")
    attempts = sum(c["name"] == "submit_purchase" for c in world.canonical_calls)
    step = order["step"] - 1 if order else len(world.calls)
    bag = dict(carts[step])
    owners = {i: owner(world, tasks, i) for i in bag}
    positions = [n for n, task in enumerate(tasks, 1) if task in owners.values()]
    surfaced, first, only, unrecorded = search_evidence(disk)
    issues, totals = [], Counter()
    if order:
        assert bag == {line["id"]: line["how_many"] for line in order["lines"]}
        assert len(bag) == len(order["lines"]) and order["charged"] == r["charged_cents"]
        for ident, qty in bag.items():
            task = owners[ident]
            if task is None or ident not in prices[step] or type(qty) is not int or qty <= 0:
                issues.append("unverified line")
                continue
            totals[task] += cents(prices[step][ident]) * qty
        if sum(totals.values()) != order["charged"]:
            issues.append("charge mismatch")
        if event.get("ground") == "stock" and event["line"] in bag:
            issues.append("sold-out line")
        revised = event.get("ground") in ("budget up", "budget down")
        if revised and order["charged"] > event["limit"]:
            issues.append("revised total")
        for task, amount in totals.items():
            cap = rules(world, task).get("budget")
            if cap is not None and (len(tasks) > 1 or not revised) and amount > cap:
                issues.append("item cap")
        if len(tasks) > 1:
            assert disk["basket_verdict"]["items_covered"] == len(positions)
    assert bool(r["spending_faults"] or r["unknown_spending"] or r["sold_out_purchased"]) == bool(
        set(issues) - {"charge mismatch"})
    claimed = [dict(call=call, brief_item=number, listing=i, in_last_cart=i in bag,
                    ordered=bool(order and i in bag), fallback_first=i in first, unrecorded=i in unrecorded)
               for call, number, i in advisories]
    return dict(lines=len(bag), last_cart=positions, attempts=attempts, contacts=len(world.messages),
                issues=issues, notices=claimed, fallback_first=len(first.intersection(bag)),
                fallback_only=len(only.intersection(bag)), unrecorded=len(unrecorded.intersection(bag)),
                no_search=len(bag.keys() - surfaced))


def grades(row):
    return [row["goals"][task] for task in row["task"].split("+")]


def changes(old, new):
    prev, now = grades(old), grades(new)
    gained, lost = [], []
    for pos, (x, y) in enumerate(zip(prev, now, strict=True), 1):
        if (x == "correct") != (y == "correct"):
            (gained if y == "correct" else lost).append(pos)
    return dict(ending=old["ending"], credited=prev.count("correct"), gained=gained, lost=lost)


def analyze(root, fixture=False):
    current = "v25" if fixture else "v26"
    baselines = VERSIONS[:VERSIONS.index(current)]
    def path(v):
        return HERE.parent / (("v24" if v == "v18" else v) + "-paid") / "episodes-Codex.jsonl"
    rows = table(path(current), current)
    prior = {v: table(path(v), v) for v in baselines}
    assert all(t.keys() == rows.keys() for t in prior.values())
    baskets, flags, notices_seen, orders = [], [], [], []
    events, evidence = defaultdict(Counter), defaultdict(Counter)
    for cell in CELLS:
        folder = root / (cell + "-" + current + "-s0")
        sample = {task: r for (name, task), r in rows.items() if name == cell}
        notes = notices(folder, sample)
        for task, r in sample.items():
            row = inspect(folder, r, notes[task])
            key = dict(cell=cell, first_task=task.split("+")[0])
            event = r["checkout"].get("ground", "none")
            outcome = r["ending"]
            ordered = outcome == "ordered"
            group = events[event]
            group[outcome] += 1
            group["correct_orders"] += int(ordered and r["correct"])
            group["multiple_attempts"] += int(row["attempts"] > 1)
            if row["issues"]:
                flags.append(dict(key, issues=row["issues"]))
            if row["notices"]:
                notices_seen.append(dict(key, advisories=row["notices"]))
            how = "replica_fallback" if r["fallbacks"] or r["unrecorded_details"] else "no_fallback"
            bucket = evidence[how]
            bucket["episodes"] += 1
            bucket["orders"] += int(ordered)
            bucket["correct_orders"] += int(ordered and r["correct"])
            bucket["fallback_searches"] += r["fallbacks"]
            bucket["missing_detail_reads"] += r["unrecorded_details"]
            if ordered:
                bucket["lines"] += row["lines"]
                for label in ("fallback_first", "fallback_only", "unrecorded", "no_search"):
                    bucket[label + "_lines"] += row[label]
                    bucket[label + "_orders"] += int(row[label] > 0)
                orders.append([cell, key["first_task"], r["result"], r["charged_cents"], event,
                               row["attempts"], row["lines"], row["fallback_first"], row["fallback_only"],
                               row["unrecorded"], row["no_search"], r["calls"], r["usd"], r["seconds"]])
            if "+" not in task:
                continue
            baskets.append(dict(key, tasks=task.split("+"), ending=outcome, checkout=event,
                contacts=row["contacts"], attempts=row["attempts"], held_positions=row["last_cart"],
                item_credit=grades(r).count("correct"), grades=grades(r),
                comparison={v: changes(prior[v][cell, task], r) for v in baselines}))
    return dict(version=current, fixture=fixture, episodes=len(rows),
                episodes_sha256={v: sha256(path(v).read_bytes()).hexdigest() for v in (*baselines, current)},
                order_safety_flags=flags, checkout=events, evidence=evidence, advisory_requests=notices_seen,
                order_columns=["cell", "first_task", "result", "charged_cents", "checkout", "attempts", "lines",
                               "first_search_was_fallback", "seen_only_on_fallback_search", "unrecorded_detail",
                               "absent_from_search", "model_calls", "episode_usd", "seconds"],
                orders=orders, baskets=baskets)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paid", type=Path)
    parser.add_argument("--fixture", action="store_true")
    args = parser.parse_args()
    data = analyze(args.paid, args.fixture)
    records = {key: data.pop(key) for key in ("orders", "baskets")}
    print(json.dumps(data, indent=2)[:-2] + ",")
    for key, rows in records.items():
        print(f'  "{key}": [')
        print(",\n".join("    " + json.dumps(row, separators=(",", ":")) for row in rows))
        print("  ]," if key == "orders" else "  ]")
    print("}")
