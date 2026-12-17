"""Strict v24 replay for each independent v25 change. Stop before any unmatched response."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from decimal import Decimal
import json
import os
import runpy
import sys

HERE = Path(__file__).resolve().parent
PROBE = HERE.parent / "v25-plan"
R = runpy.run_path(str(PROBE / "retries-Codex.py"))
LIB, PLAN = R["LIB"], R["PLAN"]
HISTORY = json.loads((PROBE / "retries-Codex.json").read_bytes())["records"]
TASKS = {(r["cell"], r["task"]): r for r in HISTORY}


def inspect(job):
    source, expected, folder = job
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    assert sha256(source.read_bytes()).hexdigest() == expected
    for_run = []
    for ep, disk, rows in PLAN["load"](folder):
        study = TASKS[folder.name, ep["task"]]
        if study["clock"] == "provider":
            helper = LIB["timed_helper"]({24: source})
            last = rows[-1]
            helper["run"].__globals__["completed_at"] = [
                ep["wall_seconds"] - last["elapsed"] + r["elapsed"]
                - (last["response"]["created"] - r["response"]["created"]) for r in rows]
        else:
            helper = runpy.run_path(str(LIB["HELPER"]))
            helper["PATHS"][24] = source
        LIB["offline"].configure_world(helper, disk)
        result, actions = LIB["replay"](helper, 24, rows, ep)
        matched = result["matched_calls"]
        same = bool(result.get("same")) and actions == disk["calls"]
        stop = result.get("first_change")
        if stop:
            assert stop == matched + 1
        correct = ep["verdict"]["correct"]
        assert correct == study["correct"]
        data = dict(cell=folder.name, task=ep["task"], credited=correct, same=same,
                    retry=correct and study["repeated_checkout"], no_edits=correct and study["no_write_between"])
        if not same:
            data.update(matched=matched, recorded=len(rows), first_changed_request=stop,
                        store_actions=len(actions), original_actions=len(disk["calls"]),
                        same_actions=actions == disk["calls"], verdict=result.get("verdict"))
            if not stop:
                data["omitted_calls"] = len(rows)-matched
                data["omitted_cost"] = str(sum(Decimal(str(r["cost"])) for r in rows[matched:]))
        for_run.append(data)
    return source.stem, for_run


if __name__ == "__main__":
    matrix, manifest, archive = map(Path, sys.argv[1:])
    arms = json.loads(manifest.read_text())["arms"]
    jobs = [(matrix / (name + ".py"), details["sha256"], archive / cell)
            for name, details in arms.items() for cell in sorted({k[0] for k in TASKS})]
    assert len(TASKS) == 74
    output = {name: [] for name in arms}
    with ProcessPoolExecutor(max_workers=4) as pool:
        for name, rows in pool.map(inspect, jobs):
            output[name].extend(rows)
    report = {}
    for name, rows in output.items():
        assert {(r["cell"], r["task"]) for r in rows} == set(TASKS) and len(rows) == 74
        matched = [r for r in rows if r["same"]]
        changes = [r for r in rows if not r["same"]]
        report[name] = dict(source=arms[name]["sha256"], matched=len(matched),
                            credited=sum(r["credited"] for r in matched),
                            repeat_checkout=sum(r["retry"] for r in matched),
                            without_edits=sum(r["no_edits"] for r in matched), changes=changes)
    print(json.dumps(report, indent=2))
    assert all(report[k]["matched"] == 74 for k in ("base", "clean"))
    assert all((r["credited"], r["repeat_checkout"], r["without_edits"]) == (52, 18, 8)
               for r in report.values())
