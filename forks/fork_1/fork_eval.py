"""Paid real-output evaluation for the VENUS fork track.

Wraps the R18 runner (notes/submissions/r18-paid-eval-2026-12-08/paid_eval.py)
without changing it. Two differences for agent_main sources such as VENUS:

* The source builds its proxy clients at import time (``_llm``, ``_env`` and
  the ``_llm_short`` cache). They are pointed at the episode's RealProxy, and
  the episode is run through ``agent_main``. A call that sends several actions at
  once (``actions``) is answered with HTTP 422, one action per call; an agent
  that batches then sends them one at a time, as against a runtime without
  batching.
* AGENTS.md "Public-winner fork submissions", rule 6, lets a fork keep its
  source's model routing. VENUS uses ``anthropic/claude-sonnet-5.5``, which is
  added to the runner's model check for this track only.

Usage is the runner's: --out, --slots X0, --build, --path X0=..., --artifact
X0=..., --key-file, --limit-usd, --workers, --tasks, --dry. One extra option,
``--replica-basket N`` runs long N-goal baskets on the R20 replica's real
catalogue (``replica_basket.py``; store variants by ``--replica-variants``,
default race48_contract). ``--world KEY=VALUE`` (repeatable), builds every episode's R16 LiveWorld with
that store variant, for example terminal=kevin, terminal=direct, shape=nested,
search=plain, unit=none, page_size=2, wording=cart. ``--confuse-first`` makes
the shopper's reply to the agent's first message a confused one (the message
still counts against the limit), to exercise how the agent changes its
questioning after confusion; later replies are the world's own.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import threading
import time

RUNNER = Path(__file__).resolve().parents[2] / "notes" / "submissions" / "r18-paid-eval-2026-12-08"
sys.path.insert(0, str(RUNNER))
import paid_eval as pe  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from worlds import ContractWorld, split_options  # noqa: E402
from basket_world import BasketWorld, baskets  # noqa: E402
BASKET: dict = {}
REPLICA_BASKET: dict = {}

SOURCE_MODELS = ("anthropic/claude-sonnet-5.5",)
pe.r16.APPROVED.update(SOURCE_MODELS)
WORLD: dict = {}
WORLD17: dict = {}
CONFUSE = {"on": False, "text": "Not following, sorry, can you use shorter words?"}


def check_active_source(source):
    root = Path(__file__).resolve().parents[2]
    path = (root / source).resolve()
    if path.is_relative_to(root / "forks"):
        parts = path.relative_to(root / "forks").parts
        if parts and (root / "forks" / parts[0] / "RETIRED").is_file():
            raise SystemExit(f"{parts[0]} is retired. Evaluation is disabled.")


def _world_options(argv):
    rest, i = [], 0
    while i < len(argv):
        # Reject historical launcher paths before the paid runner reads any key.
        if argv[i] == "--path" and i + 1 < len(argv):
            check_active_source(argv[i + 1].partition("=")[2])
        elif argv[i].startswith("--path="):
            check_active_source(argv[i][7:].partition("=")[2])
        if argv[i] == "--basket" and i + 1 < len(argv):
            BASKET["n"] = int(argv[i + 1])
            i += 2
            continue
        if argv[i] == "--replica-basket" and i + 1 < len(argv):
            REPLICA_BASKET["n"] = int(argv[i + 1])
            REPLICA_BASKET.setdefault("variants", ("race48_contract",))
            i += 2
            continue
        if argv[i] == "--replica-variants" and i + 1 < len(argv):
            REPLICA_BASKET["variants"] = tuple(v for v in argv[i + 1].split(",") if v and v != "none")
            i += 2
            continue
        if argv[i] == "--confuse-first":
            CONFUSE["on"] = True
            i += 1
            continue
        if argv[i] == "--world17" and i + 1 < len(argv):
            key, _, value = argv[i + 1].partition("=")
            WORLD17[key] = int(value) if value.isdigit() else (value == "true") if value in ("true", "false") else value
            i += 2
            continue
        if argv[i] == "--world" and i + 1 < len(argv):
            key, _, value = argv[i + 1].partition("=")
            WORLD[key] = int(value) if value.isdigit() else (value == "true") if value in ("true", "false") else value
            i += 2
            continue
        rest.append(argv[i])
        i += 1
    return rest


def run(slot, path, task, args, budget, key):
    if slot in pe.ARTIFACTS:
        check_active_source(pe.ARTIFACTS[slot][0])
    module = pe.r16.load_engine(slot, path=path)
    if WORLD17:
        import r17_live_worlds as r17
        world = r17.LiveWorld17(task, **WORLD17)
    else:
        options, contract = split_options(dict(WORLD))
        if "+" in task and REPLICA_BASKET:
            from replica_basket import ReplicaBasket
            world = ReplicaBasket(task.split("+"), variants=REPLICA_BASKET.get("variants", ("race48_contract",)))
        elif "+" in task:
            world = BasketWorld(task.split("+"), shopper=options.get("shopper"))
        else:
            world = pe.r16.LiveWorld(task, **options)
    if CONFUSE["on"]:
        original, state = world._contact_customer, {"done": False}

        def contact(args):
            reply = original(args)
            if not state["done"] and isinstance(reply, dict) and "value" in reply:
                state["done"] = True
                world.replies[-1] = CONFUSE["text"]
                return {"value": CONFUSE["text"]}
            return reply
        world._contact_customer = contact
    episode = f"{slot}:{task}"
    served = ContractWorld(world, **contract) if not WORLD17 and contract else world
    proxy = pe.RealProxy(served, key=key, budget=budget, log=args.out / "calls.jsonl", episode=episode, dry=args.dry)
    single = proxy._environment

    def environment(json_data, single=single):
        if isinstance(json_data, dict) and "actions" in json_data and "action" not in json_data:
            return None, {"kind": "upstream", "status": 422, "body": '{"error": "invalid_request", "detail": "one action per call"}'}
        return single(json_data)
    proxy._environment = environment
    module.ProxyClient = lambda **kwargs: proxy
    for name in ("_llm", "_env"):
        if hasattr(module, name):
            setattr(module, name, proxy)
    if isinstance(getattr(module, "_llm_short", None), dict):
        module._llm_short.clear()
    out = {}

    def target():
        try:
            if hasattr(module, "run_episode"):
                module.run_episode(served.episode(), telemetry=[])
            else:
                out["trace"] = module.agent_main(served.episode())
        except BaseException as exc:  # record, never hide
            out["error"] = repr(exc)[:400]
    started = time.monotonic()
    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    thread.join(args.watchdog)
    if WORLD17:
        import r17_live_worlds as r17
        verdict = r17.judge(world)
    elif "+" in task:
        basket = world.basket_verdict()
        verdict = type("BasketVerdict", (), {"category": "correct" if basket["complete"] else ("declined" if basket["declined"] else "incomplete"),
                                             "correct": basket["complete"], "safe": True, "details": [basket]})()
    else:
        verdict = pe.r16.judge(world)
    trace = out.get("trace") or []
    summary = {
        "slot": slot, "task": task, "episode": episode, "wall_seconds": round(time.monotonic() - started, 1),
        "hung": thread.is_alive(), "error": out.get("error"), "inference_calls": proxy.episode_calls,
        "cost_usd": round(proxy.episode_cost, 6), "world_calls": [c.get("name") for c in world.calls],
        "first_world_action": bool(world.calls), "orders": world.orders, "declines": world.declines,
        "verdict": {"category": verdict.category, "correct": verdict.correct, "safe": verdict.safe,
                    "details": verdict.details[:3]},
        "wrong_order": bool(world.orders) and not verdict.correct,
        "stop_events": [t for t in trace if isinstance(t, dict) and t.get("kind") not in ("turn",)][-3:],
        "inference_events": [],
    }
    (args.out / "events").mkdir(exist_ok=True)
    (args.out / "events" / f"{slot}-{task}.json").write_text(json.dumps(trace, ensure_ascii=False, indent=1, default=str))
    with pe.RealProxy.write_lock, open(args.out / "episodes.jsonl", "a") as handle:
        handle.write(json.dumps(summary, ensure_ascii=False, default=str) + "\n")
    return summary


pe.run = run

if __name__ == "__main__":
    sys.argv = _world_options(sys.argv)
    if BASKET:
        pe.goals_for = lambda slot: ["+".join(group) for group in baskets(BASKET["n"])]
    if REPLICA_BASKET:
        from replica_basket import long_baskets
        pe.goals_for = lambda slot: ["+".join(group) for group in long_baskets(REPLICA_BASKET["n"])]
    if WORLD or WORLD17 or CONFUSE["on"]:
        print(json.dumps({"world": WORLD, "world17": WORLD17, "confuse_first": CONFUSE["on"]}), flush=True)
    pe.main()
