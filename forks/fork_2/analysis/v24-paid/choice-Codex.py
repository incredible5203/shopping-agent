"""Identify local choice holds with a strict replay of each v24 recording, offline."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
PLAN = runpy.run_path(str(HERE / "replicas-Codex.py"))
LIB = runpy.run_path(str(HERE.parent / "v22-plan/followup-replay-Codex.py"))
SOURCE = Path("forks/fork_2/agent_v24.py")


def replay(expected, rows, record):
    helper = runpy.run_path(str(LIB["HELPER"]))
    helper["PATHS"][24] = SOURCE
    LIB["offline"].configure_world(helper, record)
    engine = helper["module_for"](24)
    actual = engine.Loom.act
    held = []

    def observe(self, name, args):
        if name != self.roles.get("cart"):
            return actual(self, name, args)
        before, failed = self.env.count, self.failed_edits
        due = list(self.choice_due())
        chosen, pending = bool(self.chosen), bool(self.pending_write)
        at = self.step
        result = actual(self, name, args)
        if (result is None and not pending and (due or chosen) and self.env.count == before
                and self.failed_edits > failed):
            held.append(dict(step=at, due=due, chosen=chosen))
        return result

    engine.Loom.act = observe
    helper["run"].__globals__["module_for"] = lambda _: engine
    result, actions = LIB["replay"](helper, 24, rows, expected)
    same = bool(result.get("same") and actions == record["calls"])
    if not same and (actions != record["calls"][:len(actions)] or
                     result.get("first_change") != result["matched_calls"] + 1):
        raise ValueError(f"Unverified replay prefix for {expected['task']}")
    # Counts below use the canonical put_quantity tool on the standard contract.
    requested = sum(x["function"]["name"] == "put_quantity" for r in rows
                    for x in r["response"]["choices"][0]["message"].get("tool_calls") or [])
    received = sum(x["name"] == "put_quantity" for x in record["canonical_calls"])
    if "renamed_contract" in record["variants"]:
        requested = None
    return dict(task=expected["task"], reproduced=same, matched=result["matched_calls"],
                requests=len(rows), change=result.get("first_change"),
                held_on_matched_prefix=held, recorded_put_requests=requested, recorded_cart_calls=received)


def cell(folder):
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    calls = defaultdict(list)
    with (folder / "calls.jsonl").open() as f:
        for line in f:
            row = json.loads(line)
            calls[row["episode"]].append(row)
    results = []
    with (folder / "episodes.jsonl").open() as f:
        for ep in sorted(map(json.loads, f), key=lambda e: e["task"]):
            world = json.loads((folder / "worlds" / f"X0-{ep['task']}.json").read_text())
            results.append(dict(cell=folder.name.split("-v24-")[0], **replay(ep, calls[ep["episode"]], world)))
    return results


if __name__ == "__main__":
    if LIB["digest"](SOURCE) != PLAN["HASHES"]["v24"]:
        raise ValueError("Frozen source mismatch")
    folders = [Path(sys.argv[1]) / f"{c}-v24-s0" for c in PLAN["CELLS"]]
    if not all((folder / "summary.json").is_file() for folder in folders):
        raise ValueError("Incomplete wave")
    with ProcessPoolExecutor(max_workers=4) as pool:
        for batch in pool.map(cell, folders):
            for result in batch:
                print(json.dumps(result))
