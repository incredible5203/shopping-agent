"""Audit one new paid wave without making any model, shop or submission calls.

Run in private/oro with the v25 and v26 paid directories as arguments. Optional
--self-test takes only the v25 path and checks the detector on older records.
All shop actions here run in local replicas. A different request or a different
shop history stops the cross replay before any answer is returned.
"""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from decimal import Decimal
import json
import os
import re
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
BUILD = HERE.parent / "v26-build"
R = runpy.run_path(str(BUILD / "replay-Codex.py"))
LIB, JUDGE, CELLS, FORK = (R[k] for k in ("LIB", "JUDGE", "CELLS", "FORK"))
read, sha, digest, state = JUDGE.read, LIB["digest"], R["digest"], R["state"]
DELTA = read(BUILD / "delta-Codex.json")
CONTROLS = read(HERE.parent / "v25-paid/results-Codex.json")["cells"]
TARGETS = {(row["cell"], row["task"]) for row in read(BUILD / "replay-Codex.json")["histories"]["v25"]["changed"]}


class Stop(BaseException):
    """Stop through the miner's regular exception handlers."""


def notes(body):
    for message in body["messages"]:
        if message["role"] == "user":
            content = message["content"]
            if isinstance(content, str):
                yield content
            elif isinstance(content, list):
                yield from (block.get("text") for block in content if isinstance(block, dict))


def prefix(world, disk):
    return min(R["common"](getattr(world, key), disk[key]) for key in
               ("calls", "canonical_calls", "canonical_observations"))


def trace(path, ep, disk, rows, clock, native=None):
    """Instrument the live miner and the strict proxy, never replace a decision."""
    events = Counter()
    attempts, advised, delivered, thresholds = [], [], [], []
    observed, snapshots = {}, []
    original = LIB["replay"]

    def instrument(helper, version, records, episode):
        module = helper["run"].__globals__["module_for"](version)
        cls = module.Loom
        run, act, turn, batch = cls.run, cls.act, cls.answer_turn, cls.run_calls

        def start(a):
            p = module._env
            infer = p._inference
            w = p.world

            def check(body):
                n = p.index
                same_request = n < len(records) and body == records[n]["request"]
                size = len(w.calls)
                # Refuse even a byte-identical input on a divergent shop history.
                same_state = (native is None or n < len(native) and state(w) == native[n])
                same_store = (same_state and all(getattr(w, key) == disk[key][:size] for key in
                    ("calls", "canonical_calls", "canonical_observations"))
                    and w.messages == disk["messages"][:len(w.messages)] and w.replies == disk["replies"][:len(w.replies)])
                if not (same_request and same_store):
                    observed.update(world=w, matched=n, expected=digest(records[n]["request"]) if n < len(records) else None,
                                    unserved=digest(body), input_changed=not same_request, store_changed=not same_store)
                    raise Stop
                if attempts and attempts[-1]["note"] and attempts[-1]["note"] in notes(body):
                    delivered.append(n+1)
                return infer(body)

            p._inference = check
            return run(a)

        if hasattr(cls, "compare_gap"):
            compare, guard = cls.compare_gap, cls.gap_state

            def observe_guard(a):
                result = guard(a)
                if not a.gap_checked:
                    events["eligible_before_reserve"] += int(bool(result))
                return result

            def observe_gap(a):
                w, proxy = module._env.world, module._env
                events["threshold_checks"] += 1
                before, units = state(w), a.held_cart()
                budget = dict(spent_usd=round(a.cost, 9), soft_usd=round(a.limits.spend_soft, 9),
                              read_room=a.read_room(), steps=a.left(), tail=a.tail())
                idx = proxy.index
                if len(a.items) > 1:
                    thresholds.append(dict(loop=a.loop_calls, held_lines=len(units), required_lines=len(a.items),
                        messages=a.msg_used, process_steps=len(a.process), buys=a.buys, failed_edits=a.failed_edits,
                        pending=bool(a.pending_write or a.checkout_pending or a.checkout_quote_pending),
                        prior_hold=bool(a.gate_no or a.checkout_blocked or a.edit_hold or a.held_call),
                        reserved=bool(a.bound or a.reserve or a.held), **budget))
                # Read only actual return values from the frozen methods. Do not
                # re-evaluate a guard or populate the catalogue during diagnosis.
                gate, proofs = {}, {}

                def inspect(frame, event, result):
                    method = frame.f_code.co_name
                    if frame.f_globals is not vars(module) or method not in (
                            "gap_state", "proven_candidates", "line_proven", "need_holds"):
                        return None
                    if event != "return":
                        return inspect
                    local = frame.f_locals
                    if method == "gap_state" and not a.gap_checked:
                        gate["source_line"] = frame.f_lineno
                        if "missing" in local:
                            gate["missing"] = local["missing"]
                        if "cap" in local:
                            gate["item_cap"] = local["cap"]
                        if result:
                            gate["reason"] = "eligible before reserve and argument checks"
                        elif "words" not in local:
                            gate["reason"] = "prerequisite or resource guard"
                        elif "missing" not in local:
                            gate["reason"] = "shopper language guard"
                        elif "n" not in local:
                            gate["reason"] = "cart coverage, ownership, quantity or availability"
                        elif not local["cap"]:
                            gate["reason"] = "missing price cap"
                        elif "ids" not in local:
                            gate["reason"] = "already proven candidate"
                            assert gate.get("proven")
                        else:
                            gate["reason"] = "insufficient distinct unopened eligible rows"
                    elif method == "proven_candidates" and frame.f_back.f_code.co_name == "gap_state" and not a.gap_checked:
                        gate["proven"] = list(result or [])
                    elif method in ("need_holds", "line_proven") and local["self"] is not a:
                        if method == "need_holds" and local["strict"]:
                            proof = proofs.setdefault(local["ident"], {})
                            proof.setdefault("strict_tests", {})[local["need"]] = bool(result)
                        elif method == "line_proven" and frame.f_back.f_code.co_name == "compare_gap":
                            item = local["line"]
                            trial = local["self"]
                            row = trial.full[item]
                            if "fastening: slip-on only" in proofs.get(item, {}).get("strict_tests", {}):
                                # Keep an isolated copy for the two-factor check after replay.
                                clone = deepcopy(trial, {id(trial.models): trial.models,
                                    id(trial.trace): [], id(trial.forbid_started): trial.forbid_started})
                                clone.env.log = clone.trace.append
                                snapshots.append((item, clone))
                            facts = module._fact_block(row) or {}
                            proof = proofs.setdefault(item, {})
                            proof.update(line_proven=bool(result), price=row.get(a.price_key),
                                         fields=sorted(facts), overlapping_values={
                                             k: v for k, v in facts.items() if isinstance(v, str) and len(v) > 2
                                             and any(v.lower() in need.lower() for need in proof.get("strict_tests", {}))})
                    return inspect

                previous_trace = sys.gettrace()
                sys.settrace(inspect)
                try:
                    note = compare(a)
                finally:
                    sys.settrace(previous_trace)
                if len(a.items) > 1:
                    thresholds[-1]["eligibility"] = gate
                if not a.gap_checked:
                    assert before == state(w) and not note
                    return note
                actions = w.canonical_calls[before["actions"]:]
                assert not attempts and not (set(c["name"] for c in actions) - {"contrast_products"})
                assert len(actions) <= 1 and units == a.held_cart() and idx == proxy.index
                assert (before | {"actions": len(w.calls)}) == state(w)
                ids = actions[0]["args"]["chosen_listings"] if actions else []
                suggested = [i for i in ids if note and i in note]
                assert len(suggested) == int(bool(note))
                if suggested:
                    assert suggested[0] not in a.full
                attempts.append(dict(loop=a.loop_calls, prior_model_calls=idx, before=before, budget=budget,
                                     listings=ids, note=note, suggested=next(iter(suggested), None),
                                     proof=proofs))
                return note

            cls.compare_gap, cls.gap_state = observe_gap, observe_guard

        def watch(a, name, args, *extra, **kw):
            preview = kw.get("preview") or (extra and extra[0])
            if preview:
                events["attempts"] += 1
            editing = name == a.roles.get("cart") and not a.pending_write and bool(a.chosen or a.choice_due())
            failures, sent = a.failed_edits, a.env.count
            result = act(a, name, args, *extra, **kw)
            if editing and result is None and a.failed_edits > failures and a.env.count == sent:
                events["choice_no_dispatch"] += 1
                if sys._getframe(1).f_code.co_name == "carry_out":
                    events["direct_choice"] += 1
                    if not getattr(a, "edit_hold", "") and not a.checkout_blocked:
                        events["choice_as_network"] += 1
            return result

        def grouped(a, calls):
            replies = batch(a, calls)
            editing = {c["id"] for c in calls if c["function"]["name"] == a.roles.get("cart")}
            events["batch_edit_skips"] += sum(cid in editing and text.startswith("Not run: a previous cart change")
                                               for cid, text in replies)
            return replies

        def answer(a, content, calls):
            if a.step == disk["max_steps"]-1:
                events["last_step_tool_turns"] += 1
            if getattr(a, "advised_turn", -1) != a.loop_calls:
                return turn(a, content, calls)
            w = module._env.world
            before = len(w.calls)
            names, decline = [], False
            for call in calls:
                fn = call["function"]
                name, args = fn["name"], fn.get("arguments")
                names.append(name)
                if isinstance(args, str):
                    args = module._json_obj(args)
                if name == a.roles.get("refuse") and isinstance(args, dict) and a.is_refuse(name, deepcopy(args)):
                    decline = True
            response = turn(a, content, calls)
            suffix = w.canonical_calls[before:]
            suggested = attempts[-1]["suggested"]
            advised.append(dict(model_tools=names, proposed_decline=decline,
                                proposed_suggestion=any(suggested in str(c["function"].get("arguments")) for c in calls),
                                store_actions=[c["name"] for c in suffix], after=state(w)))
            return response

        cls.act, cls.run, cls.answer_turn, cls.run_calls = watch, start, answer, grouped
        return original(helper, version, records, episode)

    LIB["replay"] = instrument
    try:
        try:
            result = R["replay"](path, ep, disk, rows, clock)
        except Stop:
            w = observed.pop("world")
            return dict(exact=False, prefix=prefix(w, disk), end=state(w), **observed,
                        preview=attempts)
    finally:
        LIB["replay"] = original
    info = result["summary"]
    if not info["exact"]:
        return dict(exact=False, matched=info["matched"], prefix=info["store_prefix"],
                    end=info["end"], preview=attempts)
    a = result["agent"]
    blocks = [entry for entry in a.trace if entry["kind"] == "checkout_blocked"]
    events.update(checkout_vetoes=len(blocks), last_step_vetoes=sum(e["step"] == disk["max_steps"]-1 for e in blocks))
    assert events["attempts"] == len(attempts) <= 1
    for item, clone in snapshots:
        # Diagnostic only. Neither the new wording nor its result entered a request.
        proof = attempts[0]["proof"][item]
        proof["isolated_strict_tests_after_replay"] = {
            need: clone.need_holds(item, need, True)
            for need in ("fastening: slip-on only", "fastening: slip-on", "closure: slip-on only", "closure: slip-on")}
        assert proof["isolated_strict_tests_after_replay"]["fastening: slip-on only"] == proof["line_proven"]
    assert not advised or delivered
    assert all(len(entry["listings"]) <= 4 for entry in attempts)
    events.update(comparisons=sum(bool(e["listings"]) for e in attempts),
                  generated=sum(bool(e["note"]) for e in attempts), delivered_requests=len(delivered),
                  proposed_declines=sum(e["proposed_decline"] for e in advised),
                  advised_declines=sum("decline" in e["store_actions"] for e in advised))
    return dict(exact=True, matched=info["matched"], prefix=info["store_prefix"], states=result["states"],
                events=+events, vetoes=Counter(e["why"] for e in blocks), attempts=attempts,
                delivered=delivered, advised=advised, thresholds=thresholds)

def outcome(ep):
    tasks = ep["task"].split("+")
    grades = JUDGE.goal_outcomes(ep, tasks, next(iter(ep["orders"]), None))
    return dict(correct=bool(ep["verdict"]["correct"]), ordered=bool(ep["orders"]),
                declined=bool(ep["declines"]), grades=list(grades.values()),
                items=sum(g == "correct" for g in grades.values()) if len(tasks) > 1 else 0)


def source(version):
    artifact = FORK / f"agent_v{version}.py"
    assert sha(artifact) == read(artifact.with_suffix(".json"))["artifact"]["sha256"]
    assert sha(artifact) == DELTA["candidate" if version == 26 else "base"]
    return artifact


def sample(job):
    name, previous, current, testing = job
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    base = source(25)
    trial = source(26)
    assert sha(trial) == DELTA["candidate"]
    old = previous / (name+"-v25-s0")
    for filename, pin in CONTROLS[name]["v25"]["records_sha256"].items():
        assert sha(old / filename) == pin
    _, control = JUDGE.load_run(old, sha(base), CELLS[name][1])
    earlier = {ep["task"]: ep for ep in control}
    folder = old if testing else current / (name+"-v26-s0")
    native_path, other_path = (base, trial) if testing else (trial, base)
    pin = sha(native_path)
    _, episodes = JUDGE.load_run(folder, pin, CELLS[name][1])
    artifact, = (folder / "artifacts").glob("X0-*.py")
    assert sha(artifact) == pin and {e["task"] for e in episodes} == earlier.keys()
    for field in ("jobs", "workers", "limit_usd", "per_episode_calls"):
        assert read(old / "plan.json")[field] == read(folder / "plan.json")[field]
    calls = defaultdict(list)
    with (folder / "calls.jsonl").open() as stream:
        for record in map(json.loads, stream):
            calls[record["episode"]].append(record)
    assert calls.keys() == {ep["episode"] for ep in episodes}
    cases = []
    for ep in sorted(episodes, key=lambda x: x["task"]):
        task = ep["task"]
        rows = calls[ep["episode"]]
        disk = read(folder / "worlds" / ("X0-"+task+".json"))
        assert len(rows) == ep["inference_calls"] and disk["orders"] == ep["orders"]
        assert disk["declines"] == ep["declines"] and task == disk["task"]
        recorded = outcome(ep)
        wire = [n for n, row in enumerate(rows, 1)
                if any(re.fullmatch(r"Item [0-9]+ comparison\. [\w.-]+ in stock at [0-9.e+-]+\. Verify fit and permission\. Cart unchanged\.", text)
                       for text in notes(row["request"]) if text)]
        case = dict(cell=name, task=task, earlier=outcome(earlier[task]), recorded=recorded,
                    planning_target=(name, task) in TARGETS, wire_advisories=wire,
                    requests=len(rows), actions=len(disk["calls"]), contacts=len(disk["messages"]))
        # An absent provider body is not an excuse to construct one.
        if not rows or any(r["status"] != 200 or not r.get("response") for r in rows):
            case.update(clock=None, native_error="absent or failed inference response")
            cases.append(case)
            continue
        for provider in (False, True):
            if provider and not all(isinstance(r["response"].get("created"), (float, int)) for r in rows):
                break
            native = trace(native_path, ep, disk, rows, provider)
            if native["exact"]:
                break
        if not native["exact"]:
            case.update(clock=None, native_error=native)
            cases.append(case)
            continue
        assert wire == native["delivered"], (task, wire, native["delivered"])
        case["clock"] = "provider estimate" if provider else "scaled elapsed"
        cross = trace(other_path, ep, disk, rows, provider, native.pop("states"))
        cross.pop("states", None)
        case["cross_exact"] = cross["exact"]
        if not cross["exact"]:
            case["divergence"] = cross
        case.update({k: native[k] for k in ("events", "vetoes", "attempts", "delivered", "advised", "thresholds")})
        if native["attempts"]:
            attempt, = native["attempts"]
            i = attempt["suggested"]
            suffix = disk["canonical_calls"][attempt["before"]["actions"]+int(bool(attempt["listings"])):]
            case["after_comparison"] = dict(
                actions=Counter(c["name"] for c in suffix),
                suggested_edited=bool(i and any(c["name"] == "put_quantity" and i in str(c["args"]) for c in suffix)),
                suggested_ordered=bool(i and any(line["id"] == i for order in disk["orders"] for line in order["lines"])),
                advisory_request_usd=str(sum(Decimal(str(rows[n-1]["cost"])) for n in native["delivered"]))
                    if all(rows[n-1].get("cost_reported") for n in native["delivered"]) else None)
        cases.append(case)
    files = ("calls.jsonl", "episodes.jsonl", "summary.json", "plan.json")
    hashes = {key: sha(folder / key) for key in files}
    if not testing:
        assert hashes == read(HERE / "results-Codex.json")["cells"][name]["v26"]["records_sha256"]
    return name, hashes, cases


def summarize(rows):
    exact = [r for r in rows if r["clock"]]
    baskets = [r for r in rows if "+" in r["task"]]
    by_pair = Counter(str(int(r["earlier"]["correct"])) + str(int(r["recorded"]["correct"])) for r in rows)
    activity = Counter(dict.fromkeys(("threshold_checks", "eligible_before_reserve", "attempts", "comparisons",
        "generated", "delivered_requests", "proposed_declines", "advised_declines", "choice_no_dispatch",
        "direct_choice", "choice_as_network", "batch_edit_skips", "checkout_vetoes", "last_step_vetoes",
        "last_step_tool_turns"), 0))
    for row in exact:
        activity.update(row["events"])
    return dict(episodes=len(rows), native_exact=len(exact), clocks=Counter(r["clock"] or "unmatched" for r in rows),
                cross_exact=sum(r["cross_exact"] for r in exact), credited=sum(r["recorded"]["correct"] for r in rows),
                cross_exact_credited=sum(r["cross_exact"] and r["recorded"]["correct"] for r in exact),
                baskets=len(baskets), basket_positions=sum(len(r["recorded"]["grades"]) for r in baskets),
                credited_positions=sum(r["recorded"]["items"] for r in baskets),
                ordered_baskets=sum(r["recorded"]["ordered"] for r in baskets),
                complete_baskets=sum(r["recorded"]["correct"] for r in baskets),
                pairs=by_pair, pairs_on_exact_cross=Counter(
                    str(int(r["earlier"]["correct"])) + str(int(r["recorded"]["correct"])) for r in exact if r["cross_exact"]),
                recorded_advisory_requests=sum(len(r["wire_advisories"]) for r in rows),
                checks_reached=sum(bool(r["events"]["threshold_checks"]) for r in exact),
                baskets_reaching_checks=sum(bool(r["thresholds"]) for r in exact),
                baskets_one_line_short_at_check=sum(any(e["held_lines"]+1 == e["required_lines"]
                                                       for e in r["thresholds"]) for r in exact),
                attempted_no_note=sum(bool(r["attempts"]) and not r["delivered"] for r in exact),
                advised_episodes=sum(bool(r["delivered"]) for r in exact),
                checked_no_attempt=sum(bool(r["events"]["threshold_checks"]) and not r["attempts"] for r in exact),
                observed_events=activity)


def main(previous, current=None, testing=False):
    jobs = [(cell, previous, current, testing) for cell in CELLS]
    folders, all_rows = {}, []
    with ProcessPoolExecutor(max_workers=5) as pool:
        for name, hashes, rows in pool.map(sample, jobs):
            folders[name] = hashes
            all_rows.extend(rows)
    assert len(all_rows) == len({(r["cell"], r["task"]) for r in all_rows}) == 74
    totals = summarize(all_rows)
    if testing:
        assert totals["native_exact"] == 74 and totals["cross_exact"] == 72, totals
        differences = [r for r in all_rows if not r["cross_exact"]]
        assert {(r["cell"], r["task"]) for r in differences} == TARGETS
        for case in differences:
            cross = case["divergence"]
            assert cross["input_changed"] and cross["store_changed"] and cross["preview"][0]["note"]
            assert cross["matched"] + 1 == case["requests"]
        return dict(self_test="v26 on 74 older v25 recordings", totals=totals, stopped_before_reply=differences)
    selected = [r for r in all_rows if (r["cell"], r["task"]) in TARGETS or "+" in r["task"] or
                r["wire_advisories"] or not r.get("cross_exact") or r["earlier"]["correct"] != r["recorded"]["correct"] or
                r.get("events", {}).get("choice_no_dispatch") or r.get("events", {}).get("checkout_vetoes")]
    return dict(sources=dict(v25=DELTA["base"], v26=DELTA["candidate"]), records=folders,
                method=["Paired labels use the prior v25 and fresh v26 recordings, in that order.",
                        "Cross replay runs frozen v25 on v26 inputs and stops before a changed request or shop prefix.",
                        "Only fully reproduced native histories contribute internal events.",
                        "Threshold checks can fail eligibility. A preview attempt may produce no store action or no delivered note.",
                        "A matching cross replay does not establish that different model outputs would have been equally likely."],
                totals=totals, groups={cell: summarize([r for r in all_rows if r["cell"] == cell]) for cell in CELLS},
                selected=selected, all_episode_digest=digest(all_rows))


if __name__ == "__main__":
    if sys.argv[1] == "--self-test":
        result = main(Path(sys.argv[2]), testing=True)
    else:
        result = main(*map(Path, sys.argv[1:]))
    print(json.dumps(result, indent=2))
