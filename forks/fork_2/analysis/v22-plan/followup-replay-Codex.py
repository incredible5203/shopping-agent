"""Recheck the 44 unresolved prior successes in v22-replay-Codex.jsonl offline.

Run from the private repository with python3 -I -B and four positional paths:
the original P2 directory, corrected checkout directory, original v22 agent
source and corrected v22 agent source. The optional fifth path is the working
agent at c7031f49e. Output is a JSON diagnostic, never a new gate result.
"""

import copy
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import sys
import tempfile
from collections import Counter


PLAN = Path("forks/fork_2/analysis/v22-plan")
MANIFEST = PLAN / "v22-replay-Codex.jsonl"
HELPER = PLAN.parent / "v21-build/cross_replay_v21.py"
WORKING = "d5d5f377e488e7ac6f6e35faee6253cbdd857dd743772a43fe99af989ba560f9"
sys.path.insert(0, str(PLAN.resolve()))
import recorded_replay as offline


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(helper, source, calls, episode):
    return helper["run"](source, copy.deepcopy(calls), episode, capture_next_request=True)


def timed_helper(paths):
    # A separate, throwaway copy of the pinned offline helper. Only the clock
    # increment changes. The equality check precedes the increment and reply.
    source = HELPER.read_text()
    old = "clock[0] += rows[n]['elapsed'] * scale"
    new = "clock[0] = max(clock[0], 1000.0 + completed_at[n])"
    require(source.count(old) == 1, "Unrecognized clock")
    with tempfile.TemporaryDirectory() as scratch:
        probe = Path(scratch) / "ticket_clock.py"
        probe.write_text(source.replace(old, new))
        helper = runpy.run_path(str(probe))
    helper["PATHS"].update(paths)
    return helper


def confirm_clock(helper, events, disk, calls, episode, native, cut):
    records, = (e["model"] for e in events if e.get("kind") == "calls")
    require(len(records) == len(calls), "Missing ticket")
    matched = []
    for row in calls:
        usage = row["response"]["usage"]
        # The first concurrent calls can be logged in a different order.
        options = [i for i, t in enumerate(records)
                   if t["model"] == row["model"] and t.get("in") == usage["prompt_tokens"]
                   and t.get("out") == usage["completion_tokens"]
                   and abs(t["seconds"] - row["elapsed"]) <= 0.1]
        require(len(options) == 1, "Ambiguous ticket")
        matched.append(options[0])
    require(len(set(matched)) == len(calls), "Repeated ticket")
    times = [records[i]["at"] + records[i]["seconds"] for i in matched]
    helper["run"].__globals__["completed_at"] = times
    offline.configure_world(helper, disk)
    for source in (native, "working"):
        result, actions = replay(helper, source, calls, episode)
        require(result.get("same") and actions == disk["calls"], "Clock retest did not fully match")
    prefix = sum(r["elapsed"] for r in calls[:cut - 1])
    total = sum(r["elapsed"] for r in calls)
    return dict(prefix_elapsed_s=round(prefix, 2), all_elapsed_s=round(total, 2),
                wall_s=episode["wall_seconds"], scaled_s=round(prefix * episode["wall_seconds"] / total, 3),
                previous_completion_s=round(max(times[:cut - 1]), 3), ticket_start_s=records[matched[cut - 1]]["at"],
                threshold_s=130, native_equal=True, working_equal=True,
                matched_requests=len(calls), matched_actions=len(disk["calls"]))


def check_episode(helper, timing, row, ep, calls, disk, native, events):
    offline.configure_world(helper, disk)
    original, actions = replay(helper, native, calls, ep)
    native_ok = original.get("same") and actions == disk["calls"]
    if native_ok:
        actual, actions = replay(helper, "working", calls, ep)
    else:
        actual = original
    cut = row["request"]
    require(bool(native_ok) == (row["status"] == "stopped_on_model_request"), "Native status changed")
    require(actual.get("first_change") == cut and actual["matched_calls"] == cut - 1, "Request index changed")
    require(len(actions) == row["step"] - 1 and actions == disk["calls"][:len(actions)], "Action prefix changed")
    require(actual["changed_fields"] == ["messages"], "Unexpected change outside messages")
    before = calls[cut - 1]["request"]["messages"]
    after = actual["next_request"]["messages"]
    i, = [i for i, (a, b) in enumerate(zip(before, after, strict=True)) if a != b]
    out = dict(run=row["run"], task=row["task"], request=cut, matched_actions=len(actions))
    if not native_ok:
        # Only the half-time reminder can differ. This is diagnostic inspection,
        # never an edit to a request passed to the proxy.
        a, b = json.dumps(before[i]), json.dumps(after[i])
        start = a.index(" Half the time is used and ")
        end = a.index("running out of time).", start) + len("running out of time).")
        require(a[:start] + a[end:] == b, "Additional difference in native request")
        out.update(cause="native_half_time", prior_charge=row["prior_charge"],
                   ticket_clock=confirm_clock(timing, events, disk, calls, ep, native, cut))
    elif row["cohort"] == "immediate":
        a, b = json.dumps(before[i]), json.dumps(after[i])
        price, = [s for s in re.findall(r" at [0-9]+", a) if a.replace(s, "", 1) == b]
        require("[cart now, by Aura's count]" in a and actions[-1]["name"] == "submit_purchase",
                "Unexpected cart context")
        require(any(e.get("kind") == "checkout_refused" and e.get("ground") == "price" for e in events),
                "Missing price refusal")
        out.update(cause="pending_price_hidden", previous_display=int(price.split()[-1]),
                   prior_charge=row["prior_charge"])
    else:
        require("judged_check" in actual["at_change"] and len(before) == 1, "Unexpected review")
        a, b = before[0]["content"], after[0]["content"]
        key = "\n\nPAYMENT EVIDENCE FROM STORE TOOLS"
        require(key in b and key not in a, "Unexpected payment section")
        head, payment = b.split(key)
        require(a.startswith(head), "Earlier review change")
        _, sep, tail = payment.partition("\n\n")
        # Compare the same native recording to the intermediate correction
        # without serving a reply at a changed request.
        intermediate, prefix = replay(helper, "corrected-v22", calls, ep)
        require(intermediate.get("first_change") == cut and prefix == actions, "Intermediate stop changed")
        require(key in intermediate["next_request"]["messages"][0]["content"], "No intermediate payment block")
        out.update(cause="review_payment", other_text_changed=(head + sep + tail != a),
                   same_as_intermediate=(intermediate["next_request"] == actual["next_request"]))
    return out


def main():
    old, checkout, original, corrected, *working = map(Path, sys.argv[1:])
    paths = {"failed-v22": original, "corrected-v22": corrected,
             "working": working[0] if working else PLAN.parents[1] / "agent_v22.py"}
    pins = {MANIFEST: "0072a690a5c4953b01cbda1759eb12e0ca1efa2cf06401ab297f02ac7ac51a48",
            HELPER: "8e3c8c7c2f359cf37441a2d734d8973389c51d1efdcf124fd8e1769486c4a0b4",
            Path(offline.__file__): "e3216fe6af0a55efc3d725b6d8a044520a66a1bc59fcc886a5ea868a0f17d300",
            original: offline.FAILED_V22_SHA, corrected: offline.CORRECTED_V22_SHA, paths["working"]: WORKING}
    require(all(digest(p) == h for p, h in pins.items()), "Input digest changed")
    helper = runpy.run_path(str(HELPER))
    helper["PATHS"].update(paths)
    timing = timed_helper(paths)
    cases = [r for r in map(json.loads, MANIFEST.read_text().splitlines())
             if r["prior_complete"] and r["status"] != "equal"]
    checked = []
    for cohort, root in (("immediate", checkout), ("failed_v22", old)):
        for run in sorted({r["run"] for r in cases if r["cohort"] == cohort}):
            directory = root / run
            os.environ["REPLICA_SHOPPER_SEED"] = run.rsplit("-s", 1)[1]
            native, episodes, calls, hashes, summary = offline.load_run(directory, helper["br"].replay.load_calls)
            require(digest(paths[native]) == summary["artifacts"]["X0"][1], "Native source changed")
            for row in (r for r in cases if r["run"] == run and r["cohort"] == cohort):
                task = row["task"]
                ep, = (e for e in episodes if e["task"] == task)
                world, trace = (directory / folder / f"X0-{task}.json" for folder in ("worlds", "events"))
                hashes.update({world: digest(world), trace: digest(trace)})
                checked.append(check_episode(helper, timing, row, ep, calls[task], json.loads(world.read_text()),
                                             native, json.loads(trace.read_text())))
            require(all(digest(p) == h for p, h in hashes.items()), "Run changed during probe")
    require(len(checked) == 44, "Incomplete prior-success set")
    require(all(digest(p) == h for p, h in pins.items()), "Input changed during probe")
    report = dict(scope="Prior complete purchases unresolved in the pinned strict replay. Diagnostic only.",
                  manifest_sha256=pins[MANIFEST], source_sha256={k: digest(v) for k, v in paths.items()},
                  standard_clock="All 44 archived first-stop indices and full executed action prefixes reproduced.",
                  ticket_clock="Two native mismatches only. Unique model, input/output token counts and duration within 0.1 s. "
                               "Advance after each exact request to the latest completed ticket time. "
                               "Both sources must reproduce every request, action, order, decline and verdict.",
                  counts=dict(Counter(r["cause"] for r in checked)), cases=checked)
    print(json.dumps(report, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
