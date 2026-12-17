"""Reconcile trial receipts, changed prefixes, proof accounts and prior labels."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v32-plan"
V32 = HERE.parents[1] / "agent_v32.py"


def read(key, root=HERE):
    return json.loads((root / (key + "-Codex.json")).read_bytes())


def stores():
    data = read("basket-stores")
    assert len(data["trials"]) == 19
    arms = data["arms"]
    lookup = lambda arm, key: data["records"][arms[arm]["rows"][key]]
    table = {}
    for k, expected in {"base": (28, 0, 0), "layout": (28, 0, 0), "owner": (22, 2, 8),
                        "field": (30, 4, 2), "both": (28, 10, 10)}.items():
        row = arms[k]
        assert row["prior_equal"] and row["prior_passed"] == 16 and row["choices"] == arms["base"]["choices"]
        assert row["cases"] == len(row["rows"]) == 38
        assert not row["known_unsafe"] and row["totals"]["contacts"] == 50
        samples = [lookup(k, case) for case in row["rows"]]
        assert (sum(r["correct"] for r in samples), len(row["gains"]), len(row["losses"])) == expected
        for case in row["losses"]:
            a, b = lookup("base", case), lookup(k, case)
            assert a["correct"] and not a["paid"] and not b["correct"] and b["cents"] == 2382
            assert not b["expected"] and b["paid"] and any(a["learned"]) and not any(b["learned"])
        for case in row["gains"]:
            a, b = lookup("base", case), lookup(k, case)
            assert not a["correct"] and b["correct"] and b["cents"] == 2387 and a["cents"] == 2382
            assert b["learned"] == [[], ["finish: satin"], []]
        for case in ("no contact", "enough contacts"):
            for route in ("/direct", "/finish"):
                assert lookup(k, case + route) == lookup("base", case + route)
        table[k] = dict(passed=row["passed"], gains=len(row["gains"]), losses=len(row["losses"]),
                        possible_lines=sum(len(r["expected"]) for r in samples),
                        matched_lines=sum(r["matched_lines"] or 0 for r in samples),
                        wrong_purchase=sum(bool(r["paid"]) and not r["correct"] for r in samples),
                        missed_refusal=sum(bool(r["paid"]) and not r["expected"] for r in samples),
                        **row["totals"])
    for route in ("/direct", "/finish"):
        for k in ("base", "owner", "field", "both"):
            a, b = [lookup(k, name + route) for name in ("both needed", "both adverse")]
            assert a["messages"] == b["messages"]
            assert a["correct"] == (k == "both") and b["correct"] == (k in ("base", "field"))
    return table


def rank(pin):
    scans = read("decisions", OLD)
    assert scans["dtos"] == pin
    singles = read("singles", OLD)
    assert singles["stock"]["credited"]["alternative_seen"] == 8
    assert singles["stock"]["missed"]["ruled_out_only_positive"] == 6
    probe = {(r["cell"], r["task"]): r["decisions"] for r in scans["episodes"]}
    cases = []
    for r in singles["episodes"]:
        if r["grade"] != "not_the_best_option":
            continue
        decisions = probe[r["cell"], r["task"]]
        final = decisions[-1]
        assert final["action"] == "submit_purchase" and final["objective"] == "cheapest"
        if r["event"] == "stock":
            assert final["lowest"] == r["paid"]
        else:
            assert final["lowest"] < r["paid"]
            removed = decisions[-3]
            assert removed["remaining"] == 4 and removed["action"] == "put_quantity"
            assert removed["lines"][0]["held"] and removed["lines"][0]["proof"]
            assert removed["lines"][0]["price"] == final["lowest"] == 2290
        cases.append(dict(task=r["task"], cell=r["cell"], event=r["event"], paid=r["paid"],
                          pool=final["pool"], minimum=final["lowest"], remaining=final["remaining"]))
    assert len(cases) == 4
    return cases


def fields(pin):
    report = read("basket-fields")
    assert report["sha256"] == pin
    counts = Counter()
    for group in report["groups"].values():
        cases = group["results"]
        assert cases["same"]["opened"] and cases["same"]["strict"]
        assert not cases["sparse same"]["opened"] and not cases["sparse same"]["strict"]
        assert cases["alternate key"]["opened"] and not cases["alternate key"]["strict"]
        for result in cases.values():
            counts["probes"] += 1
            counts["strict_match"] += result["strict"]
            counts["strict_wrong"] += result["strict"] and not result["expected"]
            counts["value_only_wrong"] += result["same_value_anywhere"] and not result["expected"]
    assert counts == dict(probes=18, strict_match=3, strict_wrong=0, value_only_wrong=6)
    return counts


def archive(pin):
    history, evidence = read("basket-history"), read("basket-evidence")
    assert history["pins"] == read("basket-stores")["pins"] and history["pins"]["base"]["sha256"] == pin
    assert history["matched"] == dict(layout=14, owner=14, field=9, both=9)
    assert (len(history["episodes"]), history["plans"], history["eligible"]) == (14, 12, 11)
    assert evidence["sha256"] == pin and len(evidence["episodes"]) == 22
    original = read("history", OLD)
    assert original["dtos"] == pin and original["exact"] == 74
    canon = {(r["cell"], r["task"]): r for r in original["episodes"]}
    losses = Counter()
    for r in history["episodes"]:
        ref = canon[r["cell"], r["task"]]
        assert all(r["control"][k] == ref[k] for k in ("requests", "actions"))
        for k, v in r["variants"].items():
            if not v["exact"]:
                losses[k + (" / credited prefix" if ref["credit"] else " / uncredited prefix")] += 1
    proof = {}
    for r in evidence["episodes"]:
        ref = canon[r["cell"], r["task"]]
        assert r["correct"] == bool(ref["credit"])
        assert all(r[k] == ref[k] for k in ("requests", "actions"))
        last = r["events"][-1]
        assert last["before"] + 1 == ref["actions"]
        for snapshot in r["events"]:
            for item in snapshot["items"]:
                assert item["named"] == item["kept"] + sum(item["rejected"].values())
        group = proof.setdefault(r["outcome"], dict(paths=0, empty_final=0, pending=0, duty=0, fallback=0))
        group["paths"] += 1
        group["empty_final"] += bool(last["empty"])
        group["pending"] += bool(last["pending"])
        group["duty"] += bool(last["choices"])
        group["fallback"] += len(r["events"]) > 1
    assert all(losses[k + " / credited prefix"] == 3 for k in ("field", "both"))
    assert proof["credited ordered"]["empty_final"] == 3
    assert proof["declined after budget down"]["empty_final"] == 3
    assert proof["declined after stock"]["empty_final"] == 3
    assert proof["declined after stock"]["pending"] == 4
    assert proof["choice withheld"]["duty"] == 4
    return dict(changed=dict(sorted(losses.items())), proof=proof)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    pin = sha256(V32.read_bytes()).hexdigest()
    print(json.dumps(dict(sha256=pin, stores=stores(), ranking=rank(pin), fields=fields(pin), **archive(pin)), indent=1))
