"""Replay / mutation harness for M0 and M1 (no network). Kevin r18 multi review.

replay(slot, path, task, bodies)       -> exact recorded response bodies in order
run_contents(slot, path, task, contents, **world_kw) -> content strings in order
Each returns a dict with: per-call (model, max_tokens, repair detail sent, rejection raise
site file:line + message), world calls, orders, declines, verdict, events summary.
"""
from __future__ import annotations

import collections
import copy
import json
import os
import sys
import traceback
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, "/tmp/oro-private-test-deps")
sys.path.insert(0, "/work/_tensor/oro/private/oro/tests")
import r16_live_worlds as r16  # noqa: E402

REPRO = Path("/work/_tensor/oro/private/oro/notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro")
VALIDATORS = {"M0": ("OptimizerEpisode", "validate_compilation"), "M1": ("BasketFrontierAgent", "validate_request")}


def recorded(run, episode):
    out = []
    for line in open(REPRO / run / "calls.jsonl"):
        row = json.loads(line)
        if row["episode"] == episode and not row.get("capped"):
            out.append((row.get("status"), row.get("response")))
    return out


def recorded_content(run, episode):
    return [body["choices"][0]["message"]["content"] for status, body in recorded(run, episode)]


class ListProxy(r16.HarnessProxy):
    """Returns queued items in order. Item: ('body', dict) exact body, or ('content', str, finish)."""

    def __init__(self, world, items):
        super().__init__(world, responder=None, strict_models=True)
        self.items = list(items)

    def _inference(self, json_data):
        self.requests.append(copy.deepcopy(json_data))
        assert json_data.get("model") in r16.APPROVED, json_data.get("model")
        if not self.items:
            return None, {"kind": "network", "status": None, "body": "no response (network error or timeout)"}
        item = self.items.pop(0)
        if item[0] == "body":
            return copy.deepcopy(item[1]), None
        content, finish = item[1], (item[2] if len(item) > 2 else "stop")
        body = {"model": json_data["model"], "choices": [{"finish_reason": finish, "message": {"role": "assistant", "content": content}}],
                "usage": {"cost": 0.001, "prompt_tokens": 1000, "completion_tokens": 500}}
        return body, None


def _wrap_validator(module, slot, log):
    cls_name, meth = VALIDATORS[slot]
    cls = getattr(module, cls_name)
    original = getattr(cls, meth)

    def wrapped(self, value, *a, **k):
        try:
            result = original(self, value, *a, **k)
            log.append({"ok": True})
            return result
        except Exception as exc:  # record the raise site, re-raise unchanged
            tb = traceback.extract_tb(exc.__traceback__)
            site = tb[-1]
            chain = [f"{f.name}:{f.lineno}" for f in tb[-4:]]
            log.append({"ok": False, "type": type(exc).__name__, "msg": str(exc)[:300], "line": site.lineno,
                        "func": site.name, "chain": chain, "code": (site.line or "")[:200]})
            raise
    setattr(cls, meth, wrapped)


def _fake_clock(module):
    clock = {"t": 1000.0}

    def monotonic():
        clock["t"] += 0.001
        return clock["t"]
    import time
    module.time = SimpleNamespace(monotonic=monotonic, time=time.time, sleep=lambda s: None, perf_counter=time.perf_counter,
                                  perf_counter_ns=time.perf_counter_ns, monotonic_ns=lambda: int(monotonic() * 1e9),
                                  process_time=time.process_time)


def run_items(slot, path, task, items, world=None, **world_kw):
    for key in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
        os.environ.pop(key, None)
    module = r16.load_engine(slot, path=path)
    world = world or r16.LiveWorld(task, **({"search": "complete"} | world_kw))
    proxy = ListProxy(world, items)
    module.ProxyClient = lambda **kw: proxy
    _fake_clock(module)
    log, events, error = [], [], None
    _wrap_validator(module, slot, log)
    try:
        module.run_episode(world.episode(), telemetry=events)
    except BaseException as exc:
        error = f"{type(exc).__name__}: {exc}"[:300]
    calls = []
    for req in proxy.requests:
        user = req["messages"][-1]["content"]
        try:
            u = json.loads(user)
        except Exception:
            u = {}
        purpose = "compile" if "Extract" in req["messages"][0]["content"][:200] or "protocol" in u or ("request" in u and "tools" in u) else "other"
        calls.append({"model": req["model"], "max_tokens": req.get("max_tokens"), "purpose": purpose,
                      "repair": (u.get("repair") or {}).get("detail") if isinstance(u, dict) and isinstance(u.get("repair"), dict) else None})
    verdict = r16.judge(world)
    stops = [e for e in events if isinstance(e, dict) and e.get("event") in ("blocked", "stop", "episode_stop", "terminal")]
    return {"slot": slot, "task": task, "calls": calls, "validator": log, "world_calls": [c.get("name") for c in world.calls],
            "orders": world.orders, "declines": world.declines, "verdict": verdict.as_dict(), "error": error,
            "stop_events": [{k: v for k, v in e.items() if k in ("event", "stage", "reason", "reason_code", "detail", "cause")} for e in stops][:3],
            "event_names": collections.Counter(e.get("event") for e in events if isinstance(e, dict)).most_common(12),
            "world": world, "events": events}


def replay(slot, path, run, episode, **world_kw):
    task = episode.split(":", 1)[1]
    items = [("body", body) for status, body in recorded(run, episode)]
    return run_items(slot, path, task, items, **world_kw)


def run_contents(slot, path, task, contents, **world_kw):
    return run_items(slot, path, task, [("content",) + (c if isinstance(c, tuple) else (c,)) for c in contents], **world_kw)


def brief(res):
    v = res["validator"]
    rej = [f"{x['func']}:{x['line']} {x['msg'][:110]}" if not x["ok"] else "ACCEPTED" for x in v]
    return {"calls": [(c["model"].split("/")[-1], c["max_tokens"], c["purpose"]) for c in res["calls"]], "validator": rej,
            "world_calls": res["world_calls"][:40], "n_world": len(res["world_calls"]),
            "orders": [[(l.get("id"), l.get("how_many")) for l in o.get("lines", [])] for o in res["orders"]],
            "declines": [d.get("note", "")[:80] for d in res["declines"]],
            "verdict": res["verdict"].get("category"), "details": res["verdict"].get("details"), "error": res["error"]}
