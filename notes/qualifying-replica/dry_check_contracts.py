#!/usr/bin/env python3
"""Dry check of the race-48 contract variants (no network, no paid call).

On every variant (and the snapshot), on all 30 tasks:
* the fork R4.6 (exact submitted bytes staged by the paid calibration run) replays its RECORDED model responses from
  notes/qualifying-replica/paid/run1-fork-r46/calls.jsonl, served in recorded order per episode; when the recording
  runs out (the variant shows the engine something the recording never answered), the proxy answers HTTP 599 and the
  engine handles it as it would any provider failure;
* X0 v33 (implementations/mixed_adaptive/agent.py, SHA-256 92cf3241...) runs with the honest scripted responder.

Reported per variant and engine: harness errors (exceptions inside the replica world: must be 0), engine errors,
watchdog expiries, finishes, verdict categories and, for the replay, episodes whose recording ran out. On the snapshot
the replay must reproduce the paid run's verdicts.

Usage: python3 notes/qualifying-replica/dry_check_contracts.py [--variants ...] [--out FILE]
"""
from __future__ import annotations

import argparse
import ast
import collections
import hashlib
import json
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "tests"))

import r16_live_worlds as L  # noqa: E402
import r20_replica_world as RW  # noqa: E402
import r20_replica_responders as RR  # noqa: E402

RUN = HERE / "paid/run1-fork-r46"
FORK = RUN / "artifacts/X1-0b255e63.py"
FORK_SHA = "0b255e6361e36e428523f49221b06c26a97949bfef97b95583da5d099c02c14f"
X0 = ROOT / "implementations/mixed_adaptive/agent.py"
X0_SHA = "92cf324104b0f1596b990071444f425b9553c1ce33c38d96564565586b305d07"
VARIANTS = ["snapshot", "text_records", "wrapped_observations", "renamed_contract", "pacing_shopper", "race48_contract"]


def recordings():
    out = collections.defaultdict(list)
    for line in (RUN / "calls.jsonl").read_text().splitlines():
        row = json.loads(line)
        out[row["episode"].split(":", 1)[1]].append(row)
    for rows in out.values():
        rows.sort(key=lambda r: r["call"])
    return out


def as_dict(value):
    if isinstance(value, dict):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return ast.literal_eval(value)


class ReplayProxy(L.HarnessProxy):
    """Serves recorded upstream bodies in order; 599 once the recording is exhausted."""

    def __init__(self, world, rows):
        super().__init__(world, responder=None, strict_models=False)
        self.rows, self.served, self.exhausted = list(rows), 0, 0

    def _inference(self, json_data):
        self.requests.append(json_data)
        if self.served >= len(self.rows):
            self.exhausted += 1
            return None, {"kind": "upstream", "status": 599, "body": "no recording for this request"}
        row = self.rows[self.served]
        self.served += 1
        if row["status"] != 200:
            return None, {"kind": "upstream", "status": row["status"], "body": str(row.get("response"))[:800]}
        return as_dict(row["response"]), None


def run_replay(module, world, rows, watchdog=180):
    proxy = ReplayProxy(world, rows)
    module.ProxyClient = lambda **kwargs: proxy
    clock = {"t": 1000.0}

    def monotonic():
        clock["t"] += 0.001
        return clock["t"]
    if hasattr(module, "time"):
        module.time = SimpleNamespace(monotonic=monotonic, time=time.time, sleep=lambda s: None,
                                      perf_counter=time.perf_counter, perf_counter_ns=time.perf_counter_ns,
                                      monotonic_ns=lambda: int(monotonic() * 1e9), process_time=time.process_time)
    out = {}

    def target():
        try:
            module.agent_main(world.episode())
        except BaseException as exc:   # recorded, never hidden
            out["error"] = repr(exc)[:300]
    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    thread.join(watchdog)
    return proxy, out.get("error"), thread.is_alive()


def world_for(task, variant):
    return RW.ReplicaWorld(task) if variant == "snapshot" else RW.ReplicaWorld(task, variants=[variant])


def summary(rows):
    return {"episodes": len(rows), "harness_errors": sum(r["harness_errors"] for r in rows),
            "engine_errors": sum(bool(r["error"]) for r in rows), "hung": sum(r["hung"] for r in rows),
            "finished": sum(r["termination"] in ("placed_order", "declined") for r in rows),
            "correct": sum(r["correct"] for r in rows),
            "categories": dict(collections.Counter(r["category"] for r in rows)),
            "recording_ran_out": sum(r.get("exhausted", 0) > 0 for r in rows),
            "mean_steps": round(sum(r["steps"] for r in rows) / max(1, len(rows)), 1),
            "contract_styles": dict(collections.Counter(r["style"] or "-" for r in rows))}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", nargs="+", default=VARIANTS)
    ap.add_argument("--engines", nargs="+", default=["fork_replay", "X0"])
    ap.add_argument("--out", default=str(HERE / "dry-check-contracts.json"))
    args = ap.parse_args(argv)
    assert hashlib.sha256(FORK.read_bytes()).hexdigest() == FORK_SHA, "fork bytes differ from the submitted R4.6"
    assert hashlib.sha256(X0.read_bytes()).hexdigest() == X0_SHA, "X0 source differs from v33"
    recorded = recordings()
    paid = {json.loads(l)["task"]: json.loads(l) for l in (RUN / "episodes.jsonl").read_text().splitlines()}
    rows = []
    for variant in args.variants:
        for engine in args.engines:
            for task in RW.tasks():
                world = world_for(task, variant)
                if engine == "fork_replay":
                    module = L.load_engine("X1", path=FORK)
                    proxy, error, hung = run_replay(module, world, recorded.get(task, []))
                    extra = {"exhausted": proxy.exhausted, "served": proxy.served, "recorded": len(recorded.get(task, [])),
                             "paid_category": (paid.get(task) or {}).get("verdict", {}).get("category")}
                else:
                    module = L.load_engine("X0", path=X0)
                    run = RW.run_engine(module, world, RR.x0(world), watchdog=180)
                    error, hung, extra = run.error, run.hung, {}
                verdict = RW.judge(world)
                row = {"variant": variant, "engine": engine, "task": task, "style": world.contract_style,
                       "harness_errors": len(world.harness_errors), "harness_error_examples": world.harness_errors[:2],
                       "error": error, "hung": hung, "termination": world.final_termination(),
                       "category": verdict.category, "correct": verdict.correct, "steps": len(world.calls),
                       "tools": [c.get("name") for c in world.calls], **extra}
                rows.append(row)
                print(json.dumps({k: row[k] for k in ("variant", "engine", "task", "harness_errors", "error", "hung",
                                                      "termination", "category", "steps")}), flush=True)
    result = {"by_variant": {f"{v}|{e}": summary([r for r in rows if r["variant"] == v and r["engine"] == e])
                             for v in args.variants for e in args.engines},
              "snapshot_replay_matches_paid_run": None, "episodes": rows}
    snap = [r for r in rows if r["variant"] == "snapshot" and r["engine"] == "fork_replay"]
    if snap:
        result["snapshot_replay_matches_paid_run"] = {
            "episodes": len(snap), "same_category": sum(r["category"] == r["paid_category"] for r in snap),
            "differences": [{"task": r["task"], "replay": r["category"], "paid": r["paid_category"]}
                            for r in snap if r["category"] != r["paid_category"]]}
    Path(args.out).write_text(json.dumps(result, indent=1, default=str) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "episodes"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
