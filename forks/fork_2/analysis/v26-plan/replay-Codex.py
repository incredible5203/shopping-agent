"""Paired offline planning replay. Stop at the first new model input."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = runpy.run_path(str(HERE.parent / "v25-paid/blocking-Codex.py"))
LIB, JUDGE, CELLS = OLD["LIB"], OLD["JUDGE"], OLD["CELLS"]
HISTORY = JUDGE.read(HERE.parent / "v25-paid/results-Codex.json")["cells"]


def run(path, rows, ep, disk, provider):
    if provider:
        helper = LIB["timed_helper"]({25: path})
        final = rows[-1]
        helper["run"].__globals__["completed_at"] = [
            ep["wall_seconds"] - final["elapsed"] + row["elapsed"]
            - (final["response"]["created"] - row["response"]["created"]) for row in rows]
    else:
        helper = runpy.run_path(str(LIB["HELPER"]))
        helper["PATHS"][25] = path
    LIB["offline"].configure_world(helper, disk)
    result, actions = LIB["replay"](helper, 25, rows, ep)
    stop = result.get("first_change")
    if stop:
        assert stop == result["matched_calls"] + 1 and not result.get("same")
    # Include the next unmatched input when checking neutrality, never in the output.
    return dict(same=bool(result.get("same") and actions == disk["calls"]),
                matched=result["matched_calls"], actions=len(actions), stop=stop,
                result=result.get("verdict"), fingerprint=sha256(json.dumps(
                    (result, actions), sort_keys=True, default=str).encode()).hexdigest())


def study(job):
    dest, arm_pins, root, version, name = job
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    native = HERE.parents[1] / f"agent_{version}.py"
    assert LIB["digest"](native) == JUDGE.read(native.with_suffix(".json"))["artifact"]["sha256"]
    paths = {arm: dest / f"{arm}.py" for arm in arm_pins}
    for arm, path in paths.items():
        assert LIB["digest"](path) == arm_pins[arm]["sha256"]
    folder = root / f"{name}-{version}-s0"
    for filename, pin in HISTORY[name][version]["records_sha256"].items():
        assert LIB["digest"](folder / filename) == pin
    records = defaultdict(list)
    with (folder / "calls.jsonl").open() as calls:
        for record in map(json.loads, calls):
            records[record["episode"]].append(record)
    _, episodes = JUDGE.load_run(folder, LIB["digest"](native), CELLS[name][1])
    output = []
    for ep in sorted(episodes, key=lambda e: e["task"]):
        disk = JUDGE.read(folder / "worlds" / f"X0-{ep['task']}.json")
        rows = records[ep["episode"]]
        for clock in (False, True):
            original = run(native, rows, ep, disk, clock)
            if original["same"]:
                break
        assert original["same"], (name, ep["task"])
        baseline = original if version == "v25" else run(paths["frozen"], rows, ep, disk, clock)
        stem = dict(cell=name, task=ep["task"], credited=ep["verdict"]["correct"],
                    provider_clock=clock, repeated_checkout=sum(action["name"] == "submit_purchase"
                        for action in disk["canonical_calls"]) > 1,
                    calls=len(rows))
        group = {"frozen": baseline}
        for arm in ("cleanup", "invitation", "owner", "both"):
            group[arm] = run(paths[arm], rows, ep, disk, clock)
        assert baseline == group["cleanup"], (stem, "cleanup")
        assert group["both"] in (group["invitation"], group["owner"]), (stem, "interaction")
        output.append((stem, group))
    return version, output


def main(dest, reports, previous, current):
    pins = JUDGE.read(reports)["arms"]
    jobs = [(dest, pins, root, version, name) for name in CELLS
            for root, version in ((previous, "v24"), (current, "v25"))]
    grouped = defaultdict(list)
    with ProcessPoolExecutor(max_workers=4) as pool:
        for version, cases in pool.map(study, jobs):
            grouped[version].extend(cases)
    report = {}
    for version, cases in grouped.items():
        assert len(cases) == 74
        counts = {}
        for arm in pins:
            matched = [s for s, trials in cases if trials[arm]["same"]]
            changes = [dict(cell=s["cell"], task=s["task"], credited=s["credited"],
                            first_changed_request=arms[arm]["stop"], recorded_requests=s["calls"],
                            matched=arms[arm]["matched"], store_actions=arms[arm]["actions"])
                       for s, arms in cases if arms[arm] != arms["frozen"]]
            counts[arm] = dict(full_history=len(matched), credited=sum(bool(s["credited"]) for s in matched),
                               credited_repeat=sum(s["credited"] and s["repeated_checkout"] for s in matched),
                               different_from_v25=changes)
        report[version] = dict(native_reproduced=len(cases), provider_clock=sum(s["provider_clock"] for s, _ in cases),
                               recorded_successes=sum(bool(s["credited"]) for s, _ in cases), arms=counts)
    print(json.dumps(dict(sources=pins, histories=report), indent=2))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
