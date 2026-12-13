#!/usr/bin/env python3
"""Membership verification (decision D18): is a listing's kind its store category, in worlds other than qualifying?

Three checks per world, grouped by task:
  (a) every accepted order of a task uses the same store categories (one category for a one-item task);
  (b) an order with a line outside the task's accepted categories fails, whatever the listing's name says;
  (c) inside the accepted categories, names do not decide: accepted listings need not carry the category's (or
      the requested kind's) words, and listings that carry them still fail on other grounds.

The category field is located generically per world, never by a fixed key name: over every listing record seen in
that world, a field qualifies when it is present (non-empty) on every record, each listing has one value that never
changes, its values partition the listings into groups (2 <= groups <= half the listings), and its key is labelled as
a category, aisle, department, section, shelf or group. Fields that partition but carry another label (brand, seller)
are reported as rejected candidates.

Worlds:
  qualifying  the replica's labelled real orders (notes/qualifying-replica/data/);
  race 47/48  released race episodes in the scratch raw folder (--raw), grouped by (race, task_id); race goal texts
              are hidden, so the requested kind is unknown and the category label stands in for it in check (c);
  practice    ORO's official practice world (--practice, the extracted env-pack): catalogue and included answers.

Only reads data; executes nothing from the downloads. Writes membership.json beside this file.
Usage: python3 -I notes/qualifying-replica/membership.py --raw RAW --practice EXTRACTED_DIR
"""
from __future__ import annotations

import argparse
import collections
import gzip
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CATEGORY_LABELS = ("category", "categories", "aisle", "department", "dept", "section", "shelf", "group")
ID_RE = re.compile(r"^p-[0-9a-f]{12}$")
PRICE_WORDS = ("price", "cost", "total", "subtotal", "amount_due", "due")
QTY_WORDS = ("count", "qty", "quantity", "units", "pieces", "amount", "many", "number", "n")
TEXT_FIELD = re.compile(r"(?:^|\s\|\s)([a-z][a-z_]*): ")
STOP = set("a an the and or of for in on to with s".split())


def words(text):
    return {w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
            for w in re.findall(r"[a-z0-9]+", str(text).casefold())} - STOP


def key_tokens(key):
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(key))
    return {t for t in re.split(r"[^a-z]+", spaced.casefold()) if t}


# ----------------------------------------------------------------------------- listing records

def parse_text_record(text):
    """'k: v | k: v' listing lines (race 48) -> dict, or None."""
    marks = list(TEXT_FIELD.finditer(text))
    if len(marks) < 3:
        return None
    out = {}
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        out[m.group(1)] = text[m.end():end].strip()
    return out


def id_of(record):
    for key, value in record.items():
        if isinstance(value, str) and ID_RE.match(value.strip()):
            return key, value.strip()
    return None, None


def records_in(obs):
    """Every listing-like record in one observation: a dict (or text line) carrying a listing id and 3+ other fields."""
    out = []
    stack = [obs]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            key, pid = id_of(item)
            if pid and len(item) >= 4:
                out.append((key, pid, item))
            stack.extend(v for v in item.values() if isinstance(v, (dict, list, str)))
        elif isinstance(item, list):
            stack.extend(item)
        elif isinstance(item, str) and "p-" in item and ": " in item:
            parsed = parse_text_record(item)
            if parsed:
                key, pid = id_of(parsed)
                if pid:
                    out.append((key, pid, parsed))
    return out


def find_category_field(records_by_id):
    """records_by_id: id -> list of records. Returns (field, report)."""
    n = len(records_by_id)
    keys = collections.Counter()
    for recs in records_by_id.values():
        present = set()
        for rec in recs:
            present.update(k for k, v in rec.items() if isinstance(v, str) and v.strip() and not ID_RE.match(v.strip()))
        keys.update(present)
    candidates = []
    for key, count in keys.items():
        values, consistent = {}, True
        for pid, recs in records_by_id.items():
            seen = {str(rec.get(key)).strip() for rec in recs if isinstance(rec.get(key), str) and rec.get(key).strip()}
            if len(seen) > 1:
                consistent = False
            if seen:
                values[pid] = next(iter(seen))
        groups = len(set(values.values()))
        candidates.append({"field": key, "present_share": round(count / max(1, n), 4), "consistent": consistent,
                           "groups": groups, "labelled": bool(key_tokens(key) & set(CATEGORY_LABELS))})
    good = [c for c in candidates if c["present_share"] >= 0.999 and c["consistent"] and 2 <= c["groups"] <= max(2, n // 2)]
    labelled = [c for c in good if c["labelled"]]
    report = {"listings": n, "partitioning_fields": sorted(good, key=lambda c: c["field"]),
              "chosen": labelled[0]["field"] if len(labelled) == 1 else None,
              "ambiguous": [c["field"] for c in labelled] if len(labelled) > 1 else []}
    return report["chosen"], report


# ----------------------------------------------------------------------------- the three checks

def check(world, orders, category_of, name_of, kind_words=None):
    """orders: list of {task, lines: [(id, qty)], passed, category(failure)}; returns counts and counterexamples."""
    by_task = collections.defaultdict(list)
    for o in orders:
        by_task[o["task"]].append(o)
    res = collections.Counter()
    a_counter, b_rows, c_rows, b_any = [], [], [], []
    seen_b, seen_c, seen_any = set(), set(), set()
    for task, items in sorted(by_task.items()):
        accepted = [o for o in items if o["passed"]]
        if not accepted:
            res["tasks_without_accepted_order"] += 1
            continue
        res["tasks_with_accepted_order"] += 1
        res["tasks_with_2plus_accepted_orders"] += len(accepted) >= 2
        sets = {tuple(sorted({category_of.get(pid) for pid, _ in o["lines"]})) for o in accepted}
        allowed = {c for s in sets for c in s}
        if None in allowed:
            res["tasks_with_unknown_category_in_accepted"] += 1
        if len(sets) > 1:
            res["a_tasks_with_differing_category_sets"] += 1
            a_counter.append({"task": task, "accepted_category_sets": [list(s) for s in sorted(sets, key=str)]})
        if all(len(s) == 1 for s in sets) and len(sets) == 1:
            res["a_tasks_one_category"] += 1
        elif len(sets) == 1:
            res["a_tasks_same_multi_category_set"] += 1
        for o in items:
            cats = [category_of.get(pid) for pid, _ in o["lines"]]
            if None in cats:
                res["orders_with_unknown_category"] += 1
                continue
            outside = [pid for pid, _ in o["lines"] if category_of[pid] not in allowed]
            if outside:
                res["b_orders_outside"] += 1
                res["b_outside_passed"] += o["passed"]
                res["b_outside_failed_" + str(o["category"])] += not o["passed"]
                for pid in outside:
                    label = category_of[pid]
                    if (task, pid) not in seen_any and len(b_any) < 12:
                        seen_any.add((task, pid))
                        b_any.append({"task": task, "listing": pid, "name": name_of.get(pid, "")[:90], "category": label,
                                      "accepted_categories": sorted(map(str, allowed)), "passed": o["passed"],
                                      "failure": o["category"]})
                    target = kind_words(task) if kind_words else set().union(*(words(c) for c in allowed if c))
                    if target and target & words(name_of.get(pid, "")):
                        res["b_outside_lines_named_like_the_kind"] += 1
                        if (task, pid) not in seen_b and len(b_rows) < 12:
                            seen_b.add((task, pid))
                            b_rows.append({"task": task, "listing": pid, "name": name_of.get(pid, "")[:90],
                                           "category": label, "accepted_categories": sorted(allowed),
                                           "passed": o["passed"], "failure": o["category"]})
                if o["passed"]:
                    a_counter.append({"task": task, "passed_outside": outside})
                continue
            res["c_orders_inside"] += 1
            res["c_inside_passed"] += o["passed"]
            res["c_inside_failed_" + str(o["category"])] += not o["passed"]
            for pid, _ in o["lines"]:
                target = kind_words(task) if kind_words else words(category_of[pid])
                named = bool(target & words(name_of.get(pid, "")))
                res[f"c_lines_{'passed' if o['passed'] else 'failed'}_{'named' if named else 'unnamed'}"] += 1
                if o["passed"] and not named and (task, pid) not in seen_c and len(c_rows) < 12:
                    seen_c.add((task, pid))
                    c_rows.append({"task": task, "listing": pid, "name": name_of.get(pid, "")[:90],
                                   "category": category_of[pid]})
    return {"world": world, "counts": dict(sorted(res.items())), "counterexamples_a_or_b": a_counter[:20],
            "b_examples_outside": b_any,
            "b_examples_named_like_kind_but_outside": b_rows, "c_examples_accepted_without_kind_words": c_rows}


# ----------------------------------------------------------------------------- worlds

def qualifying():
    sys.path.insert(0, str(ROOT / "tests"))
    import r20_replica_world as R
    store = R.Store.get()
    records = {pid: [row["row"]] + ([row["detail"]] if row.get("detail") else []) for pid, row in store.catalogue.items()}
    field, report = find_category_field(records)
    category_of = {pid: recs[0].get(field) for pid, recs in records.items()}
    name_of = {pid: row["row"].get("name", "") for pid, row in store.catalogue.items()}
    orders = []
    for row in store.episodes:
        if row["termination_code"] != "placed_order":
            continue
        lines = []
        for step in row["steps"]:
            if step["tool"] == "put_quantity" and isinstance(step.get("obs"), dict) and "qty" in step["obs"]:
                lines = [l for l in lines if l[0] != step["obs"]["id"]] + ([(step["obs"]["id"], step["obs"]["qty"])]
                                                                         if step["obs"]["qty"] else [])
        if lines:
            orders.append({"task": row["task_id"], "lines": lines, "passed": bool(row["passed"]),
                           "category": row["failure_category"]})
    kinds = {t: words(R.L.GOAL_SPECS[t]["kind"]) for t in R.L.GOAL_SPECS}
    out = check("qualifying", orders, category_of, name_of, kind_words=lambda task: kinds.get(task, set()))
    out["category_field"] = report
    out["orders"] = len(orders)
    return out


def load_gz(path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return json.load(fh)


# DEPARTURE D1 (race-52 review copy): per-world role map; in w-8e8aeb57598c the listing price is called item_amount
# and the line count line_count, so item_amount must not be read as a quantity.
ROLE_PRICE_KEYS = {"w-8e8aeb57598c": {"item_amount"}}


def cart_lines(obs, world=None):
    """Cart lines [(id, qty)] if the observation lists a cart, else None."""
    best = None
    values = []
    stack = [obs]
    while stack:   # injected notes nest the tool's own result one level down (race 48: {"pefe": {...}, "pikudu": [...]})
        item = stack.pop()
        if isinstance(item, dict):
            for value in item.values():
                values.append(value)
                if isinstance(value, dict):
                    stack.append(value)
    for value in values:
        if not (isinstance(value, list) and value and all(isinstance(v, dict) for v in value)):
            continue
        lines = []
        for v in value:
            _, pid = id_of(v)
            qty_keys = [k for k, x in v.items() if isinstance(x, int) and not isinstance(x, bool)
                        and k not in ROLE_PRICE_KEYS.get(world, ())
                        and not key_tokens(k) & {"price", "cost", "subtotal", "due"}
                        and (key_tokens(k) & set(QTY_WORDS) or "count" in k.casefold())]
            if not pid or len(qty_keys) != 1:
                lines = None
                break
            lines.append((pid, v[qty_keys[0]]))
        if lines is not None and not any(len(v) >= 6 for v in value):   # search rows are wider than cart lines
            best = lines
    return best


def race(raw, race_numbers):
    sel = json.loads((raw / "race-selection.json").read_text())["agents"]
    out = []
    for number in race_numbers:
        agents = [a for a in sel if a["race_number"] == number]
        worlds = collections.defaultdict(lambda: {"records": collections.defaultdict(list), "orders": [], "episodes": 0,
                                                  "placed": 0, "placed_without_cart": 0})
        missing = 0
        for agent in agents:
            prob = raw / "race" / agent["race_id"] / agent["agent_version_id"] / "problems.json.gz"
            body = load_gz(prob)["body"] or {}
            for group in body.get("generated_results") or []:
                for item in (group.get("items") or {}).get("items") or []:
                    eid = item.get("episode_result_id")
                    path = raw / "feedback" / eid[:2] / f"{eid}.json.gz" if eid else None
                    if not path or not path.exists():
                        missing += 1
                        continue
                    fb = load_gz(path)["body"]
                    w = worlds[item.get("family") or "world"]
                    w["episodes"] += 1
                    cart = None
                    for step in fb.get("interaction") or []:
                        for call in step.get("calls") or []:
                            obs = call.get("observation")
                            for key, pid, rec in records_in(obs):
                                w["records"][pid].append(rec)
                            lines = cart_lines(obs)
                            if lines is not None:
                                cart = lines
                    if fb.get("termination_code") == "placed_order":
                        w["placed"] += 1
                        w["placed_without_cart"] += not cart
                    if fb.get("termination_code") == "placed_order" and cart:
                        w["orders"].append({"task": fb.get("task_id"), "lines": [l for l in cart if l[1] > 0],
                                            "passed": bool(fb.get("passed")), "category": fb.get("failure_category")})
        for family, w in sorted(worlds.items()):
            # a listing is a record with a title-like field: drop cart lines and other short records
            records = {pid: [r for r in recs if len(r) >= 6] for pid, recs in w["records"].items()}
            records = {pid: recs for pid, recs in records.items() if recs}
            field, report = find_category_field(records)
            name_key = None
            if records:
                sample = collections.Counter(k for recs in records.values() for k in recs[0]
                                             if key_tokens(k) & {"title", "headline", "label", "name"}
                                             and not key_tokens(k) & {"brand", "manufacturer", "seller", "marque", "group"})
                name_key = sample.most_common(1)[0][0] if sample else None
            category_of = {pid: recs[0].get(field) for pid, recs in records.items()} if field else {}
            name_of = {pid: str(recs[0].get(name_key, "")) for pid, recs in records.items()} if name_key else {}
            res = check(f"race {number} {family}", w["orders"], category_of, name_of) if field else {
                "world": f"race {number} {family}", "counts": {}, "note": "no category field found"}
            res.update({"category_field": report, "name_field": name_key, "episodes": w["episodes"],
                        "placed_orders": w["placed"], "placed_orders_without_cart": w["placed_without_cart"],
                        "orders": len(w["orders"]), "agents": len(agents), "missing_feedback": missing})
            out.append(res)
    return out


def practice(folder):
    folder = Path(folder)
    catalogue = {}
    with open(folder / "world/catalog.jsonl", encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            catalogue[rec["id"]] = rec
    field, report = find_category_field({pid: [rec] for pid, rec in catalogue.items()})
    tasks = {}
    for path in sorted((folder / "answers").glob("*.json")):
        answer = json.loads(path.read_text())["answer"]
        task = json.loads((folder / "tasks" / path.name).read_text())
        tasks[path.stem] = (task, answer)
    res = collections.Counter()
    a_rows, b_rows, c_rows = [], [], []
    for task_id, (task, answer) in sorted(tasks.items()):
        variants = answer.get("dova") or []
        for vi, variant in enumerate(variants):
            for ii, item in enumerate(variant.get("tufa") or []):
                for setname in ("lita", "reza"):
                    ids = item.get(setname) or []
                    if not ids:
                        res[f"{setname}_empty"] += 1
                        continue
                    cats = {catalogue[i].get(field) for i in ids if i in catalogue}
                    res[f"{setname}_sets"] += 1
                    res[f"{setname}_one_category"] += len(cats) == 1
                    if len(cats) != 1 and len(a_rows) < 10:
                        a_rows.append({"task": task_id, "variant": vi, "item": ii, "set": setname, "categories": sorted(map(str, cats))})
        # (b) and (c) on the base variant's first item
        if not variants or not (variants[0].get("tufa") or []):
            continue
        item = variants[0]["tufa"][0]
        ok = set(item.get("lita") or []) | set(item.get("reza") or [])
        if not ok:
            res["tasks_without_answer_listings"] += 1
            continue
        res["tasks_with_answer_listings"] += 1
        cat = next(iter({catalogue[i].get(field) for i in ok}))
        # the requested kind in the shopper's words: the category label's words that the request text also uses
        head = re.sub(r"\([^)]*\)", " ", str(cat))   # a parenthetical qualifies the label: "UHT Milk(Ready to Drink)"
        cat_words = (words(head) & words(task.get("request_text", ""))) or words(head)
        res["kind_words_from_request"] += bool(words(head) & words(task.get("request_text", "")))
        for pid, rec in catalogue.items():
            named = bool(cat_words & words(rec.get("title", "")))
            if rec.get(field) != cat:
                if named:
                    res["b_outside_named_like_category"] += 1
                    res["b_outside_named_like_category_accepted"] += pid in ok
                    if len(b_rows) < 12 and pid not in ok and sum(r["task"] == task_id for r in b_rows) < 2:
                        b_rows.append({"task": task_id, "listing": pid, "title": rec.get("title", "")[:90],
                                       "category": rec.get(field), "accepted_category": cat,
                                       "kind_words": sorted(cat_words)})
            else:
                key = f"c_inside_{'accepted' if pid in ok else 'not_accepted'}_{'named' if named else 'unnamed'}"
                res[key] += 1
                if pid in ok and not named and len(c_rows) < 8 and sum(r["task"] == task_id for r in c_rows) < 2:
                    c_rows.append({"task": task_id, "listing": pid, "title": rec.get("title", "")[:90], "category": cat})
    return {"world": "practice " + json.loads((folder / "manifest.json").read_text())["world_id"],
            "category_field": report, "tasks": len(tasks), "counts": dict(sorted(res.items())),
            "a_counterexamples": a_rows, "b_examples_named_like_category_but_outside": b_rows,
            "c_examples_accepted_without_category_words": c_rows}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--practice")
    ap.add_argument("--races", nargs="*", type=int, default=[47, 48])
    ap.add_argument("--out", default=str(HERE / "membership.json"))
    args = ap.parse_args(argv)
    report = {"qualifying": qualifying(), "races": race(Path(args.raw), args.races)}
    if args.practice:
        report["practice"] = practice(args.practice)
    Path(args.out).write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    for world in [report["qualifying"]] + report["races"] + ([report["practice"]] if args.practice else []):
        print(world["world"], (world.get("category_field") or {}).get("chosen"), json.dumps(world.get("counts")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
