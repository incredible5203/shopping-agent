"""Recompute the planning evidence from the reviewed checkout and tracked reports.

The source is read as bytes and syntax only. No agent, world or replay is run.
"""
import argparse
import ast
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess

FORK = Path(__file__).resolve().parents[2]
REVISION = "285d0ffc938911e049ac5706496b0427d0c91e79"
V10 = "08e45cd77673df6c7346e851d49646bc128a0877ed8e131e78b76752f1809dcb"
V9 = "163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10"
OUT = "analysis/v10-build/out/"
REVIEW = "analysis/v10-review/"
INPUTS = {}


def pinned(name):
    data = (FORK / name).read_bytes()
    obj = f"{REVISION}:forks/fork_3/{name}"
    assert data == subprocess.check_output(["git", "cat-file", "blob", obj], cwd=FORK), name
    INPUTS[name] = sha256(data).hexdigest()
    return data


def record(name):
    return json.loads(pinned(name + ".json"))


def source_inventory(source):
    raw = source.read_bytes()
    assert len(raw) == 899700 and sha256(raw).hexdigest() == V10
    tree = ast.parse(raw.decode("utf-8"))
    lines = raw.splitlines(keepends=True)
    writes = Counter()
    sites = defaultdict(list)
    watch = {"price_of", "owner_of", "cart_mark", "read_bill", "price_limit",
             "_store_call", "_update_limits", "verify_cart", "review_plan"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            writes[node.id] += 1
        if isinstance(node, ast.Call):
            name = getattr(node.func, "attr", getattr(node.func, "id", None))
            if name in watch:
                sites[name].append(node.lineno)
    assert sorted(sites["_store_call"]) == [5724, 13787]
    assert sorted(sites["_update_limits"]) == [8376, 8674, 15116, 15315]
    assert len(sites["price_of"]) == 153 and len(sites["owner_of"]) == 35

    # Only immutable, identical, single-line literals. An alias still needs behavioral checks.
    strings = {n.targets[0].id: n for n in tree.body if isinstance(n, ast.Assign)
               and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
               and isinstance(n.value, ast.Constant) and type(n.value.value) is str
               and len(n.value.value) > 50 and n.lineno == n.end_lineno}
    savings = {}
    for key, rhs in strings.items():
        name = "KM_" + key
        lhs = strings.get(name)
        if not lhs or lhs.value.value != rhs.value.value:
            continue
        assert writes[key] == writes[name] == 1 and rhs.lineno < lhs.lineno
        savings[name] = len(lines[lhs.lineno - 1]) - len(f"{name} = {key}\n".encode())
    assert len(savings) == 8 and sum(savings.values()) == 849
    return dict(bytes=len(raw), free=899999 - len(raw), syntax_call_counts={k: len(v) for k, v in sites.items()},
                alias_savings_estimate=savings, provisional_free=899999 - len(raw) + sum(savings.values()))


def coverage(ce, archive):
    episodes = {row["id"]: row for row in ce["episodes_audited"]}
    assert len(episodes) == len(ce["episodes_audited"]) == 104
    orders = ce["orders_audited"]
    assert len(orders) == len({row["id"] for row in orders}) == 87
    assert ce["preflight_parity"] == {"agree": 60, "not_comparable": 27}
    unmatched = set()
    grades = defaultdict(Counter)
    changes, stops, matched = Counter(), Counter(), Counter()
    for order in orders:
        signal = order["signals"]
        assert len(signal) <= 1
        key = signal[0] if signal else "no_signal"
        episode = episodes[order["id"]]
        comparison, = (x for x in episode["comparisons"] if x["accepted"]
                       and x["step"] == order["step"] and x["prefix"] == order["prefix"])
        assert comparison["parity"] == order["parity"]
        if order["parity"] == "agree":
            matched[key] += 1
            continue
        assert order["parity"] == "not_comparable" and comparison["phase"] == "retry"
        unmatched.add(order["id"])
        grade = "unknown" if not order["judged"] else "pass" if order["correct"] else "fail"
        grades[key][grade] += 1
        diff = episode["first_io_divergence"]
        changes[diff["repair"][0][0] + "_to_" + diff["candidate"][0][0]] += 1
        stop = order["candidate_stop"]
        stops["changed_messages" if stop and "['messages']" in stop else stop or "no_replay_stop"] += 1
    unscored = {r["id"] for r in archive["unscored"]}
    assert (len(unmatched), len(unscored), len(unmatched & unscored)) == (27, 25, 24)
    assert grades == {"ambiguous_stock": {"pass": 3, "fail": 12, "unknown": 1},
                      "unresolved_price": {"pass": 6, "fail": 4}, "no_signal": {"fail": 1}}
    assert changes == {"store_to_model": 21, "store_to_store": 6}
    assert stops == {"changed_messages": 2, "extra request": 22, "no_replay_stop": 3}
    assert matched == {"unresolved_price": 2, "ambiguous_stock": 2, "no_signal": 56}
    assert ce["approval_due"] == 0
    return dict(comparable=matched, incomparable_retries_by_repair_grade=grades,
                first_divergence=changes, candidate_stop_on_incomparable=stops,
                overlap_with_unscored=len(unmatched & unscored), unscored_only=len(unscored - unmatched),
                incomparable_only=len(unmatched - unscored), approval_due=ce["approval_due"])


def floors(report):
    assert report["engine_sha256"]["v9"] == V9 and report["engine_sha256"]["checkout"] == V10
    baseline = "analysis/v10-build/interfaces/interfaces"
    prior = record(baseline)
    assert report["baseline_report_sha256"] == INPUTS[baseline + ".json"]
    assert prior["interface_manifest_sha256"] == report["interface_manifest_sha256"]
    for data in (prior, report):
        assert data["controls_reproduced"] and (data["pairs_per_arm"], data["worlds_per_arm"]) == (360, 720)
    result = {}
    for script, max_stops, required_orders in [("no_action", 29, 0), ("supplemental_read_only_search", 26, 141)]:
        arm = report["arms"][script]
        old, new = (arm["versions"][k] for k in ("v9", "checkout"))
        base = prior["arms"][script]
        assert base["adapter_sha256"] == arm["adapter_sha256"]
        for label, totals in (("v9_final", old), ("v10_final", new)):
            row = base["versions"][label]["total_per_version"]
            assert all(row[k] == value for k, value in totals.items())
        prior_edge = base["comparisons"]["v8_repair_to_v9_final"]["transitions"]
        assert sum(prior_edge.values()) == 22 and all(k.endswith("_to_stop") for k in prior_edge)
        assert base["versions"]["v8_repair"]["total_per_version"]["stop"] == max_stops
        edge = arm["comparisons"]["v9_to_checkout"]
        pair = edge["paired_counts"]
        for row in (old, new):
            assert sum(row[k] for k in ("correct", "wrong_order", "wrong_decline", "stop")) == 720
        for key, counts in pair.items():
            assert counts["retained"] + counts["lost"] == old[key]
            assert counts["retained"] + counts["gained"] == new[key]
        assert not any(pair[k]["gained"] for k in ("wrong_order", "process_misses", "correct", "correct_orders"))
        suppressed = pair["wrong_order"]["lost"]
        assert suppressed == edge["transitions"].get("wrong_order_to_wrong_decline", 0)
        # Under the proposed paired restrictions, v9 stops and suppressed wrong orders
        # are disjoint and can end only correctly or as stops.
        minimum = 720 - max_stops - new["wrong_order"] - old["wrong_decline"]
        assert minimum == old["correct"] + old["stop"] + suppressed - max_stops
        result[script] = dict(v9=old, v10=new, maximum_stops=max_stops, min_correct=minimum,
                              repair_to_v9=prior_edge,
                              min_stop_recoveries_beyond_old_correct=old["stop"] - max_stops - prior_edge["correct_to_stop"],
                              min_gain_vs_v10=minimum - new["correct"],
                              min_v9_stops_to_correct=old["stop"] - max_stops,
                              min_v9_stops_or_suppressed_to_correct=minimum - old["correct"],
                              min_more_correct_orders_vs_v10=required_orders - new["correct_orders"])
    assert [r["min_correct"] for r in result.values()] == [321, 475]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="Isolated v10 checkout source")
    src = source_inventory(parser.parse_args().checkout)
    candidate = record("candidates/v8-recovery/record")
    assert sha256(pinned("candidates/v8-recovery/agent.py")).hexdigest() == candidate["sha256"]
    assert pinned("agent.py") == pinned("dist/agent.py")
    audit, archive, replay = (record(OUT + name) for name in ("audit", "archived", "replay"))
    assert audit["proposal"] == archive["candidate_sha256"] == replay["sha256"] == V10
    assert audit["repair"] == archive["repair_sha256"] == INPUTS["agent.py"]
    totals = replay["totals"]
    assert [totals[str(n)]["retained"] for n in range(4, 8)] == [108, 107, 108, 118]
    assert sum(r["total"] for r in totals.values()) == 634
    assert sum(r["model_requests"] for r in totals.values()) == 8207
    assert all(r["lost"] == r["unscored"] == 0 for r in totals.values())
    ce, kl = (archive["summary"][key]["candidate"] for key in ("CE", "KL"))
    assert (ce["correct"], ce["scored"], ce["unscored"], ce["repurchases"]) == (40, 79, 25, 0)
    assert (kl["correct"], kl["episodes"], kl["matched_refusals"]) == (11, 22, 2)
    result = dict(review=REVISION, v10=V10, v9=V9, source=src, ordinary=totals,
                  checkout=ce, baskets=kl, d20=coverage(audit["groups"]["CE"], archive),
                  d43=floors(record(REVIEW + "interfaces/prefixes")), input_sha256=INPUTS)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    main()
