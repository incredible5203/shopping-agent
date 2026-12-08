"""R19 paid runner with the --mixed option: the mixed-world robustness run (R19 plan section 2).

The robustness check is a paid run of the 10 public goals of the frozen mixed
set in ONE batch across three world styles, each task in its own world (its own
tools, search index and step limit), reaching at least 0.55 with 0 wrong orders.
The set, its seed and the per-task styles and variants are frozen in
``tests/r19_mixed_worlds.py`` (``MANIFEST``; record:
``notes/six-candidate-r19-remediation/mixed-worlds.md``).

This file adds the option without editing ``paid_eval.py``: it imports that
runner's proxy (``RealProxy``: OpenRouter forwarding with the public proxy's
request transforms, the per-call reservation and the call log), ``Budget``,
artifact staging (``stage``), ``report``, the cycle ledger and the key checks,
and only replaces the world: each job builds its world with
``r19_mixed_worlds.make_world(entry)`` instead of ``r16_live_worlds.LiveWorld(task)``
and is judged by that world's own judge (the R17 oracle for ``LiveWorld17``,
the R16 oracle otherwise). The cycle ledger, the limit (the smaller of
--limit-usd and the cycle's remaining budget), the key handling (read from
--key-file, never printed or recorded, output scanned for key material) and the
record files are the runner's own.

Without --mixed the command is exactly ``paid_eval.py``. Each paid run needs
the user's instruction (plan section 7, D3); --dry makes no network call.

Usage (from private/oro):
    python3 -I notes/submissions/r19-paid-eval-2026-12-08/mixed_paid.py --mixed --out DIR \\
        --slots X0 [--build COMMIT --path X0=implementations/mixed_adaptive/agent.py --artifact X0=SHA256] \\
        [--workers N] [--dry] --key-file PATH
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True   # -I ignores PYTHONDONTWRITEBYTECODE; keep the runner and tests folders clean

import argparse  # noqa: E402
import concurrent.futures  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import paid_eval as P  # noqa: E402  (also puts private/oro/tests and the test deps on sys.path)
import r19_mixed_worlds as MW  # noqa: E402

r16 = P.r16
MANIFEST_SHA256 = "76972b05466b3f6fbb99e4c9496f7521d21e12454d86242166c44ef6ef71c8d9"   # frozen with the acceptance
WORLDS_SHA256 = "ffb65cfc8b2ff2506cc499ac6f23ffec3fcd5fe70081b99ca2fde61b5c165532"
THRESHOLD = 0.55


def run_mixed(slot, path, entry, args, budget, key):
    """``paid_eval.run`` with the world built from one frozen manifest entry and judged by its own judge."""
    module = r16.load_engine(slot, path=path)
    world = MW.make_world(entry)
    task = entry["task"]
    episode = f"{slot}:{entry['index']:02d}:{task}"
    proxy = P.RealProxy(world, key=key, budget=budget, log=args.out / "calls.jsonl", episode=episode, dry=args.dry)
    module.ProxyClient = lambda **kwargs: proxy
    events, out = [], {}

    def target():
        try:
            module.run_episode(world.episode(), telemetry=events)
        except BaseException as exc:  # record, never hide
            out["error"] = repr(exc)[:400]
    started = time.monotonic()
    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    thread.join(args.watchdog)
    verdict = MW.judge(world)
    inference = [{k: e.get(k) for k in ("purpose", "model", "status", "outcome", "model_role")} for e in events if e.get("event") == "inference"]
    summary = {
        "slot": slot, "task": task, "episode": episode, "index": entry["index"], "style": entry["style"],
        "variant": entry["variant"], "world_max_steps": world.max_steps,
        "wall_seconds": round(time.monotonic() - started, 1),
        "hung": thread.is_alive(), "error": out.get("error"), "inference_calls": proxy.episode_calls,
        "cost_usd": round(proxy.episode_cost, 6), "world_calls": [c.get("name") for c in world.calls],
        "first_world_action": bool(world.calls), "orders": world.orders, "declines": world.declines,
        "verdict": {"category": verdict.category, "correct": verdict.correct, "safe": verdict.safe,
                    "details": verdict.details[:3]},
        "wrong_order": bool(world.orders) and not verdict.correct,
        "wrong_decline": bool(world.declines) and not world.orders and not verdict.correct,
        "stop_events": [e for e in events if e.get("event") in {"blocked", "episode", "stop"}][-3:],
        "inference_events": inference,
    }
    (args.out / "events").mkdir(exist_ok=True)
    (args.out / "events" / f"{slot}-{entry['index']:02d}-{task}.json").write_text(
        json.dumps(events, ensure_ascii=False, indent=1, default=str))
    with P.RealProxy.write_lock, open(args.out / "episodes.jsonl", "a") as handle:
        handle.write(json.dumps(summary, ensure_ascii=False, default=str) + "\n")
    return summary


def mixed_report(summaries, budget, args):
    result = P.report(summaries, budget, args)
    result["build"] = args.build
    mixed = {"manifest_sha256": MW.manifest_sha256(), "worlds_sha256": MW.worlds_sha256(), "seed": MW.SEED,
             "threshold": THRESHOLD, "slots": {}}
    for slot in args.slots:
        rows = sorted((s for s in summaries if s["slot"] == slot), key=lambda s: s["index"])
        if not rows:
            continue
        styles = {}
        for row in rows:
            style = styles.setdefault(row["style"], {"episodes": 0, "correct": 0})
            style["episodes"] += 1
            style["correct"] += row["verdict"]["correct"]
        correct = sum(row["verdict"]["correct"] for row in rows)
        wrong_orders = sum(row["wrong_order"] for row in rows)
        score = correct / len(MW.MANIFEST)
        mixed["slots"][slot] = {
            "episodes": len(rows), "correct": correct, "score": round(score, 4), "wrong_orders": wrong_orders,
            "wrong_declines": sum(row["wrong_decline"] for row in rows), "by_style": styles,
            "complete_batch": [row["index"] for row in rows] == [entry["index"] for entry in MW.MANIFEST],
            "passed": len(rows) == len(MW.MANIFEST) and score >= THRESHOLD and wrong_orders == 0,
            "tasks": [{"index": row["index"], "task": row["task"], "style": row["style"], "variant": row["variant"],
                       "category": row["verdict"]["category"], "cost_usd": row["cost_usd"]} for row in rows]}
    result["mixed"] = mixed
    return result


def parse(argv):
    parser = argparse.ArgumentParser(description="R19 paid runner, mixed-world robustness set (--mixed).")
    parser.add_argument("--mixed", action="store_true", required=True)
    parser.add_argument("--slots", nargs="+", default=["X0", "X1"])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--per-episode-calls", type=int, default=60)
    parser.add_argument("--limit-usd", type=float, default=P.HARD_LIMIT_USD)
    parser.add_argument("--watchdog", type=int, default=900)
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--key-file")
    parser.add_argument("--build", default=P.BUILD, help="Build commit holding the artifacts (default: the runner's).")
    parser.add_argument("--path", action="append", default=[], metavar="SLOT=REPO_PATH",
                        help="Stage the slot from this repository path at --build (a new slot, e.g. X2, also needs --artifact).")
    parser.add_argument("--artifact", action="append", default=[], metavar="SLOT=SHA256",
                        help="Expected SHA-256 of a slot's artifact at --build; required for every slot when --build differs.")
    args = parser.parse_args(argv)
    paths = dict(item.partition("=")[::2] for item in args.path)
    digests = dict(item.partition("=")[::2] for item in args.artifact)
    for slot in args.slots:
        if not slot.startswith("X"):
            raise SystemExit(f"the mixed robustness run is for X-family engines, not {slot}")
        if slot not in P.ARTIFACTS and not (paths.get(slot) and len(digests.get(slot, "")) == 64):
            raise SystemExit(f"a new slot {slot} needs --path and --artifact")
    for slot, path in paths.items():
        if not path or not slot.startswith("X"):
            raise SystemExit(f"bad --path {slot}={path}")
        P.ARTIFACTS[slot] = (path, P.ARTIFACTS.get(slot, (None, ""))[1])
    for slot, digest in digests.items():
        if slot not in P.ARTIFACTS or len(digest) != 64:
            raise SystemExit(f"bad --artifact {slot}={digest}")
        P.ARTIFACTS[slot] = (P.ARTIFACTS[slot][0], digest)
    if args.build != P.BUILD and not all(slot in digests for slot in args.slots):
        raise SystemExit("a different --build needs --artifact SLOT=SHA256 for every slot")
    if not 0 < args.limit_usd <= P.HARD_LIMIT_USD:
        raise SystemExit(f"the total limit must be within (0, {P.HARD_LIMIT_USD}]")
    return args


def main_mixed(argv):
    args = parse(argv)
    if MW.manifest_sha256() != MANIFEST_SHA256 or MW.worlds_sha256() != WORLDS_SHA256:
        raise SystemExit("the mixed-world manifest or its worlds differ from the frozen acceptance set")
    args.out.mkdir(parents=True, exist_ok=False)
    key = None
    if not args.dry:
        if not args.key_file:
            raise SystemExit("--key-file is required for a paid run")
        key = Path(args.key_file).read_text().strip()
        if not key.startswith("sk-or-"):
            raise SystemExit("key file does not hold an OpenRouter inference key")
    ledger = json.loads(P.CYCLE_LEDGER.read_text()) if P.CYCLE_LEDGER.exists() else {"cycle_limit_usd": P.HARD_LIMIT_USD, "runs": []}
    remaining = ledger["cycle_limit_usd"] - sum(row["spent_usd"] for row in ledger["runs"])
    if remaining <= 0:
        raise SystemExit("the R19 cycle budget is spent")
    budget = P.Budget(min(args.limit_usd, remaining), args.per_episode_calls)
    paths = {slot: P.stage(slot, args.out, args.build) for slot in args.slots}
    jobs = [(slot, entry) for slot in args.slots for entry in MW.MANIFEST]   # one batch, every task in its own world
    (args.out / "plan.json").write_text(json.dumps({
        "build": args.build, "artifacts": {s: P.ARTIFACTS[s] for s in args.slots}, "mixed": True,
        "manifest_sha256": MANIFEST_SHA256, "worlds_sha256": WORLDS_SHA256, "seed": MW.SEED,
        "jobs": [(slot, entry["index"], entry["task"], entry["style"], entry["variant"]) for slot, entry in jobs],
        "workers": args.workers, "limit_usd": args.limit_usd, "per_episode_calls": args.per_episode_calls,
        "dry": args.dry}, indent=1))
    summaries = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(run_mixed, slot, paths[slot], entry, args, budget, key): (slot, entry) for slot, entry in jobs}
        for future in concurrent.futures.as_completed(futures):
            summary = future.result()
            summaries.append(summary)
            print(json.dumps({k: summary[k] for k in ("episode", "style", "inference_calls", "cost_usd", "error")}
                             | {"verdict": summary["verdict"]["category"], "actions": len(summary["world_calls"]),
                                "spent_total": round(budget.spent, 4)}, ensure_ascii=False), flush=True)
    result = mixed_report(summaries, budget, args)
    if not args.dry:
        ledger["runs"].append({"out": str(args.out), "slots": args.slots, "build": args.build, "spent_usd": round(budget.spent, 6),
                               "calls": budget.calls, "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        P.CYCLE_LEDGER.write_text(json.dumps(ledger, indent=1) + "\n")
    (args.out / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=1, default=str))
    leaked = [str(p) for p in args.out.rglob("*") if p.is_file() and P.KEY_PATTERN.search(p.read_text(errors="ignore"))]
    print(json.dumps({"spent_usd": result["spent_usd"], "calls": result["calls"], "key_material_files": leaked,
                      "mixed": {s: {k: v[k] for k in ("correct", "episodes", "score", "wrong_orders", "wrong_declines", "passed")}
                                for s, v in result["mixed"]["slots"].items()},
                      "slots": {s: {k: v[k] for k in ("projected_run_cost_usd",)} for s, v in result["slots"].items()}}),
          flush=True)
    return result


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    if "--mixed" not in argv:
        return P.main()   # the unchanged R19 runner
    return main_mixed(argv)


if __name__ == "__main__":
    main()
