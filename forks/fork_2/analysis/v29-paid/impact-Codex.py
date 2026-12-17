"""Offline replay of v29 on recorded inputs, with frozen v28 and v27 controls."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v27-paid"
I = runpy.run_path(str(OLD / "impact-Codex.py"))
R, LIB, FORK, CELLS, sha, read = (I[k] for k in ("R", "LIB", "FORK", "CELLS", "sha", "read"))
TRIALS = read(HERE.parent / "v29-build/sources-Codex.json")["trials"]
PINS = {"v27": I["PINS"]["v27"], "v28": TRIALS["base"]["sha256"], "v29": TRIALS["narrow"]["sha256"]}
SOURCES = {k: FORK / ("agent_" + k + ".py") for k in PINS}
CREDIT = {(r["cell"], r["task"]): r["correct"]
          for r in map(json.loads, (OLD / "episodes-Codex.jsonl").read_text().splitlines())}
COUNTERS = ("replies", "new_order_refusal", "cart_stop_set", "cart_stop_lifted",
            "refresh_calls", "reserve_window", "skipped_preparation", "choice_no_dispatch",
            "direct_choice", "choice_as_network", "checkout_vetoes", "last_step_vetoes")


def trace(version, episode, disk, rows, clock, states=None):
    """Observe the original decisions behind the existing strict replay proxy."""
    events = Counter()
    original = LIB["replay"]

    def instrument(helper, slot, records, ep):
        module = helper["run"].__globals__["module_for"](slot)
        cls = module.Loom
        reply, refresh, role = cls.note_reply, cls.refresh_checkout, cls.role
        views = []

        def observe_reply(a, *args, **kwargs):
            before = bool(getattr(a, "cart_cancelled", False))
            old = bool(a.cancelled_order)
            result = reply(a, *args, **kwargs)
            after = bool(getattr(a, "cart_cancelled", False))
            events["replies"] += 1
            events["new_order_refusal"] += int(bool(a.cancelled_order) and not old)
            events["cart_stop_set"] += int(after and not before)
            events["cart_stop_lifted"] += int(before and not after)
            return result

        def observe_role(a, name):
            if name == "cart_view" and sys._getframe(1).f_code is refresh.__code__:
                views.append(a.step)
            return role(a, name)

        def observe_refresh(a):
            start, sent = len(views), a.env.count
            reserve = a.max_steps - a.step <= 1 and (not a.process or a.msg_used >= a.msg_limit)
            result = refresh(a)
            skipped = len(views) == start
            assert skipped == (version == "v29" and reserve)
            if reserve:
                assert a.env.count == sent
            events["refresh_calls"] += 1
            events["reserve_window"] += int(reserve)
            events["skipped_preparation"] += int(skipped)
            return result

        cls.note_reply, cls.refresh_checkout, cls.role = observe_reply, observe_refresh, observe_role
        return original(helper, slot, records, ep)

    LIB["replay"] = instrument
    try:
        result = I["trace"](SOURCES[version], episode, disk, rows, clock, states)
    finally:
        LIB["replay"] = original
    if result["exact"]:
        assert result["matched"] == len(rows) and result["prefix"] == len(disk["calls"])
        result["observed"] = +events
    return result


def group(job):
    root, version, name, offset, parts, history = job
    R["PLAN"]["HISTORY"] = history
    out = []
    for i, (path, ep, disk, rows) in enumerate(R["records"](version, root, name)):
        if i % parts != offset:
            continue
        assert path == SOURCES[version] and sha(path) == PINS[version]
        # The logger appends responses on completion. Verify the raw hashes in
        # records(), then use the dispatch numbers without modifying the files.
        rows.sort(key=lambda r: r["call"])
        assert len(rows) == ep["inference_calls"] and all(
            r["call"] == j and r["status"] == 200 and r["cost_reported"]
            and r["cost"] == r["response"]["usage"]["cost"] for j, r in enumerate(rows, 1))
        case = dict(cell=name, task=ep["task"], credited=bool(ep["verdict"]["correct"]),
                    v27_credit=CREDIT[name, ep["task"]], requests=len(rows), actions=len(disk["calls"]),
                    contacts=len(disk["messages"]), purchases=len(disk["orders"]),
                    attempts=sum(c["name"] == "submit_purchase" for c in disk["canonical_calls"]))
        out.append(case)
        for clock in (False, True):
            if clock and (not rows or not all(isinstance(r["response"].get("created"), (float, int)) for r in rows)):
                break
            native = trace(version, ep, disk, rows, clock)
            if native["exact"]:
                break
        case[version] = native
        if not native["exact"]:
            continue
        case["clock"] = "provider estimate" if clock else "scaled elapsed"
        states = native.pop("states")
        for other in SOURCES:
            if other != version:
                result = trace(other, ep, disk, rows, clock, states)
                result.pop("states", None)
                case[other] = result
    return out


def summarize(rows):
    by_version = {}
    for version in SOURCES:
        exact = [r for r in rows if r.get(version, {}).get("exact")]
        observed = {k: Counter() for k in ("events", "holds", "vetoes", "episodes_with")}
        for r in exact:
            sample = r[version]
            for k in ("holds", "vetoes"):
                observed[k].update(sample[k])
            for k in COUNTERS:
                n = sample["events"].get(k, 0) + sample["observed"].get(k, 0)
                observed["events"][k] += n
                observed["episodes_with"][k] += int(n > 0)
        assert observed["events"]["choice_no_dispatch"] == sum(observed["holds"].values())
        by_version[version] = dict(
            complete=len(exact), credited_on_complete=sum(r["credited"] for r in exact),
            matched_requests=sum(r[version]["matched"] for r in rows if version in r),
            matched_actions=sum(r[version]["prefix"] for r in rows if version in r),
            incomplete=Counter(r.get(version, {}).get("reason", "native incomplete")
                               for r in rows if not r.get(version, {}).get("exact")), **observed)
    return dict(episodes=len(rows), credited=sum(r["credited"] for r in rows),
                paid_pairs=Counter(f'{int(r["v27_credit"])}{int(r["credited"])}' for r in rows),
                clocks=Counter(r.get("clock", "native incomplete") for r in rows),
                requests=sum(r["requests"] for r in rows), actions=sum(r["actions"] for r in rows),
                contacts=sum(r["contacts"] for r in rows), purchases=sum(r["purchases"] for r in rows),
                repeat_orders=sum(r["attempts"] > 1 and r["purchases"] for r in rows),
                repeat_wins=sum(r["attempts"] > 1 and r["credited"] for r in rows), replay=by_version)


def check_stops(root, history):
    """Deliberately corrupt a disposable v27 record at four independent boundaries."""
    R["PLAN"]["HISTORY"] = history
    _, ep, disk, rows = next(R["records"]("v27", root, "smoke-single"))
    rows.sort(key=lambda r:r["call"])
    assert len(rows) >= 3 and disk["messages"]
    reference = trace("v27", ep, disk, rows, False)
    assert reference["exact"]
    states = reference["states"]
    probes = {
        "model request": (disk, [*rows[:2], dict(rows[2], request={}), *rows[3:]], states),
        "store action or observation": (dict(disk, canonical_observations=[{}, *disk["canonical_observations"][1:]]),
                                        rows, states),
        "shopper exchange": (dict(disk, messages=["changed", *disk["messages"][1:]]), rows, states),
        "store state before request": (disk, rows, [{}, *states[1:]]),
    }
    results = {}
    for reason, inputs in probes.items():
        world, calls, checks = inputs
        outcome = trace("v29", ep, world, calls, False, checks)
        assert not outcome["exact"] and outcome["reason"] == reason
        results[reason] = outcome
    assert results["model request"]["matched"] == 2
    assert results["store action or observation"]["prefix"] == 0
    assert results["store state before request"]["matched"] == 0
    return results


def main(root, testing, workers):
    for v, source in SOURCES.items():
        record = read(source.with_suffix(".json"))
        assert record["gates"]["ok"] and sha(source) == PINS[v] == record["artifact"]["sha256"]
    version = "v27" if testing else "v29"
    history = read((OLD if testing else HERE) / "results-Codex.json")["cells"]
    jobs = []
    for name in CELLS:
        parts = 3 if CELLS[name][0] == 1 else 1
        jobs.extend((root, version, name, i, parts, history) for i in range(parts))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = [r for group_rows in pool.map(group, jobs) for r in group_rows]
    rows.sort(key=lambda r: (r["cell"], r["task"]))
    assert len(rows) == len(CREDIT) == 74 and {(r["cell"], r["task"]) for r in rows} == CREDIT.keys()
    totals = summarize(rows)
    assert totals["credited"] == sum(history[k][version]["exact"] for k in CELLS)
    if testing:
        previous = read(OLD / "impact-Codex.json")
        expected = {(r["cell"],r["task"]):r["native"] for r in previous["episodes"]}
        for row in rows:
            native = {k:v for k,v in row[version].items() if k != "observed"}
            assert native == expected[row["cell"], row["task"]]
        assert all(t["complete"] == 74 and t["credited_on_complete"] == 52 for t in totals["replay"].values())
    assert all(sha(source) == PINS[v] for v,source in SOURCES.items())
    return dict(native=version, sources=PINS, stop_probes=check_stops(root, history) if testing else None,
                method=["Only the original wave paid for these responses. Cross replays use its exact clock and inputs.",
                        "Stop before reusing a response after a changed request, store action, observation, exchange or state.",
                        "Counters require complete replays. Matched actions and requests include verified prefixes.",
                        "Paid pair codes place the older v27 credit first. Replayed outcomes are not independent grades."],
                totals=totals, groups={k:summarize([r for r in rows if r["cell"] == k]) for k in CELLS},
                episodes=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="use v27 records and verify the prior native evidence")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("paid", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Replay requires assertions enabled.")
    print(json.dumps(main(args.paid, args.self_test, args.workers), indent=1))
