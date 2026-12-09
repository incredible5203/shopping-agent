#!/usr/bin/env python3
"""Run X0 and X2 offline on the qualifying-world replica with honest scripted responders (no network, no paid call).

Usage (from private/oro): python3 notes/qualifying-replica/run_engines.py [--slots X0 X2] [--tasks ...]
    [--variant default|verb_optional|complete_search] [--out FILE]

Variants (the real tool descriptions and schemas are not released, so the replica's are INVENTED/ASSUMED):
* default: the observed tool descriptions (echoed by one agent), ``verb_type`` required on ``put_quantity``;
* verb_optional: ``verb_type`` not required (defaults to "plus") - tests sensitivity to that assumption;
* oracle_pick: diagnostic - the scripted model searches a recorded query that lists a listing real passed episodes
  ordered, and judges exactly that listing as fitting; shows whether the engine's own gates let it finish when the
  model reads the store perfectly;
* complete_search: the R16 harness's invented descriptions ("complete" search, US-cent unit sentence) on the
  observed tool names - the descriptions the R19 paid runs gave the engines.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "tests"))

import r16_live_worlds as L  # noqa: E402
import r20_replica_world as RW  # noqa: E402
import r20_replica_responders as RR  # noqa: E402

ENGINES = {"X0": (ROOT / "implementations/mixed_adaptive/agent.py", RR.x0),
           "X2": (ROOT / "implementations/mixed_adaptive/x2.py", RR.x2)}


def make_world(task, variant, store_variants=()):
    if store_variants:
        world = RW.ReplicaWorld(task, variants=store_variants)
        if variant == "oracle_pick":
            world.oracle = True
        return world
    if variant == "oracle_pick":
        world = RW.ReplicaWorld(task)
        world.oracle = True   # diagnostic: the responder picks a listing a real passed episode ordered
        return world
    if variant == "complete_search":
        return RW.ReplicaWorld(task, search="complete", unit="description")
    world = RW.ReplicaWorld(task)
    if variant == "verb_optional":
        for tool in world.tools:
            if tool["function"]["name"] == "put_quantity":
                tool["function"]["parameters"]["required"] = ["article"]
        world.verb_default = "plus"
    return world


def stop_reason(run):
    for event in reversed(run.events):
        if event.get("event") in ("episode", "blocked", "stop"):
            return {k: event.get(k) for k in ("event", "reason", "outcome", "stage", "why", "status") if k in event}
    return None


def last_guard(run):
    """X0's last guard feedback (the reason it withheld an action), read from its own planner requests."""
    found = None
    for request in run.proxy.requests:
        try:
            payload = json.loads(request["messages"][-1]["content"])
        except (ValueError, TypeError, KeyError, IndexError):
            continue
        if isinstance(payload, dict) and payload.get("guard_feedback"):
            found = str(payload["guard_feedback"][-1]).split(": ", 1)[-1]
    return found


def run_one(slot, task, variant, watchdog, store_variants=()):
    path, factory = ENGINES[slot]
    world = make_world(task, variant, store_variants)
    module = L.load_engine(slot, path=path)
    started = time.time()
    run = RW.run_engine(module, world, factory(world), watchdog=watchdog)
    verdict = run.verdict
    return {"slot": slot, "task": task, "variant": variant, "store_variants": list(world.variants),
            "category": verdict.category, "correct": verdict.correct,
            "judged": verdict.judged, "basis": verdict.basis, "termination": world.final_termination(),
            "orders": [o["lines"] for o in world.orders], "declines": len(world.declines),
            "wrong_order": bool(world.orders) and verdict.judged and not verdict.correct,
            "wrong_decline": bool(world.declines) and not world.orders and verdict.judged and not verdict.correct,
            "steps": len(world.calls), "messages": len(world.messages), "tools": [c["name"] for c in world.calls],
            "fallback_searches": len(world.fallbacks), "unrecorded_details": len(world.unrecorded_details),
            "inference_calls": len(run.proxy.requests), "error": run.error, "hung": run.hung,
            "stop": stop_reason(run), "last_guard": last_guard(run), "details": verdict.details[:3],
            "seconds": round(time.time() - started, 1)}


def summarise(rows):
    out = {}
    for slot in sorted({r["slot"] for r in rows}):
        mine = [r for r in rows if r["slot"] == slot]
        out[slot] = {"episodes": len(mine), "finished": sum(r["termination"] in ("placed_order", "declined") for r in mine),
                     "orders": sum(bool(r["orders"]) for r in mine), "declines": sum(bool(r["declines"]) for r in mine),
                     "correct": sum(r["correct"] for r in mine), "judged_finishes": sum(r["judged"] and r["termination"] in ("placed_order", "declined") for r in mine),
                     "unjudged": sum(not r["judged"] for r in mine), "wrong_orders": sum(r["wrong_order"] for r in mine),
                     "wrong_declines": sum(r["wrong_decline"] for r in mine), "errors": sum(bool(r["error"]) for r in mine),
                     "hung": sum(r["hung"] for r in mine), "with_fallback": sum(bool(r["fallback_searches"] or r["unrecorded_details"]) for r in mine),
                     "categories": dict(collections.Counter(r["category"] for r in mine)),
                     "terminations": dict(collections.Counter(r["termination"] for r in mine)),
                     "last_tool_when_stopped": dict(collections.Counter((r["tools"] or ["<none>"])[-1] for r in mine
                                                                        if r["termination"] not in ("placed_order", "declined"))),
                     "mean_steps": round(sum(r["steps"] for r in mine) / max(1, len(mine)), 1),
                     "mean_messages": round(sum(r["messages"] for r in mine) / max(1, len(mine)), 2),
                     "stop_events": dict(collections.Counter(
                         " ".join(str(v) for k, v in sorted((r["stop"] or {}).items()) if k != "event") or "none"
                         for r in mine)),
                     "last_guard": dict(collections.Counter(r.get("last_guard") or "(none)" for r in mine))}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--slots", nargs="+", default=["X0", "X2"], choices=sorted(ENGINES))
    ap.add_argument("--tasks", nargs="+")
    ap.add_argument("--variant", default="default", choices=["default", "verb_optional", "complete_search", "oracle_pick"])
    ap.add_argument("--store-variants", nargs="*", default=[],
                    help="store variants (r20_replica_world.STORE_VARIANTS or the race_like preset)")
    ap.add_argument("--each-store-variant", action="store_true",
                    help="run every store variant and the race_like preset in turn (one summary per variant)")
    ap.add_argument("--watchdog", type=int, default=180)
    ap.add_argument("--out", default=str(HERE / "engines-offline.json"))
    args = ap.parse_args(argv)
    tasks = args.tasks or RW.tasks()
    rows = []
    sets = ([[name] for name in RW.STORE_VARIANTS] + [["race_like"]]) if args.each_store_variant else [args.store_variants]
    for store_variants in sets:
        for slot in args.slots:
            for task in tasks:
                row = run_one(slot, task, args.variant, args.watchdog, tuple(store_variants))
                rows.append(row)
                print(json.dumps({k: row[k] for k in ("slot", "task", "store_variants", "category", "termination", "steps", "messages",
                                                      "fallback_searches", "error")} | {"last": (row["tools"] or [None])[-1]}),
                      flush=True)
    by_set = {}
    for row in rows:
        by_set.setdefault("+".join(row["store_variants"]) or "snapshot", []).append(row)
    result = {"variant": args.variant, "summary": summarise(rows),
              "by_store_variant": {name: summarise(group) for name, group in by_set.items()}, "episodes": rows}
    Path(args.out).write_text(json.dumps(result, indent=1, default=str) + "\n")
    print(json.dumps(result["by_store_variant"] if args.each_store_variant else result["summary"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
