"""Real-inference reproduction of the R17 first-stage stop (user-authorized paid run, 2026-12-07).

Runs the exact R17 primary artifacts (build commit 86830260, hash-verified) on
public qualifying goals inside the R16 LiveWorld (released-style tools, scripted
shopper). Environment calls go to the world. Inference calls are forwarded to
OpenRouter with the public proxy's request transforms (routing fields stripped,
usage.include forced) and the raw upstream body is returned as the public
ProxyClient would. Calls are capped per episode and the total cost is bounded.

The key is read from a file and never printed or recorded.

Usage: python3 -I live_compile_repro.py --slots S0 M0 --tasks t-... --out DIR [--dry]
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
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

COMMIT = "86830260"   # primary build; the six-file build b393eeb4 carries the same primary bytes
ARTIFACTS = {   # slot -> (commit, path, sha256), all present in b393eeb4 miners/six-candidates.json
    "S0": ("86830260", "miners/01_single_precision/agent.py", "bc5cd1dec0b57220c0a8cd61310bd27f388fc93939f07db34106b2280e5c3682"),
    "M0": ("86830260", "miners/02_multi_optimizer/agent.py", "b5690509a773f8343c9b674c21a7a0ee5d81a9efaee50c0e7d11b03bd16e7907"),
    "S1": ("b393eeb4", "miners/01_single_precision/agent_v1.py", "ea298fa09f94f7ac07f16a2a5c41d817726c4fdb17e75a578d13c58baef1dd0b"),
    "M1": ("b393eeb4", "miners/02_multi_optimizer/agent_v1.py", "fc2ea74321c41ee248dae3ecb2a39a1d93216d64e358d66960eac809028a8732"),
    "X0": ("86830260", "miners/03_mixed_adaptive/agent.py", "5537960ff796c077df0492497cbdb56ba5d24cbd4e7588422c77c976bc6f4c9b"),
    "X1": ("b393eeb4", "miners/03_mixed_adaptive/agent_v1.py", "9ef022ce1bed360b37c20587ad4da48e823f367eb4c6aa6b334781d12fad04ee"),
}
OPENROUTER = "https://openrouter.ai/api/v1/chat/completions"
STRIP = ("models", "provider", "route", "transforms", "preset", "plugins", "web_search_options")


def stage(slot, out):
    commit, path, sha = ARTIFACTS[slot]
    data = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{path}"], capture_output=True, check=True).stdout
    if hashlib.sha256(data).hexdigest() != sha:
        raise SystemExit(f"hash mismatch for {slot}")
    target = out / f"{slot}-{commit}.py"
    target.write_bytes(data)
    return target


class Budget:
    def __init__(self, limit_usd, per_episode):
        self.lock = threading.Lock()
        self.limit_usd, self.per_episode = limit_usd, per_episode
        self.spent, self.calls = 0.0, 0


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


class RealProxy(r16.HarnessProxy):
    def __init__(self, world, *, key, budget, log, episode, dry):
        super().__init__(world, responder=None, strict_models=True)
        self.key, self.budget, self.log, self.episode, self.dry = key, budget, log, episode, dry
        self.episode_calls, self.episode_cost = 0, 0.0

    def _record(self, row):
        with open(self.log, "a") as handle:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    def _inference(self, json_data):
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        assert payload.get("model") in r16.APPROVED, payload.get("model")
        if payload.get("stream") is True:
            return None, {"kind": "upstream", "status": 400, "body": '{"error": "Streaming is not supported through the proxy"}'}
        with self.budget.lock:
            capped = self.episode_calls >= self.budget.per_episode or self.budget.spent >= self.budget.limit_usd
            if not capped:
                self.episode_calls += 1
                self.budget.calls += 1
        index = self.episode_calls
        system = next((m.get("content") for m in payload.get("messages", []) if m.get("role") == "system"), "")
        base = {"episode": self.episode, "call": index, "model": payload.get("model"),
                "system_head": str(system)[:120], "request": payload}
        if capped:
            self._record({**base, "capped": True})
            return None, {"kind": "network", "status": None, "body": "no response (network error or timeout)"}
        body = transform(payload)
        started = time.monotonic()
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
            except Exception as error:  # network failure
                self._record({**base, "transport_error": type(error).__name__, "elapsed": time.monotonic() - started})
                return None, {"kind": "network", "status": None, "body": "no response (network error or timeout)"}
        elapsed = time.monotonic() - started
        try:
            data = json.loads(text)
        except ValueError:
            data = None
        cost = 0.0
        if isinstance(data, dict):
            usage = data.get("usage") or {}
            cost = float(usage.get("cost") or 0.0)
        with self.budget.lock:
            self.budget.spent += cost
        self.episode_cost += cost
        self._record({**base, "status": status, "elapsed": round(elapsed, 2), "cost": cost,
                      "response": data if data is not None else text[:4000]})
        if status == 200 and isinstance(data, dict):
            return data, None
        if status == 200:
            return None, {"kind": "malformed", "status": 200, "body": text[:800]}
        return None, {"kind": "upstream", "status": status, "body": text[:800]}


def run(slot, path, task, args, budget, key):
    module = r16.load_engine(slot, path=path)
    world = r16.LiveWorld(task, search=args.search)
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
    summary = {
        "episode": episode, "wall_seconds": round(time.monotonic() - started, 1), "hung": thread.is_alive(),
        "error": out.get("error"), "inference_calls": proxy.episode_calls, "cost_usd": round(proxy.episode_cost, 6),
        "world_calls": [c.get("name") for c in world.calls], "orders": world.orders, "declines": world.declines,
        "verdict": {"category": verdict.category, "details": verdict.details},
        "blocked_events": [e for e in events if e.get("event") == "blocked"],
        "inference_events": [{k: e.get(k) for k in ("purpose", "model", "status", "outcome", "shape")}
                             for e in events if e.get("event") == "inference"],
    }
    (args.out / f"events-{slot}-{task}.json").write_text(json.dumps(events, ensure_ascii=False, indent=1, default=str))
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--slots", nargs="+", default=["M0", "S0"])
    parser.add_argument("--tasks", nargs="+", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--search", default="complete")
    parser.add_argument("--per-episode-calls", type=int, default=10)
    parser.add_argument("--limit-usd", type=float, default=1.0)
    parser.add_argument("--watchdog", type=int, default=300)
    parser.add_argument("--dry", action="store_true")
    parser.add_argument("--key-file", default=os.environ.get("ORO_REPRO_KEY_FILE", "/root/.oro-openrouter-key"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    key = None
    if not args.dry:
        key = Path(args.key_file).read_text().strip()
        if not key.startswith("sk-or-"):
            raise SystemExit("key file does not hold an OpenRouter inference key")
    budget = Budget(args.limit_usd, args.per_episode_calls)
    summaries = []
    for slot in args.slots:
        path = stage(slot, args.out)
        for task in args.tasks:
            summary = run(slot, path, task, args, budget, key)
            summaries.append(summary)
            print(json.dumps({k: summary[k] for k in ("episode", "inference_calls", "cost_usd", "world_calls", "error")}
                             | {"verdict": summary["verdict"]["category"],
                                "blocked": [(b.get("reason"), b.get("stage")) for b in summary["blocked_events"]]},
                             ensure_ascii=False), flush=True)
    (args.out / "summary.json").write_text(json.dumps({"artifacts": {s: ARTIFACTS[s] for s in args.slots}, "search": args.search, "dry": args.dry,
        "spent_usd": round(budget.spent, 6), "calls": budget.calls, "episodes": summaries}, ensure_ascii=False, indent=1, default=str))
    print("TOTAL spent_usd", round(budget.spent, 6), "calls", budget.calls)


if __name__ == "__main__":
    main()
