"""Measure strict proof on recorded readings affected by the vocabulary change."""
import json
import runpy
import sys

checks = runpy.run_path("forks/fork_2/checks/vocab_binding.py")
fixture = checks["LIB"]
store = checks["RW"].Store.get()
agent, client = fixture["load"](sys.argv[1])

for task, name, musts in sorted(checks["readings"]()):
    if len(musts) != 1 or musts[0].partition(":")[0] not in {"frame", "frame style", "frame type", "dietary"}:
        continue
    orders = store.tasks[task]["labels"]["orders"]
    valid = {json.loads(k)[0][0] for k, v in orders.items() if v.get("category") == "correct" and len(json.loads(k)) == 1}
    shelves = {store.catalogue[i]["detail"]["aisle_name"] for i in valid}
    assert len(shelves) == 1
    aisle = shelves.pop()
    rows = []
    for record in store.catalogue.values():
        detail = record.get("detail") or {}
        if detail.get("aisle_name") == aisle and detail.get("id"):
            row = fixture["listing"](detail["id"], aisle, detail.get("price") or 0, detail.get("facts") or {})
            row["title"] = detail.get("name") or row["title"]
            rows.append(row)
    ep, _ = fixture["episode"](agent, client, rows, [(name, aisle, 1, list(musts))], budget=10**9)
    proven = sum(ep.need_holds(i, musts[0], True) for i in sorted(valid))
    print(json.dumps(dict(item=name, need=musts[0], shelf_rows=len(rows), correct=len(valid), proven=proven)))
