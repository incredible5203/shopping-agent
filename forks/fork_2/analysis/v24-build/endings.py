"""Audit only changed endings on the ticket clock. Stop if a model request differs."""
from pathlib import Path
import json
import os
import runpy
import sys

p2, historical, source, report = map(Path, sys.argv[1:])
script = runpy.run_path("forks/fork_2/analysis/v23-build/replay.py")
lib, offline = script["LIB"], script["offline"]
manifest, *rows = map(json.loads, report.read_text().splitlines())
paths = {"failed-v22": historical, "working": source}
assert all(script["digest"](path) == manifest["roles"][key] for key, path in paths.items())
for case in rows:
    if case.get("ticket", {}).get("status") != "different_ending":
        continue
    assert case["cohort"] == "failed_v22"
    folder = p2 / case["run"]
    os.environ["REPLICA_SHOPPER_SEED"] = folder.name.rsplit("-s", 1)[1]
    helper = lib["timed_helper"](paths)
    native, episodes, calls, hashes, summary = offline.load_run(folder, helper["br"].replay.load_calls)
    assert script["digest"](historical) == summary["artifacts"]["X0"][1]
    task = case["task"]
    episode, = (e for e in episodes if e["task"] == task)
    disk = json.loads((folder / "worlds" / f"X0-{task}.json").read_text())
    events = json.loads((folder / "events" / f"X0-{task}.json").read_text())
    times = script["tickets"](calls[task], events)
    assert times
    helper["run"].__globals__["completed_at"] = times
    offline.configure_world(helper, disk)
    result = {}
    for version in (native, "working"):
        info, actions = script["run"](helper, version, calls[task], episode)
        assert info["matched_calls"] == len(calls[task]) and "first_change" not in info
        if version == native:
            assert info["same"] and actions == disk["calls"]
        result[version] = dict(verdict=info["verdict"], steps=len(actions),
                               final_actions=[a["name"] for a in actions[-5:]],
                               matched_requests=info["matched_calls"])
    assert all(script["digest"](path) == pin for path, pin in hashes.items())
    print(json.dumps(dict(run=case["run"], recorded_charge=case["prior_charge"],
                          first_difference=case["ticket"]["at"], results=result)), flush=True)
