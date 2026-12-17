"""Reproduce the native archive before testing the other frozen source on its inputs.

Run from private/oro with the v27 paid directory. For a reverse-direction
sanity check use --self-test with the v26 paid directory. No network calls.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import copy
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v26-paid"
PREV = runpy.run_path(str(OLD / "impact-Codex.py"))
R, LIB, FORK, CELLS, sha, read, state, digest = (
    PREV[k] for k in ("R", "LIB", "FORK", "CELLS", "sha", "read", "state", "digest"))
BUILD = read(HERE.parent / "v27-build/source-Codex.json")
PINS = {"v26": BUILD["control"]["sha256"], "v27": BUILD["trials"]["actual"]["sha256"]}
SOURCES = {v: FORK / f"agent_{v}.py" for v in PINS}
PREVIOUS = {(r["cell"], r["task"]): r["correct"]
            for r in map(json.loads, (OLD / "episodes-Codex.jsonl").read_text().splitlines())}
COUNTS = ("short_range_calls", "short_range_vetoes", "threshold_checks", "attempts", "comparisons",
          "assessments", "shared_bindings", "shared_trace", "changed_live_bindings", "changed_live_trace",
          "generated", "delivered_requests", "choice_no_dispatch", "direct_choice", "choice_as_network",
          "checkout_vetoes", "last_step_vetoes")


def trace(path, ep, disk, rows, clock, states=None):
    events, previews, notes, stopped = Counter(), [], [], {}
    holds = Counter()
    original = LIB["replay"]

    def instrument(helper, version, records, episode):
        module = helper["run"].__globals__["module_for"](version)
        cls = module.Loom
        run, act, gap = cls.run, cls.act, cls.compare_gap
        assess = {}

        def start(agent):
            proxy = module._env
            infer, dispatch, w = proxy._inference, proxy._environment, proxy.world

            def stop(reason, body=None):
                if stopped:
                    raise PREV["Stop"]
                n = proxy.index
                stopped.update(exact=False, reason=reason, matched=n, prefix=PREV["prefix"](w, disk))
                if body is not None:
                    stopped.update(unserved=digest(body), expected=digest(records[n]["request"])
                                   if n < len(records) else None)
                raise PREV["Stop"]

            def environment(body):
                if stopped:
                    raise PREV["Stop"]
                size = len(w.calls)
                result = dispatch(body)
                end = len(w.calls)
                if any(getattr(w, key)[size:] != disk[key][size:end] for key in
                       ("calls", "canonical_calls", "canonical_observations")):
                    stop("store action or observation")
                if w.messages != disk["messages"][:len(w.messages)] or w.replies != disk["replies"][:len(w.replies)]:
                    stop("shopper exchange")
                return result

            def request(body):
                if stopped:
                    raise PREV["Stop"]
                n = proxy.index
                if n >= len(records) or body != records[n]["request"]:
                    stop("model request", body)
                if states is not None and (n >= len(states) or state(w) != states[n]):
                    stop("store state before request", body)
                events["delivered_requests"] += int(bool(notes) and notes[-1] in PREV["notes"](body))
                return infer(body)

            proxy._environment, proxy._inference = environment, request
            return run(agent)

        def watch(a, name, args, preview=False):
            editing = name == a.roles.get("cart") and not a.pending_write
            failed, sent = a.failed_edits, a.env.count
            result = act(a, name, args, preview)
            if preview:
                events["attempts"] += 1
            if editing and result is None and a.failed_edits > failed and a.env.count == sent:
                events["choice_no_dispatch"] += 1
                holds[a.edit_hold or "no edit reason"] += 1
                if sys._getframe(1).f_code.co_name == "carry_out":
                    events["direct_choice"] += 1
                    events["choice_as_network"] += int(not a.edit_hold and not a.checkout_blocked)
            return result

        def clone(live):
            # The read and its eligibility checks can legitimately populate
            # the live cache. Snapshot at the original shallow copy only.
            trial = copy(live)
            assess.update(trial=trial, snapshot={k: repr(v) for k, v in vars(live).items()},
                          keys=len(getattr(live, "bindings", {})), entries=len(live.trace))
            return trial

        def compare(a):
            events["threshold_checks"] += 1
            assess.clear()
            w = module._env.world
            before = state(w)
            note = gap(a)
            suffix = w.canonical_calls[before["actions"]:]
            if suffix or note or "trial" in assess:
                assert [c["name"] for c in suffix] in ([], ["contrast_products"])
                assert state(w) == dict(before, actions=len(w.calls))
                item = dict(after_actions=len(w.calls), store_reads=len(suffix), advisory=bool(note))
                events["comparisons"] += len(suffix)
                if note:
                    events["generated"] += 1
                    notes.append(note)
                if "trial" in assess:
                    trial, bindings = assess["trial"], getattr(a, "bindings", None)
                    prior = assess["snapshot"]
                    now = {k: repr(v) for k, v in vars(a).items()}
                    changed = sorted(k for k in prior.keys() | now.keys() if prior.get(k) != now.get(k))
                    flags = dict(shared_bindings=bindings is not None and bindings is getattr(trial, "bindings", None),
                                 shared_trace=a.trace is trial.trace, changed_live_bindings="bindings" in changed,
                                 changed_live_trace="trace" in changed)
                    item.update(binding_keys_before=assess["keys"], trace_before=assess["entries"],
                                changed_live_fields=changed, **flags)
                    events["assessments"] += 1
                    events.update(flags)
                previews.append(item)
            assess.clear()
            return note

        if hasattr(cls, "short_range"):
            check = cls.short_range

            def measurement(a, ident):
                events["short_range_calls"] += 1
                result = check(a, ident)
                events["short_range_vetoes"] += int(bool(result))
                return result

            cls.short_range = measurement
        module.copy = SimpleNamespace(copy=clone)
        cls.run, cls.act, cls.compare_gap = start, watch, compare
        return original(helper, version, records, episode)

    LIB["replay"] = instrument
    try:
        result = R["replay"](path, ep, disk, rows, clock)
    except PREV["Stop"]:
        return stopped
    finally:
        LIB["replay"] = original
    if stopped:
        return stopped
    info = result["summary"]
    if not info["exact"]:
        return dict(exact=False, reason="different ending", matched=info["matched"], prefix=info["store_prefix"])
    w = result["world"]
    assert w.orders == disk["orders"] and w.declines == disk["declines"]
    blocks = [t for t in result["agent"].trace if t["kind"] == "checkout_blocked"]
    vetoes = Counter(t["why"] for t in blocks)
    events.update(checkout_vetoes=len(blocks), last_step_vetoes=sum(t["step"] == disk["max_steps"]-1 for t in blocks))
    assert events["short_range_vetoes"] == vetoes["Insufficient measurement range"]
    return dict(exact=True, states=result["states"], events=+events, vetoes=vetoes, previews=previews, holds=holds,
                matched=info["matched"], prefix=info["store_prefix"])


def sample(job):
    root, version, other, name, offset, parts, history = job
    R["PLAN"]["HISTORY"] = history
    cases = []
    for j, (path, ep, disk, rows) in enumerate(R["records"](version, root, name)):
        if j % parts != offset:
            continue
        # The provider logger appends completed responses. Replay the original
        # dispatch sequence after verifying the raw log in records().
        rows.sort(key=lambda r: r["call"])
        assert [r["call"] for r in rows] == list(range(1, ep["inference_calls"]+1))
        task = ep["task"]
        win = bool(ep["verdict"]["correct"])
        case = dict(cell=name, task=task, credited=win, v26_credit=PREVIOUS[name, task],
                    requests=len(rows), actions=len(disk["calls"]), contacts=len(disk["messages"]),
                    repeat=sum(c["name"] == "submit_purchase" for c in disk["canonical_calls"]) > 1)
        cases.append(case)
        if not rows or any(r["status"] != 200 or not r.get("response") for r in rows):
            case["native"] = dict(exact=False, reason="missing or failed inference response")
            continue
        for provider in (False, True):
            if provider and not all(isinstance(r["response"].get("created"), (float, int)) for r in rows):
                break
            native = trace(path, ep, disk, rows, provider)
            if native["exact"]:
                break
        case["native"] = native
        if native["exact"]:
            case["clock"] = "provider estimate" if provider else "scaled elapsed"
            cross = trace(SOURCES[other], ep, disk, rows, provider, native.pop("states"))
            cross.pop("states", None)
            case["cross"] = cross
    return cases


def summarize(rows):
    native = [r for r in rows if r["native"]["exact"]]
    cross = [r for r in native if r["cross"]["exact"]]

    def activity(items, key):
        events = Counter(dict.fromkeys(COUNTS, 0))
        vetoes = Counter()
        holds = Counter()
        for r in items:
            events.update(r[key]["events"])
            vetoes.update(r[key]["vetoes"])
            holds.update(r[key]["holds"])
        assert sum(holds.values()) == events["choice_no_dispatch"]
        return dict(events=events, vetoes=vetoes, holds=holds,
                    episodes_by_event={e: sum(bool(r[key]["events"].get(e)) for r in items) for e in COUNTS})

    def pairs(items):
        return Counter(f'{int(r["v26_credit"])}{int(r["credited"])}' for r in items)

    return dict(episodes=len(rows), credited=sum(r["credited"] for r in rows), native_exact=len(native),
                cross_exact=len(cross), cross_exact_credited=sum(r["credited"] for r in cross),
                clocks=Counter(r["clock"] for r in native), pairs=pairs(rows), pairs_on_exact_cross=pairs(cross),
                requests=sum(r["requests"] for r in rows), actions=sum(r["actions"] for r in rows),
                contacts=sum(r["contacts"] for r in rows), matched_requests=sum(r["cross"]["matched"] for r in native),
                matched_actions=sum(r["cross"]["prefix"] for r in native),
                repeat_credit=sum(r["repeat"] and r["credited"] for r in rows),
                native=activity(native, "native"), cross=activity(cross, "cross"))


def check_stops(root, history):
    R["PLAN"]["HISTORY"] = history
    path, ep, disk, rows = next(R["records"]("v26", root, "smoke-single"))
    for clock in (False, True):
        trial = trace(path, ep, disk, rows, clock)
        if trial["exact"]:
            break
    assert trial["exact"]
    states = trial["states"]
    changed = [*rows[:2], dict(rows[2], request={}), *rows[3:]]
    request = trace(path, ep, disk, changed, clock, states)
    assert request["reason"] == "model request" and request["matched"] == 2
    store = trace(path, ep, dict(disk, canonical_calls=[{}, *disk["canonical_calls"][1:]]), rows, clock, states)
    assert store["reason"] == "store action or observation" and store["prefix"] == 0
    # The miner can launch another inference while handling an earlier
    # response. Once stopped, no such call can overwrite the first difference.
    before = trace(path, ep, disk, rows, clock, [{}, *states[1:]])
    assert before["reason"] == "store state before request" and before["matched"] == 0
    assert before["unserved"] == before["expected"]


def main(root, testing):
    version, other = ("v26", "v27") if testing else ("v27", "v26")
    for v, source in SOURCES.items():
        record = read(source.with_suffix(".json"))
        assert record["gates"]["ok"] and sha(source) == PINS[v] == record["artifact"]["sha256"]
    history = read((OLD if testing else HERE) / "results-Codex.json")["cells"]
    jobs = []
    for name in CELLS:
        parts = 3 if CELLS[name][0] == 1 else 1
        jobs.extend((root, version, other, name, i, parts, history) for i in range(parts))
    with ProcessPoolExecutor(max_workers=5) as pool:
        rows = [r for group in pool.map(sample, jobs) for r in group]
    rows.sort(key=lambda r: (r["cell"], r["task"]))
    assert len(rows) == len(PREVIOUS) == 74 and {(r["cell"], r["task"]) for r in rows} == PREVIOUS.keys()
    totals = summarize(rows)
    if testing:
        prior = read(OLD / "impact-Codex.json")["totals"]
        assert totals["cross_exact"] == totals["native_exact"] == 74 and totals["credited"] == 50
        for event in set(prior["observed_events"]) & set(COUNTS):
            assert totals["native"]["events"][event] == prior["observed_events"][event], event
        assert totals["native"]["events"]["shared_trace"] == totals["native"]["events"]["shared_bindings"] == 1
        assert totals["cross"]["events"]["shared_trace"] == totals["cross"]["events"]["shared_bindings"] == 0
        assert totals["cross"]["events"]["short_range_calls"] == 73
        assert totals["cross"]["events"]["short_range_vetoes"] == 0
        check_stops(root, history)
    return dict(native=version, cross=other, sources=PINS,
                method=["First reproduce the recorded source. Only then replay the other frozen source on the same clock.",
                        "A changed action, observation, shopper exchange, request or pre-request state stops reuse.",
                        "Counters require a complete replay for the corresponding source. Pair codes put paid v26 first.",
                        "The comparison mutation window begins at the shallow copy and ends when compare_gap returns.",
                        "No continuation is estimated for a changed input. Identical replays do not attribute paid score changes."],
                totals=totals, groups={k: summarize([r for r in rows if r["cell"] == k]) for k in CELLS},
                episodes=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("paid", type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Replay requires assertions enabled.")
    print(json.dumps(main(args.paid, args.self_test), indent=2))
