"""Offline replay of recorded real model output for the VENUS fork track.

Serves the responses a paid run recorded (``calls.jsonl``) back to an agent,
in the episode's call order, against a fresh local world. No network, no key,
no cost. The run is exact while the agent sends the same requests as the
recorded agent; the first request that differs is reported as the divergence
point, and later responses are only an approximation of what a model would
have said.

Usage:
  python3 -I forks/fork_1/replay.py --calls RUN/calls.jsonl --agent PATH [--tasks t-...] [--trace-tool NAME]
"""
from __future__ import annotations

import argparse
import ast
import collections
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import threading
import traceback
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
import r16_live_worlds as r16  # noqa: E402


def digest(payload: dict) -> str:
    keep = {"model": payload.get("model"), "messages": payload.get("messages")}
    return hashlib.sha256(json.dumps(keep, sort_keys=True, default=str).encode()).hexdigest()[:16]


def load_calls(path: Path) -> dict[str, list[dict]]:
    episodes = collections.defaultdict(list)
    for line in path.read_text().splitlines():
        row = json.loads(line)
        response = row.get("response")
        if isinstance(response, str):
            try:
                response = ast.literal_eval(response)
            except (ValueError, SyntaxError):
                response = None
        row["response"] = response
        episodes[row["episode"].split(":", 1)[1]].append(row)
    return episodes


class ReplayProxy(r16.HarnessProxy):
    def __init__(self, world, rows):
        super().__init__(world, responder=None, strict_models=False)
        self.rows, self.index, self.diverged = rows, 0, None

    def _inference(self, json_data):
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        if self.index >= len(self.rows):
            return None, {"kind": "network", "status": None, "body": "replay exhausted"}
        row = self.rows[self.index]
        self.index += 1
        if self.diverged is None and digest(payload) != digest(row.get("request") or {}):
            self.diverged = self.index
        body = row.get("response")
        if str(row.get("status")) != "200" or not isinstance(body, dict):
            return None, {"kind": "upstream", "status": int(row.get("status") or 500), "body": "recorded failure"}
        return body, None


def run(agent: Path, task: str, rows: list[dict], trace_tool: str | None, watchdog: float = 120.0) -> dict:
    name = f"fork_replay_{abs(hash((str(agent), task)))}"
    spec = importlib.util.spec_from_file_location(name, agent)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    world = r16.LiveWorld(task)
    proxy = ReplayProxy(world, rows)
    module.ProxyClient = lambda **kwargs: proxy
    for attr in ("_llm", "_env"):
        if hasattr(module, attr):
            setattr(module, attr, proxy)
    if isinstance(getattr(module, "_llm_short", None), dict):
        module._llm_short.clear()
    clock = {"t": 1000.0}

    def monotonic():
        clock["t"] += 0.05
        return clock["t"]
    module.time = SimpleNamespace(monotonic=monotonic, time=lambda: clock["t"], sleep=lambda s: clock.__setitem__("t", clock["t"] + s))
    stacks = []
    if trace_tool and hasattr(module, "Cairn"):
        original = module.Cairn.act

        def act(self, tool, args):
            if tool == trace_tool:
                frames = [f"{f.name}:{f.lineno}" for f in traceback.extract_stack()[-8:-1]]
                stacks.append({"step": self.step + 1, "args": args, "stack": frames})
            return original(self, tool, args)
        module.Cairn.act = act
    out = {}

    def target():
        try:
            out["trace"] = module.agent_main(world.episode())
        except BaseException as exc:
            out["error"] = repr(exc)[:300]
    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    thread.join(watchdog)
    verdict = r16.judge(world)
    return {"task": task, "verdict": verdict.category, "correct": verdict.correct,
            "wrong_order": bool(world.orders) and not verdict.correct, "hung": thread.is_alive(),
            "error": out.get("error"), "replayed": proxy.index, "recorded": len(rows), "diverged_at": proxy.diverged,
            "world_calls": [c.get("name") for c in world.calls], "traced": stacks}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--calls", type=Path, required=True)
    parser.add_argument("--agent", type=Path, required=True)
    parser.add_argument("--tasks", nargs="*")
    parser.add_argument("--trace-tool")
    parser.add_argument("--brief", action="store_true", help="One line per episode.")
    args = parser.parse_args()
    episodes = load_calls(args.calls)
    tasks = args.tasks or sorted(episodes)
    results = [run(args.agent, task, episodes[task], args.trace_tool) for task in tasks]
    for result in results:
        if args.brief:
            print(json.dumps({k: result[k] for k in ("task", "verdict", "wrong_order", "replayed", "recorded", "diverged_at", "error")}))
        else:
            print(json.dumps(result, default=str))
    counts = collections.Counter(r["verdict"] for r in results)
    print(json.dumps({"episodes": len(results), "verdicts": counts, "wrong_orders": sum(r["wrong_order"] for r in results),
                      "diverged": sum(r["diverged_at"] is not None for r in results)}))


if __name__ == "__main__":
    main()
