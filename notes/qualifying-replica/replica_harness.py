#!/usr/bin/env python3
"""Run the existing R19 harnesses on the qualifying-world replica, without editing them.

``paid_eval.py`` (notes/submissions/r19-paid-eval-2026-12-08/) builds its world with ``r16_live_worlds.LiveWorld(task)``
and judges it with ``r16_live_worlds.judge(world)``, both looked up at call time; ``tests/r19_real_replay.py`` does
the same. Inside ``r20_replica_world.patched_r16()`` both names point at the replica, so:

    python3 -I notes/qualifying-replica/replica_harness.py paid -- <paid_eval.py arguments>
    python3 -I notes/qualifying-replica/replica_harness.py real-replay -- run --slots X0 --out FILE

``paid`` keeps paid_eval's own proxy, budget, artifact staging, key handling and key-material scan, and charges a
separate ledger (``notes/qualifying-replica/paid-ledger.json``, limit set by ``--cycle-limit-usd``, default 10)
instead of the R19 cycle ledger. Every paid run needs the user's instruction; ``--dry`` makes no network call.

``real-replay`` serves the R19 recorded model responses. Those were recorded against the R16 world, so on the
replica the recordings run out early (``no_recording``); it shows interface compatibility, not a score. It runs
in-process (``--workers 1``): spawned worker processes would load the unpatched R16 world.

``--allow-model MODEL`` adds a model to the runner's approved set in this process only (the fork keeps its source's
model configuration, e.g. ``anthropic/claude-sonnet-5.5``); an agent that exposes only ``agent_main`` (the fork) is
run through a one-line ``run_episode`` adapter.

``mixed_paid.py`` binds its world constructors and the R17 judge at import time; it is not patched here. Its
purpose (three synthetic world styles) is separate from the replica; use ``paid`` for a replica run.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "tests"))

import r20_replica_world as RW  # noqa: E402

PAID_EVAL = ROOT / "notes/submissions/r19-paid-eval-2026-12-08/paid_eval.py"
LEDGER = HERE / "paid-ledger.json"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    head, rest = (argv[:argv.index("--")], argv[argv.index("--") + 1:]) if "--" in argv else (argv, [])
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["paid", "real-replay"])
    ap.add_argument("--cycle-limit-usd", type=float, default=10.0)
    ap.add_argument("--search", default="observed", choices=["observed", "plain", "complete", "opaque"])
    ap.add_argument("--store-variants", nargs="*", default=[],
                    help="store variants for every world of the run (r20_replica_world.STORE_VARIANTS or race_like)")
    ap.add_argument("--allow-model", action="append", default=[],
                    help="add a model to the runner's approved set for this process (fork track: its source's models)")
    args = ap.parse_args(head)
    for model in args.allow_model:
        RW.L.APPROVED.add(model)
    original_load = RW.L.load_engine

    def load_engine(slot, *, path=None):
        """paid_eval calls module.run_episode; an agent with only agent_main (the fork) gets a thin adapter."""
        module = original_load(slot, path=path)
        if not hasattr(module, "run_episode") and hasattr(module, "agent_main"):
            module.run_episode = lambda episode, telemetry=None, module=module: module.agent_main(episode)
        return module
    RW.L.load_engine = load_engine
    if args.command == "paid":
        paid = load(PAID_EVAL, "paid_eval")
        paid.CYCLE_LEDGER = LEDGER if LEDGER.exists() or "--dry" not in rest else HERE / "paid-ledger.dry.json"
        if not LEDGER.exists() and "--dry" not in rest:
            LEDGER.write_text(json.dumps({"cycle_limit_usd": args.cycle_limit_usd, "runs": []}, indent=1) + "\n")
        sys.argv = [str(PAID_EVAL)] + rest
        with RW.patched_r16(search=args.search, variants=tuple(args.store_variants)):
            paid.main()
        return 0
    replay = load(ROOT / "tests/r19_real_replay.py", "r19_real_replay")
    # r19_real_replay spawns fresh worker processes for --workers > 1, which would not see the patch: run in-process.
    if "--workers" in rest:
        at = rest.index("--workers")
        del rest[at:at + 2]
    if rest and rest[0] == "run":
        rest += ["--workers", "1"]
    with RW.patched_r16(search=args.search, variants=tuple(args.store_variants)):
        return replay.main(rest)


if __name__ == "__main__":
    sys.exit(main())
