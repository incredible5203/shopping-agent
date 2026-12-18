"""Observations only. Derive action counts and paired features from released feedback."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import csv
import gzip
import json
import re
import statistics
import sys

HERE = Path(__file__).resolve().parent
CACHE = HERE.parents[5] / "local-runs"
INDEX = HERE.parent / "v0/episodes.csv"
# Per-family names are only for reading public feedback. None enter a trial.
EDIT = set("hold_to_cart set SetToCart set_to_cart itemAdd HoldToBasket SelectionStash stash_selection setSelection item_set HoldItem AddToBasket".split())
BAGS = set("selection_items current_selection bag_items contents selection_lines current_contents".split())
UNITS = set("amount_total count amount_held units item_units amount qty_held line_count item_count count_held".split())
TOTAL = set("running_total amount_due_cost cart_total cart_cart_total cart_subtotal cart_amount_due subtotal_total order_amount_due cart_total_total".split())
SPLIT = re.compile(r"\b(?:separately|one (?:thing|question|part|at a time|by one)|split (?:that|this|it|them|those)|individually|one at once|in turn|stagger (?:those|the|your))\b", re.I)


def sku(text):
    return set(re.findall(r"\bp-[0-9a-f]{12}\b", str(text)))


def cart(obs):
    if not isinstance(obs, dict):
        return None
    for field in sorted(BAGS.intersection(obs)):
        lines = obs[field]
        if not isinstance(lines, list) or not lines:
            continue
        total = [obs[k] for k in TOTAL.intersection(obs)]
        if len(total) != 1 or type(total[0]) not in (int, float):
            continue
        basket = []
        for line in lines:
            if not isinstance(line, dict):
                break
            ids = sku(line)
            units = [line[k] for k in UNITS.intersection(line)]
            if len(ids) != 1 or len(units) != 1 or type(units[0]) is not int or units[0] <= 0:
                break
            basket.append((ids.pop(), units[0]))
        if len(basket) == len(lines):
            return sorted(basket), total[0]
    for v in obs.values():
        sub = cart(v)
        if sub:
            return sub


def row(rec):
    n = rec["race"]
    base = CACHE / (f"magic-2026-12-18/race{n}" if n != "54" else "wesley-2026-12-15/race54/raw")
    eid = rec["episode"]
    raw = json.loads(gzip.decompress((base / "feedback" / eid[:2] / (eid+".json.gz")).read_bytes()))
    data = raw.get("body", raw)
    assert sha256(json.dumps(data, sort_keys=True).encode()).hexdigest() == rec["feedback_sha256"]
    calls = [c for turn in data["interaction"] for c in turn["calls"]]
    talk = [t["shopper_message"] for t in data["interaction"] if t["shopper_message"] is not None]
    last = calls[-1]
    result = rec["result"]
    if result == "request_not_met":
        result = "declined_unmet" if rec["terminal"] == "declined" else "ordered_unmet"
    writes, bag, observations, touched, steps = [], None, set(), set(), []
    for i, c in enumerate(calls):
        if c["tool_name"] in EDIT:
            touched |= sku(c["args"])
            writes.append(i)
            bag = None
        if c["tool_name"] == last["tool_name"] and c["args"] == last["args"]:
            steps.append(i)
            if i != len(calls)-1:
                bag = None
        else:
            bag = cart(c["observation"]) or bag
        observations |= sku(c["observation"])
    return dict(race=n, family=rec["family"], task=rec["task"], episode=eid, outcome=result,
                ordered=rec["terminal"]=="placed_order", writes=len(writes), bag=bag,
                repeated_exact=len(steps)>1, replies=talk, split=any(SPLIT.search(t) for t in talk),
                split_last=bool(SPLIT.search(talk[-1])), observed=observations, touched=touched)


def extract():
    groups = defaultdict(list)
    for rec in csv.DictReader(INDEX.open()):
        r = row(rec)
        groups[r["race"], r["task"]].append(r)
    assert len(groups) == 360 and all(len(g) == 2 for g in groups.values())
    result = []
    for pair in groups.values():
        for r, other in (pair, reversed(pair)):
            fields = {k:v for k,v in r.items() if k not in {"bag","observed","touched","replies"}}
            fields.update(bag_seen=r["bag"] is not None, same_replies=r["replies"] == other["replies"],
                          pair_pass=other["outcome"]=="passed")
            if other["ordered"] and other["outcome"]=="passed" and other["bag"]:
                winners = {k for k,v in other["bag"][0]}
                fields.update(pass_bag_available=True, saw_all_ids=winners <= r["observed"],
                              edit_mentions_all_ids=winners <= r["touched"])
                if r["bag"]:
                    fields["same_bag_and_total"] = r["bag"] == other["bag"]
            result.append(fields)
    return result


def summarize(rows):
    by_result = defaultdict(list)
    for r in rows:
        by_result[r["outcome"]].append(r)
    counts = {}
    for key, group in by_result.items():
        counts[key] = dict(n=len(group), median_writes=statistics.median(r["writes"] for r in group),
            **{name:sum(bool(r.get(name)) for r in group) for name in
               ("split","split_last","bag_seen","repeated_exact","pair_pass","pass_bag_available",
                "saw_all_ids","edit_mentions_all_ids","same_bag_and_total")},
            zero_writes=sum(r["writes"] == 0 for r in group),
            compared_bags=sum("same_bag_and_total" in r for r in group),
            same_replies_with_passing_peer=sum(r["same_replies"] and r["pair_pass"] for r in group))
    return counts


if __name__ == "__main__":
    if sys.argv[1:] == ["--extract"]:
        for r in extract():
            print(json.dumps(r, sort_keys=True, separators=(",",":")))
    else:
        rows = [json.loads(line) for line in (HERE/"actions.jsonl").read_text().splitlines()]
        assert len(rows) == len({r["episode"] for r in rows}) == 720
        print(json.dumps(summarize(rows), indent=2, sort_keys=True))
