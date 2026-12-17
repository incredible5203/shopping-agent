"""Strict offline replay of working v27 vs frozen v26 on three recording waves.

Run from private/oro with the working source, lists.py, evidence.py and v24,
v25 and v26 paid directories. A recorded response requires the full request and store prefix.
Matched-prefix costs come from the historical provider ledger. Nothing in this
script makes a live inference, reconstructs a missing outcome or earns a grade.
"""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v27-followup"
P = runpy.run_path(str(OLD / "replay-Codex.py"))
R, A, BASE, sha = [P[n] for n in ("R", "A", "BASE", "sha")]
J = R["JUDGE"]
from cart_judge_repair import owner, spending

PRIOR = J.read(OLD / "replay-checkout-Codex.json")
RANGE, CONTROL = PRIOR["trials"]["last"]["sha256"], PRIOR["control"]["sha256"]
VERSIONS = ("v24", "v25", "v26")


def positions(world, tasks, entries):
    names = {owner(world, tasks, ident) for ident, count in entries.items() if count > 0}
    return [k for k, task in enumerate(tasks, 1) if task in names]


def effects(result, ep, disk, rows):
    w, s = result["world"], result["summary"]
    n, exact = s["matched"], s["exact"]
    assert len(w.calls) <= w.max_steps and len(w.messages) <= w.message_limit
    assert len(w.orders)+len(w.declines) <= 1 and not w.harness_errors
    cost = sum((Decimal(str(t["cost"])) for t in rows[:n]), Decimal(0))
    tasks = ep["task"].split("+")
    cart = dict(J.cart_signature(w.trolley))
    detail = dict(exact=exact, matched=n, stop=s["stop"], prefix=s["store_prefix"],
                  actions=len(w.calls), held=positions(w, tasks, cart),
                  contacts=len(w.messages), usd=str(cost), termination=w.termination_code)
    if not exact:
        # Commands on a changed history are never charged as recorded calls.
        detail["unserved_sha256"] = R["digest"](result["request"]) if result["request"] else None
        return detail
    assert len(rows) == n == ep["inference_calls"] and len(w.calls) == len(disk["calls"])
    assert abs(cost - Decimal(str(ep["cost_usd"]))) < Decimal("0.000001")
    assert w.orders == disk["orders"] == ep["orders"] and w.declines == disk["declines"] == ep["declines"]
    assert w.messages == disk["messages"] and w.replies == disk["replies"]
    assert w.canonical_observations == disk["canonical_observations"]
    assert w.canonical_calls == disk["canonical_calls"] and w.calls == disk["calls"]
    if len(tasks) == 1:
        assert J.RW.judge(w).category == ep["verdict"]["category"]
    else:
        assert w.basket_verdict() == disk["basket_verdict"] == ep["verdict"]["details"][0]
    order = w.orders[0] if w.orders else None
    purchased = {line["id"]:line["how_many"] for line in order["lines"]} if order else {}
    charge = order["charged"] if order else 0
    if order:
        assert purchased == cart
        if w.checkout_event and w.checkout_event["ground"] == "stock":
            assert w.checkout_event["line"] not in purchased
        prices = {line["id"]:line["price"] for line in w.trolley}
        assert charge == sum(prices[i]*q for i,q in cart.items())
        faults, unknown = spending(w, tasks, cart, prices, charge, w.checkout_event)
        assert not faults and not unknown
    goals = J.goal_outcomes(ep, tasks, order)
    detail.update(ordered=positions(w, tasks, purchased), charged=charge,
                  credited=[k for k,t in enumerate(tasks,1) if goals[t] == "correct"],
                  attempts=sum(c["name"] == "submit_purchase" for c in w.canonical_calls),
                  orders=len(w.orders), declines=len(w.declines))
    return detail


def run(job):
    arms, version, root, name, offset, parts = job
    assert sha(BASE) == CONTROL and all(sha(p) == pin for p,pin in arms.values())
    source = arms["working"][0]
    rows_out = []
    for j,(path,ep,disk,rows) in enumerate(R["records"](version,root,name)):
        if j % parts != offset:
            continue
        assert all(r["call"] == k and r["status"] == 200 and r["cost_reported"]
                   and r["response"]["usage"]["cost"] == r["cost"] for k,r in enumerate(rows,1))
        for provider in (False, True):
            native = R["replay"](path,ep,disk,rows,provider)
            if native["summary"]["exact"]:
                break
        assert native["summary"]["exact"], (name,version,ep["task"])
        historical = effects(native,ep,disk,rows)
        base = native if version == "v26" else A["checked"](BASE,ep,disk,rows,provider,native,"cleanup")
        trial = A["checked"](source,ep,disk,rows,provider,native,"cleanup")
        before, after = [effects(t,ep,disk,rows) for t in (base,trial)]
        same = base["fingerprint"] == trial["fingerprint"]
        if same:
            assert before == after
        item = dict(cell=name, task=ep["task"], win=bool(ep["verdict"]["correct"]), provider=provider,
                    positions=len(ep["task"].split("+")), same=same, native_requests=len(rows),
                    native_actions=len(disk["calls"]), native_usd=historical["usd"],
                    fingerprint=base["fingerprint"], result=after)
        if not after["exact"]:
            item["recorded_end"] = historical
        if not same:
            delta = A["compare"](base,trial,rows)
            item["difference"] = dict(before=before, changed_fields=delta["changed_fields"],
                                     request=delta["request_number"], common_actions=delta["common_actions"],
                                     request_digests=delta["request_sha256"],
                                     first_actions=[a["name"] if a else None for a in delta["first_different_actions"]])
        item["arm_changes"] = {}
        for label,(arm,_) in arms.items():
            if label == "working":
                continue
            test = A["checked"](arm,ep,disk,rows,provider,native,"cleanup")
            measured = effects(test,ep,disk,rows)
            if base["fingerprint"] != test["fingerprint"]:
                delta = A["compare"](base,test,rows)
                item["arm_changes"][label] = dict(common_requests=delta["common_inference"],
                    common_actions=delta["common_actions"], changed_fields=delta["changed_fields"],
                    candidate=measured, request_digests=delta["request_sha256"])
            else:
                assert measured == before
        # Reconstruct the prior digest. Only that report's unrelated discarded
        # arm deltas are imported. The complete baseline is independently replayed.
        old = PRIOR["results"][version]
        previous = next((r["differences"] for r in old["exceptions"]
                         if r["cell"] == name and r["task"] == ep["task"]), {})
        item["_index"] = dict(cell=name, task=ep["task"], credited=item["win"], provider=provider,
                              baseline=base["summary"], requests=len(rows), actions=len(disk["calls"]),
                              attempts=historical["attempts"], fingerprint=item["fingerprint"], differences=previous)
        rows_out.append(item)
    return version,rows_out


def total(rows):
    exact = [r for r in rows if r["result"]["exact"]]
    done = [r["result"] for r in exact]
    return dict(cases=len(rows), native_wins=sum(r["win"] for r in rows),
                through_end=len(done), original_wins_through_end=sum(r["win"] for r in exact),
                identical_to_v26=sum(r["same"] for r in rows),
                changed_wins=sum(not r["same"] and r["win"] for r in rows),
                repeat_checkout_wins=sum(r["win"] and r["result"]["attempts"] > 1 for r in exact),
                native_requests=sum(r["native_requests"] for r in rows),
                native_actions=sum(r["native_actions"] for r in rows),
                matched_requests=sum(r["result"]["matched"] for r in rows),
                matched_actions=sum(r["result"]["prefix"] for r in rows),
                recorded_usd=str(sum(Decimal(r["native_usd"]) for r in rows)),
                matched_usd=str(sum(Decimal(r["result"]["usd"]) for r in rows)),
                complete=dict(positions=sum(r["positions"] for r in exact),
                              held=sum(len(x["held"]) for x in done),
                              ordered=sum(len(x["ordered"]) for x in done),
                              credited=sum(len(x["credited"]) for x in done),
                              contacts=sum(x["contacts"] for x in done),
                              orders=sum(x["orders"] for x in done), declines=sum(x["declines"] for x in done),
                              charged_cents=sum(x["charged"] for x in done),
                              recorded_usd=str(sum(Decimal(x["usd"]) for x in done))))


def summarize(version, items):
    items.sort(key=lambda t:(t["cell"], t["task"]))
    assert len(items) == len({(r["cell"], r["task"]) for r in items}) == 74
    old = PRIOR["results"][version]
    assert old["differences"]["last"] == 0
    recovered = R["digest"]([r.pop("_index") for r in items])
    complete = total(items)
    keys = {"through_end":"through_end", "original_wins_through_end":"wins_through_end",
            "matched_requests":"matched_requests", "matched_actions":"matched_actions",
            "repeat_checkout_wins":"repeat_checkout_wins"}
    prior_deltas = {k: complete[k]-old[v] for k,v in keys.items()}
    prior_deltas["contacts_through_end"] = complete["complete"]["contacts"]-old["contacts_through_end"]
    return dict(summary=complete, previous_index_reproduced=recovered == old["digest"],
                arm_differences={k:sum(k in i["arm_changes"] for i in items) for k in ("lists","evidence")},
                reconstructed_index_sha256=recovered, changes_from_range_report=prior_deltas,
                same_as_frozen_sha256=R["digest"]([r["fingerprint"] for r in items]),
                provider_clocks=sum(r["provider"] for r in items),
                groups={k:total([r for r in items if r["cell"] == k]) for k in P["REPORT"]["cells"]},
                differences=[dict(cell=r["cell"],task=r["task"]) for r in items if not r["same"]],
                partial=[dict(cell=r["cell"],task=r["task"]) for r in items if not r["result"]["exact"]],
                episodes=items)


def main(source, lists, evidence, *roots):
    source = source.resolve()
    pin = sha(source)
    arms = {k:(p.resolve(),sha(p)) for k,p in (("working",source),("lists",lists),("evidence",evidence))}
    assert sha(BASE) == CONTROL and PRIOR["trials"]["last"] == P["PINS"]["arms"]["last"]
    jobs = []
    for version, root in zip(VERSIONS, roots, strict=True):
        for name in P["REPORT"]["cells"]:
            parts = 4 if name in ("smoke-single","AE") else 1
            jobs.extend((arms,version,root,name,i,parts) for i in range(parts))
    grouped = defaultdict(list)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for version, cases in pool.map(run, jobs):
            grouped[version].extend(cases)
            if len(grouped[version]) == 74:
                print(version, "74 cases replayed", file=sys.stderr, flush=True)
    assert all(sha(p) == digest for p,digest in arms.values()) and sha(BASE) == CONTROL
    data = {version:summarize(version,grouped[version]) for version in VERSIONS}
    return dict(control=CONTROL, source=pin, bytes=source.stat().st_size, prior_range_source=RANGE,
                sources={k:dict(sha256=digest,bytes=p.stat().st_size) for k,(p,digest) in arms.items()},
                method="Run each native source first. Replay frozen v26 and the candidate on the same clock, "
                       "using the exact model request including tools, original store action and observation "
                       "prefix, cart, contact count and termination state before every archived answer. "
                       "A changed history receives no continuation. Raw model data are excluded.",
                interpretation="Costs are historical USD on matched requests. Charges are order totals in cents. "
                       "Positions are one-based in requested item order. Credited uses original individual "
                       "verdicts and may include a correct decline. Only through-end replays contribute "
                       "to complete counts. Partial rows show the historical ending separately, not a forecast.",
                range_check="Compare with the previous range-only replay via its unchanged frozen baseline. "
                            "Rebuild the previous index using the previously reported discarded-arm deltas.",
                totals=total([r for version in VERSIONS for r in grouped[version]]), results=data)


if __name__ == "__main__":
    print(json.dumps(main(*map(Path,sys.argv[1:])), indent=2))
