"""Audit one-unit replacements in the v26 AE replica, including successful histories.

Run from private/oro with the v26 paid directory. All alternative branches stop
using the recording at the first checkout refusal. They run local store actions
without agent inference. Exhaustive catalogue access and grading belong to the
analyst. The illustrative cheapest policy consumes only visible prefix data.
"""
from collections import Counter
from copy import copy, deepcopy
import json
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE.parent / "v27-plan/replay-Codex.py"))["R"]
J = R["JUDGE"]
RW = J.RW


def visible(calls, observations):
    rows, opened = {}, set()
    for call, seen in zip(calls, observations, strict=True):
        if call["name"] == "detail_product":
            records = [seen]
        elif call["name"] in ("contrast_products", "find_goods"):
            records = seen.get("listings_set", [])
        else:
            continue
        for record in records:
            if "id" not in record:
                continue
            rows[record["id"]] = record
            if call["name"] != "find_goods" and record.get("facts"):
                opened.add(record["id"])
    return rows, opened


def cheapest(query, calls, observations, held, require_details=False):
    """First-refusal cost control. No catalogue or grading metadata."""
    rows, opened = visible(calls, observations)
    original, = map(int, re.findall(r"(\d+) US cents", query))
    message, = observations[-1]["refusal"]
    limits = re.findall(r"\d+", message)
    assert len(limits) <= 1
    cap = int(limits[0]) if limits else original
    aisle = rows[held]["aisle_name"]
    pool = [(r["price"], i) for i, r in rows.items() if i != held
            and r.get("aisle_name") == aisle and r.get("stock_ok") is True
            and 0 < (r.get("price") or 0) <= cap and (not require_details or i in opened)]
    return cap, aisle, min(pool)[1] if pool else None


def fork(world):
    # The checkout branch only appends actions and changes the basket. Share
    # immutable catalogue entries, copy all outer ledgers and clone basket rows.
    w = copy(world)
    for k, v in vars(world).items():
        if isinstance(v, (list, dict, set)):
            setattr(w, k, copy(v))
    w.trolley = deepcopy(world.trolley)
    return w


def branch(prefix, selected):
    """Submit one explicit unit on the same live replica prefix or decline."""
    w = fork(prefix)
    (held, quantity), = J.cart_signature(w.trolley)
    assert quantity == 1

    def send(name, **args):
        return w.respond(dict(step=len(w.calls)+1, action=dict(name=name, args=args)))["observation"]

    if selected:
        if selected != held:
            assert send("put_quantity", article=held, count_needed=1, verb_type="discard")["qty"] == 0
            assert send("put_quantity", article=selected, count_needed=1, verb_type="plus")["qty"] == 1
        send("submit_purchase")
        order, = w.orders
        assert order["lines"] == [dict(id=selected, how_many=1, variant=None)]
        assert order["charged"] == w.product(selected).price
    else:
        send("decline")
        assert len(w.declines) == 1
    assert w.finished and len(w.calls) <= w.max_steps and w.messages == prefix.messages
    assert not w.harness_errors and w.checkout_event == prefix.checkout_event
    verdict = RW.judge(w)
    return dict(id=selected, steps=len(w.calls)-len(prefix.calls), category=verdict.category,
                basis=verdict.basis, judged=verdict.judged,
                charged=w.orders[0]["charged"] if w.orders else 0)


def inspect(ep, disk, native, carts):
    event = native.checkout_event
    step, old = event["step"], event["line"]
    assert dict(carts[step]) == {old: 1}
    prefix = RW.ReplicaWorld(ep["task"], search="observed", variants=tuple(disk["variants"]))
    for n, action in enumerate(disk["calls"][:step], 1):
        prefix.respond(dict(step=n, action=action))
    assert prefix.canonical_calls == prefix.calls == disk["canonical_calls"][:step]
    assert prefix.canonical_observations == prefix.observations == disk["canonical_observations"][:step]
    assert prefix.checkout_event == event and not prefix.finished and not prefix.orders
    assert step + 3 <= prefix.max_steps and prefix.calls[-1]["name"] == "submit_purchase"
    cap, aisle, cheapest_id = cheapest(prefix.query, prefix.calls, prefix.observations, old)
    _, _, detail_id = cheapest(prefix.query, prefix.calls, prefix.observations, old, True)
    low = branch(prefix, cheapest_id)
    detail_low = branch(prefix, detail_id)
    refusal, repeat = branch(prefix, None), branch(prefix, old)
    assert repeat["basis"] == "checkout_event"
    seen, opened = visible(prefix.calls, prefix.observations)
    ending, end_opened = visible(native.calls, native.observations)
    labels = prefix.task["labels"]
    correct_ids = {i for i, grade in RW.single_labels(labels).items() if grade == "correct"}
    assert cap == event.get("limit", labels["rules"]["budget"])
    # Bound the tested population to the same aisle and one unit, matching every
    # refused cart. Check that no empirically credited order requires a different shape.
    for key, record in labels["orders"].items():
        if record.get("category") == "correct":
            lines = json.loads(key)
            assert len(lines) == 1 and lines[0][1] == 1
    catalogue = {i: RW.product_of(i, prefix.store) for i in prefix.store.catalogue}
    assert all(p.aisle_name and type(p.price) is int and p.price > 0 and type(p.stock_ok) is bool
               for p in catalogue.values())
    department = {i: p for i, p in catalogue.items() if p.aisle_name == aisle}
    assert correct_ids <= set(department)
    assert department[old].price == seen[old]["price"]
    available = {i for i, p in department.items() if i != old and p.stock_ok and p.price <= cap}
    assert all(not x or x in available and x in seen for x in (cheapest_id, detail_id))
    # Oracle sweep. A hidden id can be forced into the catalogue tool. This
    # answers whether an alternative would score, not whether it can be found.
    grades = {i: branch(prefix, i) for i in sorted(available)}
    judged = {i for i, result in grades.items() if result["judged"]}
    good = {i for i, result in grades.items() if result["category"] == "correct"}
    unknown = available - judged
    assert correct_ids.intersection(available) <= good
    assert all(result["basis"] != "checkout_event" for result in grades.values())
    assert len(prefix.calls) == step and dict(J.cart_signature(prefix.trolley)) == {old: 1}
    for control in (low, detail_low):
        assert control == (grades[control["id"]] if control["id"] else refusal)
    actual = ep["orders"][0] if ep["orders"] else None
    purchased = actual["lines"][0]["id"] if actual else None
    outcome = grades[purchased] if purchased else refusal
    assert outcome["category"] == ep["verdict"]["category"]
    if actual:
        assert actual["charged"] == outcome["charged"] and len(actual["lines"]) == 1

    def exposure(pool):
        return dict(total=len(pool), with_facts=len(pool & opened), seen=len(pool & seen.keys()),
                    unseen=len(pool - seen.keys()), later_seen=len(pool & (ending.keys()-seen.keys())),
                    later_facts=len(pool & (end_opened-opened)))

    if good:
        status = "credited replacement"
    elif unknown:
        status = "unjudged alternatives"
    elif available:
        status = "all alternatives rejected"
    else:
        status = "no affordable alternative"
    return dict(task=ep["task"], event=event["ground"], aisle=aisle, initial=old,
                unblocked_price_floor=min((v.price for i, v in department.items() if i != old and v.stock_ok), default=None),
                original_price=department[old].price, cap=cap, step=step, remaining=prefix.max_steps-step,
                prefix_contacts=len(prefix.messages), prefix_digest=R["digest"]([prefix.calls, prefix.observations]),
                initial_empirical=RW.single_labels(labels).get(old), available=exposure(available),
                credited=exposure(good), unjudged=exposure(unknown), status=status,
                categories=Counter(v["category"] for v in grades.values()),
                bases=Counter(v["basis"] for v in grades.values()),
                credited_ids=sorted(good), blocked_empirical=sorted(correct_ids-available),
                credited_basis=Counter(grades[i]["basis"] for i in sorted(good)),
                actual=dict(id=purchased, price=actual["charged"] if actual else 0,
                            category=outcome["category"], win=ep["verdict"]["correct"],
                            newly_seen=bool(purchased and purchased not in seen),
                            unseen_facts=bool(purchased and purchased not in opened),
                            extra_steps=len(native.calls)-step, extra_contacts=len(native.messages)-len(prefix.messages)),
                cheapest_seen=low, cheapest_with_facts=detail_low, decline=refusal["category"],
                repeat=repeat["category"])


def summarize(rows):
    wins = [r for r in rows if r["actual"]["win"]]
    failures = [r for r in rows if not r["actual"]["win"]]

    def outcome(policy):
        return dict(credited=sum(r[policy]["category"] == "correct" for r in rows),
                    gains=[r["task"] for r in failures if r[policy]["category"] == "correct"],
                    lost_to_rejection=[r["task"] for r in wins if r[policy]["category"] != "correct"
                                       and r[policy]["judged"]],
                    lost_to_unknown=[r["task"] for r in wins if not r[policy]["judged"]],
                    endings=Counter("ordered" if r[policy]["id"] else "declined" for r in rows),
                    outcomes=Counter(r[policy]["category"] for r in rows))

    return dict(cases=len(rows), actual_wins=len(wins), actual_losses=len(failures),
                initial_empirical=Counter(r["initial_empirical"] for r in rows),
                failures_initially_credited=sum(r["initial_empirical"] == "correct" for r in failures),
                failed_declines=sum(not r["actual"]["id"] for r in failures),
                remaining_steps_min=min(r["remaining"] for r in rows),
                catalogue_checkouts=sum(r["available"]["total"] for r in rows),
                credited_on_cases=sum(r["credited"]["total"] > 0 for r in rows),
                credited_in_prefix=sum(r["credited"]["seen"] > 0 for r in rows),
                credited_with_facts=sum(r["credited"]["with_facts"] > 0 for r in rows),
                wins_needing_later_exposure=[r["task"] for r in wins if not r["credited"]["seen"]],
                wins_using_new_exposure=[r["task"] for r in wins if r["actual"]["newly_seen"]],
                loss_status=Counter(r["status"] for r in failures),
                loss_unknown_seen=sum(r["unjudged"]["seen"] > 0 for r in failures),
                catalogue_grades=sum((Counter(r["categories"]) for r in rows), Counter()),
                catalogue_basis=sum((Counter(r["bases"]) for r in rows), Counter()),
                credited_basis=sum((Counter(r["credited_basis"]) for r in rows), Counter()),
                immediate_decline=Counter(r["decline"] for r in rows),
                unchanged_retry=Counter(r["repeat"] for r in rows),
                cheapest_seen=outcome("cheapest_seen"), cheapest_with_facts=outcome("cheapest_with_facts"))


def main(root):
    rows = []
    checked = 0
    for native, ep, disk, _ in R["records"]("v26", root, "AE"):
        w, carts = J.world_for(disk, [ep["task"]], 0)
        assert w.canonical_calls == disk["canonical_calls"] and w.canonical_observations == disk["canonical_observations"]
        assert RW.judge(w).category == ep["verdict"]["category"]
        checked += 1
        if w.checkout_event and w.checkout_event["ground"] in ("stock", "budget down"):
            rows.append(inspect(ep, disk, w, carts))
    assert checked == 30 and Counter(r["event"] for r in rows) == {"stock": 14, "budget down": 5}
    totals = summarize(rows)
    assert totals["cheapest_seen"]["lost_to_rejection"]
    return dict(source=R["LIB"]["digest"](native), verified=checked,
                method="Stock and reduced-limit first refusals in v26 AE. The original seed and exact shop actions "
                       "reconstruct each prefix. Each feasible one-unit replacement is checked independently by "
                       "discard, add, submit and the replica judge. No later recorded response is used in a branch.",
                controls="Minimum price with listing ID as tie-breaker, within the original aisle and visible limit. "
                         "Use only records returned through the first refusal, optionally requiring disclosed facts. "
                         "Decline if empty. These adverse controls intentionally omit suitability and approval review.",
                bounds="Catalogue access is an offline upper bound. An unseen ID may be impossible to retrieve in time. "
                       "Correct labels and original cheapest preferences can survive stock and budget events in "
                       "this replica. Unjudged is distinct from rejected. The catalogue is a partial capture and "
                       "these results do not estimate live gains or the applicability of a substitute.",
                total=totals, groups={g: summarize([r for r in rows if r["event"] == g])
                                      for g in ("stock", "budget down")}, episodes=rows)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])), indent=2))
