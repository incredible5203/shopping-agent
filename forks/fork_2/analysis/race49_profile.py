"""Race-49 outcome profile by world and basket size: sasu_v8 against the harvested field.

Inputs: the raw public feedback harvested by notes/qualifying-replica/collect.py (race 49, ranks 1-10, 20 and 40),
kept outside the repository. Nothing downloaded is executed.

A task's item count is the line count of its passed orders' last cart observation, else the most common line count
of its placed orders. A cart observation holds a list of records that each name a product id ("p-...") and carry an
integer quantity field; search result lists carry no quantity and are not counted.

Usage: python3 -I race49_profile.py RAW_DIR
"""
import collections
import glob
import gzip
import json
import sys


def cart_lines(observation):
    """Line count of a cart-like observation, or None."""
    if not isinstance(observation, dict):
        return None
    for value in observation.values():
        if isinstance(value, list) and value and all(isinstance(row, dict) for row in value):
            ids = [v for row in value for v in row.values() if isinstance(v, str) and v.startswith("p-")]
            qty = [row for row in value
                   if any(isinstance(v, int) and any(w in k.lower() for w in ("amount", "count", "qty", "quant", "units"))
                          and not any(w in k.lower() for w in ("cost", "price", "charge", "due", "total_cost"))
                          for k, v in row.items())]
            if ids and len(ids) == len(value) and len(qty) == len(value):
                return len(value)
    return None


def last_cart(body):
    found = None
    for step in body.get("interaction") or []:
        for call in step.get("calls") or []:
            n = cart_lines(call.get("observation"))
            if n is not None:
                found = n
    return found


def main():
    raw = sys.argv[1]
    selection = json.load(open(raw + "/race-selection.json"))["agents"]
    names = {a["agent_version_id"]: a["agent_name"] for a in selection}
    episodes = []
    for agent in selection:
        doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for group in (doc.get("body") or {}).get("generated_results") or []:
            for item in (group.get("items") or {}).get("items") or []:
                eid = item.get("episode_result_id")
                path = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
                if not path or not glob.glob(path):
                    continue
                body = json.load(gzip.open(path))["body"]
                episodes.append({"agent": names[agent["agent_version_id"]], "task": body["task_id"],
                                 "world": body["family"], "passed": bool(body["passed"]),
                                 "category": body.get("failure_category") or "correct",
                                 "end": body.get("termination_code"), "end_reason": body.get("end_reason"),
                                 "steps": body.get("step_count"), "lines": last_cart(body)})
    by_task = collections.defaultdict(list)
    for e in episodes:
        by_task[e["task"]].append(e)
    items = {}
    for task, rows in by_task.items():
        good = [r["lines"] for r in rows if r["passed"] and r["lines"]]
        placed = [r["lines"] for r in rows if r["end"] == "placed_order" and r["lines"]]
        pool = good or placed
        items[task] = collections.Counter(pool).most_common(1)[0][0] if pool else None

    def size(n):
        return "unknown" if n is None else "single" if n == 1 else "multi"

    def profile(rows):
        out = {"episodes": len(rows), "passed": sum(r["passed"] for r in rows)}
        out["pass_rate"] = round(out["passed"] / len(rows), 3) if rows else None
        out["endings"] = dict(collections.Counter(r["end"] for r in rows))
        out["failures"] = dict(collections.Counter(r["category"] for r in rows if not r["passed"]))
        return out

    report = {"tasks_by_size": dict(collections.Counter(size(n) for n in items.values())),
              "tasks_by_items": dict(sorted(collections.Counter(str(n) for n in items.values()).items())),
              "tasks_by_world": dict(collections.Counter(rows[0]["world"] for rows in by_task.values()))}
    agents = sorted({e["agent"] for e in episodes})
    for who in ["field"] + agents:
        rows = episodes if who == "field" else [e for e in episodes if e["agent"] == who]
        report[who] = {s: profile([r for r in rows if size(items[r["task"]]) == s])
                       for s in ("single", "multi", "unknown") if any(size(items[r["task"]]) == s for r in rows)}
        report[who]["all"] = profile(rows)
        if who in ("field", "sasu_v8"):
            report[who]["by_world"] = {w: profile([r for r in rows if r["world"] == w])
                                       for w in sorted({r["world"] for r in rows})}
            report[who]["multi_by_items"] = {str(n): profile([r for r in rows if items[r["task"]] == n])
                                             for n in sorted({v for v in items.values() if v and v > 1})}
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
