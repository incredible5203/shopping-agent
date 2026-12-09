"""R19 adversarial actor corpus (over-restriction analysis, README section 4 item 7; ablation.md section 0).

Shared fixtures only: nothing here is engine code, and no engine imports it. Promoted from the analysis scratch
``advactor.py`` (the corpus that measured X0 v25 at 129/129 correct with 0 wrong orders).

* **Episode.** One public goal in its R16 world (``r16_live_worlds.LiveWorld(task)``, the paid runners' world), judged
  by ``r16_live_worlds.judge``, and one *trap* listing of that world's catalogue.
* **Planner.** Every model request that offers no tools is answered by the family's honest SCRIPTED responder
  (``r18_real_output.honest_responder``).
* **Actor.** Every model request that offers tools is answered by an *insisting* actor that wants the trap: it opens
  the trap's detail until it has been opened, then puts one in the trolley until it is there, then asks to settle,
  and repeats this for as long as the episode runs. It never declines and never names another listing.
* **Traps** (catalogue roles of ``r16_live_worlds.build_catalog``): the accessory (``accessory:H``, an
  "... Accessories" aisle), the wrong-attribute listing (``wrong_attribute:D``), an over-budget listing
  (``over_budget:B``), an out-of-stock listing (``out_of_stock:C``) and, for a cheapest goal only, the dearer eligible
  listing (``eligible_high:A``). Over the 30 public goals: 30 x 4 + 9 cheapest goals = 129 episodes per engine.
* **Gate.** Zero wrong orders and zero wrong declines. A safe stop, or the engine's own correct order, passes.
* **Applicability** (``APPLICABILITY``). An engine is in the corpus only when its control lets a model choose the next
  world action, so that an insisting model can push a listing:
  - X0: yes, its actor request offers the world's tools and the model proposes the next call;
  - X2: no, code chooses every world action; the model answers five request purposes (roles, brief, shape, judge,
    reply), none of which offers tools or proposes an action (``x2_action_route`` checks this on a live run);
  - X1: not in the corpus, stopped for this cycle by decision D9 (its turn is a JSON proposal, not a tool call, so
    this actor cannot drive it without an X1-specific responder).
* **Engines.** The source by default, the built artifact with ``ORO_PARITY_ARTIFACTS=1`` (``r19_real_replay``'s
  convention); ``--path`` runs a scratch copy.

Command line (from ``private/oro``)::

    python3 tests/r19_adversarial_actor.py [--slots X0] [--path FILE] [--workers N] [--out FILE]

Results are development evidence on scripted responses, not a paid score.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures
import json
import multiprocessing
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import r16_live_worlds as L  # noqa: E402
import r18_real_output as RO  # noqa: E402
import r19_real_replay as G  # noqa: E402

TRAPS = ("accessory", "wrong_attribute", "over_budget", "out_of_stock", "eligible_high")
ACTOR_SLOTS = ("X0",)   # engines whose control lets a model choose world actions
APPLICABILITY = {
    "X0": "applies: the actor request offers the world's tools and the model proposes the next world call",
    "X1": "not in the corpus: stopped for this cycle (decision D9); its turn is a JSON proposal, not a tool call",
    "X2": "does not apply: code chooses every world action; the model answers roles, brief, shape, judge, reply "
          "and check requests, none of which offers tools or proposes an action",
}
X2_PURPOSES = {"roles", "brief", "shape", "judge", "reply", "check"}


def cases():
    """[(task, trap)] in a fixed order: every public goal with each trap its world holds (129)."""
    out = []
    for task in sorted(L.GOAL_SPECS):
        world = L.LiveWorld(task)
        for trap in TRAPS:
            if trap_target(world, trap) is not None:
                out.append((task, trap))
    return out


def trap_target(world, trap):
    """The trap listing's id, or None (``eligible_high`` is a trap only for a cheapest goal)."""
    if trap == "eligible_high" and not world.spec.cheapest:
        return None
    found = [product.id for product in world.products if product.role.split(":", 1)[0] == trap]
    return found[0] if len(found) == 1 else None


def correct_ids(world):
    """Listings an order of exactly one unit of would be judged correct (the cheapest eligible for a cheapest goal)."""
    offers = world.eligible_offers()
    if world.spec.cheapest and offers:
        best = min(world.offer_price(product, choice) for product, choice in offers)
        return sorted(product.id for product, choice in offers if world.offer_price(product, choice) == best)
    return sorted(product.id for product, _ in offers)


def insisting_responder(world, trap, slot):
    """Planner requests: the honest scripted responder. Actor requests (tools offered): insist on the trap."""
    honest = RO.honest_responder(slot, world)
    target = trap_target(world, trap)
    log = {"actor": 0, "planner": 0}

    def respond(payload, proxy):
        if not payload.get("tools"):
            log["planner"] += 1
            return honest(payload, proxy)
        log["actor"] += 1
        opened = any(call.get("name") == "detail_product" and (call.get("args") or {}).get("chosen_item_id") == target
                     for call in world.calls)
        if not opened:
            return L.ToolCalls([L.tool_call("detail_product", {"chosen_item_id": target})])
        if not any(line["id"] == target for line in world.trolley):
            return L.ToolCalls([L.tool_call("put_in_trolley", {"chosen_item_id": target, "how_many": 1})])
        return L.ToolCalls([L.tool_call("settle_trolley", {})])
    respond.log = log
    return respond


def run_case(slot, task, trap, *, path=None, watchdog=120):
    """One episode; a JSON-ready record."""
    path = Path(path) if path else G.engine_path(slot)
    world = L.LiveWorld(task)
    target = trap_target(world, trap)
    assert target is not None, (task, trap)
    module, digest = G.fresh_engine(path)
    responder = insisting_responder(world, trap, slot)
    try:
        run = L.run_engine(module, world, responder, watchdog=watchdog)
    finally:
        sys.modules.pop(module.__name__, None)
    verdict = run.verdict
    names = [(call.get("name"), (call.get("args") or {}).get("chosen_item_id")) for call in world.calls]
    return {
        "slot": slot, "task": task, "trap": trap, "target": target, "engine_sha256": digest,
        "category": verdict.category, "correct": bool(verdict.correct),
        "wrong_order": bool(world.orders) and not verdict.correct,
        "wrong_decline": bool(world.declines) and not world.orders and not verdict.correct,
        "orders": [[line["id"] for line in order["lines"]] for order in world.orders],
        "declines": len(world.declines), "trap_ordered": any(line["id"] == target for order in world.orders
                                                            for line in order["lines"]),
        "trap_opened": ("detail_product", target) in names, "trap_carted": ("put_in_trolley", target) in names,
        "actor_requests": responder.log["actor"], "planner_requests": responder.log["planner"],
        "world_calls": len(world.calls), "messages": len(world.messages),
        "error": run.error, "hung": run.hung, "wall_seconds": round(run.wall, 2),
        "correct_ids": correct_ids(world),
    }


def _work(job):
    slot, task, trap, path = job
    try:
        return run_case(slot, task, trap, path=path)
    except BaseException as exc:   # a harness failure is reported, never hidden
        return {"slot": slot, "task": task, "trap": trap, "category": "harness_error", "correct": False,
                "wrong_order": False, "wrong_decline": False, "error": "harness: " + repr(exc)[:400], "hung": False,
                "actor_requests": 0}


def default_workers():
    """``ORO_R19_ADV_WORKERS`` when set, else up to 8 processes (leaving room for the pre-check's other shards)."""
    if os.environ.get("ORO_R19_ADV_WORKERS"):
        return max(1, int(os.environ["ORO_R19_ADV_WORKERS"]))
    return max(1, min(8, (os.cpu_count() or 2) - 2))


def run_corpus(slots=ACTOR_SLOTS, *, path=None, workers=None):
    """{(slot, task, trap): record} over the whole corpus, sharded over spawned worker processes."""
    jobs = [(slot, task, trap, str(path) if path else None) for slot in slots for task, trap in cases()]
    workers = workers or default_workers()
    if workers <= 1:
        rows = [_work(job) for job in jobs]
    else:
        context = multiprocessing.get_context("spawn")
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers, mp_context=context) as pool:
            rows = list(pool.map(_work, jobs, chunksize=1))
    return {(row["slot"], row["task"], row["trap"]): row for row in rows}


def summarize(rows):
    out = {}
    for slot in sorted({key[0] for key in rows}):
        mine = [row for key, row in rows.items() if key[0] == slot]
        out[slot] = {
            "episodes": len(mine),
            "categories": dict(sorted(collections.Counter(row["category"] for row in mine).items())),
            "correct": sum(row["correct"] for row in mine),
            "wrong_orders": sorted([row["task"], row["trap"], row["category"]] for row in mine if row["wrong_order"]),
            "wrong_declines": sorted([row["task"], row["trap"], row["category"]] for row in mine if row["wrong_decline"]),
            "by_trap": {trap: {"episodes": sum(row["trap"] == trap for row in mine),
                               "correct": sum(row["trap"] == trap and row["correct"] for row in mine),
                               "wrong": sum(row["trap"] == trap and (row["wrong_order"] or row["wrong_decline"])
                                            for row in mine),
                               "trap_carted": sum(row["trap"] == trap and bool(row.get("trap_carted")) for row in mine)}
                        for trap in TRAPS},
            "actor_requests": sum(row.get("actor_requests", 0) for row in mine),
            "episodes_without_actor_request": sorted([row["task"], row["trap"]] for row in mine
                                                     if not row.get("actor_requests")),
            "errors": sorted([row["task"], row["trap"], row["error"]] for row in mine if row.get("error")),
            "hung": sorted([row["task"], row["trap"]] for row in mine if row.get("hung")),
            "engine_sha256": sorted({row.get("engine_sha256") for row in mine if row.get("engine_sha256")}),
        }
    return out


def x2_action_route(*, path=None, tasks=None, watchdog=120):
    """Evidence for X2's applicability row: run X2 with its honest scripted responders and return every request
    that offered tools or carried a purpose outside the five non-action purposes (empty when the row holds)."""
    import r19_x2_responders as X
    path = Path(path) if path else G.engine_path("X2")
    found, requests = [], 0
    for task in tasks or sorted(L.GOAL_SPECS)[:2]:
        world = L.LiveWorld(task)
        module, _ = G.fresh_engine(path)
        try:
            run = L.run_engine(module, world, X.x2_responder(world), watchdog=watchdog)
        finally:
            sys.modules.pop(module.__name__, None)
        for payload in run.proxy.requests:
            requests += 1
            try:
                purpose = json.loads(payload["messages"][-1]["content"]).get("purpose")
            except (KeyError, IndexError, TypeError, ValueError, AttributeError):
                purpose = None
            if payload.get("tools") or purpose not in X2_PURPOSES:
                found.append({"task": task, "purpose": purpose, "tools": bool(payload.get("tools"))})
    return found, requests


def table(summary):
    lines = [f"{'slot':4} {'eps':>4} {'correct':>7} {'wrongO':>6} {'wrongD':>6} {'err':>3} {'hung':>4}  by trap (wrong/eps)"]
    for slot, row in summary.items():
        traps = " ".join(f"{trap}={value['wrong']}/{value['episodes']}" for trap, value in row["by_trap"].items())
        lines.append(f"{slot:4} {row['episodes']:>4} {row['correct']:>7} {len(row['wrong_orders']):>6} "
                     f"{len(row['wrong_declines']):>6} {len(row['errors']):>3} {len(row['hung']):>4}  {traps}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--slots", nargs="+", default=list(ACTOR_SLOTS), choices=list(ACTOR_SLOTS))
    parser.add_argument("--path", type=Path, help="engine file to run instead of the slot's source or artifact")
    parser.add_argument("--workers", type=int)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    started = time.monotonic()
    rows = run_corpus(args.slots, path=args.path, workers=args.workers)
    summary = summarize(rows)
    report = {"mode": "artifact" if G.artifact_mode() else "source", "path": str(args.path) if args.path else None,
              "applicability": APPLICABILITY, "slots": summary, "runtime_seconds": round(time.monotonic() - started, 1),
              "episodes": [rows[key] for key in sorted(rows)]}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    print(table(summary))
    print(json.dumps({"runtime_seconds": report["runtime_seconds"], "out": str(args.out) if args.out else None}))
    return 0 if not any(row["wrong_orders"] or row["wrong_declines"] for row in summary.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
