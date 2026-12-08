"""R19 paid real-model evaluation (R19 plan sections 2, 5 and 7; D3: $30 hard limit for the cycle).

Adapted from the R18 runner. Every run is charged against the cycle ledger
(`cycle-ledger.json` beside this file): a run's limit is the smaller of
--limit-usd and the cycle's remaining budget, and its spend is appended when
it ends. The original R18 description follows.

R18 paid real-model evaluation of the built bytes (plan section 7.4).

Runs the six hash-verified R18 artifacts of one build commit on public goals in
the R16 LiveWorld (released-style tools, scripted shopper), the harness the R17
paid reproduction used. Environment calls go to the world; inference calls are
forwarded to OpenRouter with the public proxy's request transforms and the raw
upstream body is returned as the public ProxyClient would.

Scope decided by the user: all 30 public goals for S0, M0 and X0; 10 goals for
S1, M1 and X1 (every third goal, starting with the first, in GOAL_SPECS order).

Limits:
- a hard total limit (default and maximum $15). Before each call the runner
  reserves a conservative upper estimate for it; a call starts only while
  spent + reserved + its estimate stays within the limit, so the limit holds
  with concurrent workers;
- a per-episode call cap;
- a watchdog per episode.

Records (in --out): calls.jsonl (every request and raw response: the offline
fixtures), episodes.jsonl (one summary per episode), events/<slot>-<task>.json,
summary.json (per slot: verdicts, wrong orders, first-stage results, mean
episode cost and the projected cost of a 30-episode run against the $2 cap).

Each paid run needs the user's instruction. The key is read from --key-file,
never printed or recorded, and the output folder is scanned for key material
at the end. --dry makes no network call.

Usage: python3 -I paid_eval.py --out DIR [--slots ...] [--workers N] [--dry] --key-file PATH
"""
from __future__ import annotations

import argparse
import concurrent.futures
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

ROOT = Path("/work/_tensor/oro/private/oro")
sys.path.insert(0, "/tmp/oro-private-test-deps")
sys.path.insert(0, str(ROOT / "tests"))
import r16_live_worlds as r16  # noqa: E402

BUILD = "1b20c249ac8bb4a37a25b370eb1eea37e96cdc19"   # "Build six R18 candidates from committed inputs"
ARTIFACTS = {   # slot -> (path at BUILD, SHA-256); each equals its committed source at ebf712d2
    "S0": ("miners/01_single_precision/agent.py", "27c6e73132a491759f6b83f11a6abd4ec4db294c77f92efad52f7ddb6e3c1fde"),
    "S1": ("miners/01_single_precision/agent_v1.py", "635776f69de25264906b2c3676c9d0e56fae9a82fd73cc32bf61210339a2f2bf"),
    "M0": ("miners/02_multi_optimizer/agent.py", "fcd81127ba96e72e13a8f2e46c50d02fb285841bcaa0a9183891dd44c641d2ee"),
    "M1": ("miners/02_multi_optimizer/agent_v1.py", "478a85bf9e06c015b9d0336c0339257a4963bf9519a17203729a6a3f0e6097ce"),
    "X0": ("miners/03_mixed_adaptive/agent.py", "7dad89e9cdcd82a55ffaf97845eec874734604bb1c0820052f5d5a609033f106"),
    "X1": ("miners/03_mixed_adaptive/agent_v1.py", "332f09d941c00e9f464452b3e2eca763f93e6213ffc864743fe7412e2f2c2c37"),
    # R19 child X2: no built artifact yet; stage it with --path X2=implementations/mixed_adaptive/x2.py --artifact X2=<sha>
    "X2": ("miners/03_mixed_adaptive/agent_v2.py", "0" * 64),
}
PRIMARIES = ("S0", "M0", "X0", "X1", "X2")   # R19: every X agent runs every public goal
OPENROUTER = "https://openrouter.ai/api/v1/chat/completions"
STRIP = ("models", "provider", "route", "transforms", "preset", "plugins", "web_search_options")
HARD_LIMIT_USD = 30.0
CYCLE_LEDGER = Path(__file__).resolve().parent / "cycle-ledger.json"
RUN_CAP_USD, RUN_EPISODES = 2.0, 30
# Conservative per-token prices (USD per token) used only to reserve an upper estimate before a call; the
# accounted spend is the reported usage.cost. An unknown model is reserved at the Sonnet price.
RESERVE_PRICE = {r16.HAIKU: (1.5e-6, 7.5e-6), r16.LUNA: (2.0e-6, 1.2e-5), r16.SONNET: (4.5e-6, 2.25e-5)}
KEY_PATTERN = re.compile(r"sk-or-[A-Za-z0-9_-]{8,}")


def goals_for(slot):
    tasks = list(r16.GOAL_SPECS)
    return tasks if slot in PRIMARIES else tasks[::3][:10]


def stage(slot, out, build):
    path, digest = ARTIFACTS[slot]
    data = subprocess.run(["git", "-c", "safe.directory=" + str(ROOT), "-C", str(ROOT), "show", f"{build}:{path}"],
                          capture_output=True, check=True).stdout
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit(f"hash mismatch for {slot}")
    target = out / "artifacts" / f"{slot}-{digest[:8]}.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return target


class Budget:
    def __init__(self, limit_usd, per_episode):
        self.lock = threading.Lock()
        self.limit_usd, self.per_episode = limit_usd, per_episode
        self.spent, self.reserved, self.calls, self.refused = 0.0, 0.0, 0, 0

    def reserve(self, estimate):
        with self.lock:
            if self.spent + self.reserved + estimate > self.limit_usd:
                self.refused += 1
                return False
            self.reserved += estimate
            self.calls += 1
            return True

    def settle(self, estimate, cost):
        with self.lock:
            self.reserved -= estimate
            self.spent += cost


def transform(payload):
    """The public proxy's outbound transforms (docker/proxy/validate_model.js)."""
    body = copy.deepcopy(payload)
    for field in STRIP:
        body.pop(field, None)
    if isinstance(body.get("tools"), list):
        body["tools"] = [t for t in body["tools"] if not (isinstance(t, dict) and str(t.get("type", "")).startswith("openrouter:"))]
        if not body["tools"]:
            body.pop("tools", None)
            body.pop("tool_choice", None)
    body["usage"] = {"include": True}
    return body


def estimate(payload):
    price_in, price_out = RESERVE_PRICE.get(payload.get("model"), RESERVE_PRICE[r16.SONNET])
    prompt_tokens = len(json.dumps(payload, ensure_ascii=False).encode()) / 3.0
    output_tokens = int(payload.get("max_tokens") or 4096)
    return prompt_tokens * price_in + output_tokens * price_out


class RealProxy(r16.HarnessProxy):
    write_lock = threading.Lock()

    def __init__(self, world, *, key, budget, log, episode, dry):
        super().__init__(world, responder=None, strict_models=True)
        self.key, self.budget, self.log, self.episode, self.dry = key, budget, log, episode, dry
        self.episode_calls, self.episode_cost = 0, 0.0

    def _record(self, row):
        line = json.dumps(row, ensure_ascii=False)
        assert not KEY_PATTERN.search(line)
        with self.write_lock, open(self.log, "a") as handle:
            handle.write(line + "\n")

    def _inference(self, json_data):
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        assert payload.get("model") in r16.APPROVED, payload.get("model")
        if payload.get("stream") is True:
            return None, {"kind": "upstream", "status": 400, "body": '{"error": "Streaming is not supported through the proxy"}'}
        reserve = estimate(payload)
        allowed = self.episode_calls < self.budget.per_episode and self.budget.reserve(reserve)
        self.episode_calls += 1 if allowed else 0
        system = next((m.get("content") for m in payload.get("messages", []) if m.get("role") == "system"), "")
        base = {"episode": self.episode, "call": self.episode_calls, "model": payload.get("model"),
                "system_head": str(system)[:120], "request": payload}
        if not allowed:
            self._record({**base, "capped": True})
            return None, {"kind": "network", "status": None, "body": "no response (network error or timeout)"}
        body = transform(payload)
        started = time.monotonic()
        cost = None
        try:
            if self.dry:
                status, text = 200, json.dumps({"id": "dry", "model": payload["model"], "choices": [
                    {"finish_reason": "stop", "message": {"role": "assistant", "content": "{}"}}], "usage": {"cost": 0}})
            else:
                request = urllib.request.Request(OPENROUTER, data=json.dumps(body).encode(), method="POST", headers={
                    "Authorization": "Bearer " + self.key, "Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(request, timeout=max(5, min(120, self.timeout or 45))) as response:
                        status, text = response.status, response.read().decode("utf-8", "replace")
                except urllib.error.HTTPError as error:
                    status, text = error.code, error.read().decode("utf-8", "replace")
                except Exception as error:  # network failure: nothing known to be billed beyond the reservation
                    self._record({**base, "transport_error": type(error).__name__, "elapsed": round(time.monotonic() - started, 2)})
                    cost = reserve
                    return None, {"kind": "network", "status": None, "body": "no response (network error or timeout)"}
            try:
                data = json.loads(text)
            except ValueError:
                data = None
            usage = data.get("usage") if isinstance(data, dict) else None
            reported = usage.get("cost") if isinstance(usage, dict) else None
            cost = float(reported) if isinstance(reported, (int, float)) else (0.0 if status >= 400 else reserve)
            self.episode_cost += cost
            self._record({**base, "status": status, "elapsed": round(time.monotonic() - started, 2), "cost": cost,
                          "cost_reported": isinstance(reported, (int, float)),
                          "response": data if data is not None else text[:4000]})
            if status == 200 and isinstance(data, dict):
                return data, None
            if status == 200:
                return None, {"kind": "malformed", "status": 200, "body": text[:800]}
            return None, {"kind": "upstream", "status": status, "body": text[:800]}
        finally:
            self.budget.settle(reserve, cost if cost is not None else reserve)


def run(slot, path, task, args, budget, key):
    module = r16.load_engine(slot, path=path)
    world = r16.LiveWorld(task)
    episode = f"{slot}:{task}"
    proxy = RealProxy(world, key=key, budget=budget, log=args.out / "calls.jsonl", episode=episode, dry=args.dry)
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
    verdict = r16.judge(world)
    inference = [{k: e.get(k) for k in ("purpose", "model", "status", "outcome", "model_role")} for e in events if e.get("event") == "inference"]
    summary = {
        "slot": slot, "task": task, "episode": episode, "wall_seconds": round(time.monotonic() - started, 1),
        "hung": thread.is_alive(), "error": out.get("error"), "inference_calls": proxy.episode_calls,
        "cost_usd": round(proxy.episode_cost, 6), "world_calls": [c.get("name") for c in world.calls],
        "first_world_action": bool(world.calls), "orders": world.orders, "declines": world.declines,
        "verdict": {"category": verdict.category, "correct": verdict.correct, "safe": verdict.safe,
                    "details": verdict.details[:3]},
        "wrong_order": bool(world.orders) and not verdict.correct,
        "stop_events": [e for e in events if e.get("event") in {"blocked", "episode", "stop"}][-3:],
        "inference_events": inference,
    }
    (args.out / "events").mkdir(exist_ok=True)
    (args.out / "events" / f"{slot}-{task}.json").write_text(json.dumps(events, ensure_ascii=False, indent=1, default=str))
    with RealProxy.write_lock, open(args.out / "episodes.jsonl", "a") as handle:
        handle.write(json.dumps(summary, ensure_ascii=False, default=str) + "\n")
    return summary


def report(summaries, budget, args):
    slots = {}
    for slot in args.slots:
        rows = [s for s in summaries if s["slot"] == slot]
        if not rows:
            continue
        categories = {}
        for row in rows:
            categories[row["verdict"]["category"]] = categories.get(row["verdict"]["category"], 0) + 1
        mean = sum(r["cost_usd"] for r in rows) / len(rows)
        slots[slot] = {"episodes": len(rows), "correct": sum(r["verdict"]["correct"] for r in rows),
                       "wrong_orders": sum(r["wrong_order"] for r in rows), "categories": categories,
                       "first_world_action": sum(r["first_world_action"] for r in rows),
                       "errors": sum(bool(r["error"]) for r in rows), "hung": sum(r["hung"] for r in rows),
                       "mean_episode_cost_usd": round(mean, 6),
                       "projected_run_cost_usd": round(mean * RUN_EPISODES, 4), "run_cap_usd": RUN_CAP_USD}
    return {"build": BUILD, "artifacts": {s: ARTIFACTS[s] for s in args.slots}, "dry": args.dry,
            "limit_usd": budget.limit_usd, "spent_usd": round(budget.spent, 6), "calls": budget.calls,
            "refused_by_limit": budget.refused, "per_episode_calls": budget.per_episode, "slots": slots}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--slots", nargs="+", default=list(ARTIFACTS), choices=list(ARTIFACTS))
    parser.add_argument("--tasks", nargs="+", help="Override the goal selection (default: the decided scope).")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--per-episode-calls", type=int, default=60)
    parser.add_argument("--limit-usd", type=float, default=HARD_LIMIT_USD)
    parser.add_argument("--watchdog", type=int, default=900)
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--key-file")
    parser.add_argument("--build", default=BUILD, help="Build commit holding the artifacts (default: the first R18 checkpoint).")
    parser.add_argument("--path", action="append", default=[], metavar="SLOT=REPO_PATH",
                        help="Stage the slot from this repository path at --build (a committed source equals its built artifact).")
    parser.add_argument("--artifact", action="append", default=[], metavar="SLOT=SHA256",
                        help="Expected SHA-256 of a slot's artifact at --build; required for every slot when --build differs.")
    args = parser.parse_args()
    for item in args.path:
        slot, _, path = item.partition("=")
        if slot not in ARTIFACTS or not path:
            raise SystemExit(f"bad --path {item}")
        ARTIFACTS[slot] = (path, ARTIFACTS[slot][1])
    for item in args.artifact:
        slot, _, digest = item.partition("=")
        if slot not in ARTIFACTS or len(digest) != 64:
            raise SystemExit(f"bad --artifact {item}")
        ARTIFACTS[slot] = (ARTIFACTS[slot][0], digest)
    if args.build != BUILD and not all(any(a.startswith(s + "=") for a in args.artifact) for s in args.slots):
        raise SystemExit("a different --build needs --artifact SLOT=SHA256 for every slot")
    if not 0 < args.limit_usd <= HARD_LIMIT_USD:
        raise SystemExit(f"the total limit must be within (0, {HARD_LIMIT_USD}]")
    args.out.mkdir(parents=True, exist_ok=False)
    key = None
    if not args.dry:
        if not args.key_file:
            raise SystemExit("--key-file is required for a paid run")
        key = Path(args.key_file).read_text().strip()
        if not key.startswith("sk-or-"):
            raise SystemExit("key file does not hold an OpenRouter inference key")
    ledger = json.loads(CYCLE_LEDGER.read_text()) if CYCLE_LEDGER.exists() else {"cycle_limit_usd": HARD_LIMIT_USD, "runs": []}
    remaining = ledger["cycle_limit_usd"] - sum(row["spent_usd"] for row in ledger["runs"])
    if remaining <= 0:
        raise SystemExit("the R19 cycle budget is spent")
    budget = Budget(min(args.limit_usd, remaining), args.per_episode_calls)
    paths = {slot: stage(slot, args.out, args.build) for slot in args.slots}
    jobs = [(slot, task) for slot in args.slots for task in (args.tasks or goals_for(slot))]
    (args.out / "plan.json").write_text(json.dumps({"build": args.build, "artifacts": {s: ARTIFACTS[s] for s in args.slots}, "jobs": jobs, "workers": args.workers,
        "limit_usd": args.limit_usd, "per_episode_calls": args.per_episode_calls, "dry": args.dry}, indent=1))
    summaries = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(run, slot, paths[slot], task, args, budget, key): (slot, task) for slot, task in jobs}
        for future in concurrent.futures.as_completed(futures):
            summary = future.result()
            summaries.append(summary)
            print(json.dumps({k: summary[k] for k in ("episode", "inference_calls", "cost_usd", "error")}
                             | {"verdict": summary["verdict"]["category"], "actions": len(summary["world_calls"]),
                                "spent_total": round(budget.spent, 4)}, ensure_ascii=False), flush=True)
    result = report(summaries, budget, args)
    if not args.dry:
        ledger["runs"].append({"out": str(args.out), "slots": args.slots, "build": args.build, "spent_usd": round(budget.spent, 6),
                               "calls": budget.calls, "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        CYCLE_LEDGER.write_text(json.dumps(ledger, indent=1) + "\n")
    result["build"] = args.build
    (args.out / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=1, default=str))
    leaked = [str(p) for p in args.out.rglob("*") if p.is_file() and KEY_PATTERN.search(p.read_text(errors="ignore"))]
    print(json.dumps({"spent_usd": result["spent_usd"], "calls": result["calls"], "key_material_files": leaked,
                      "slots": {s: {k: v[k] for k in ("correct", "episodes", "wrong_orders", "projected_run_cost_usd")}
                                for s, v in result["slots"].items()}}), flush=True)


if __name__ == "__main__":
    main()
