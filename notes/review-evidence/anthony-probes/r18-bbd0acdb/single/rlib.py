"""Anthony r18 SINGLE replay library (no network).

Loads staged S0/S1 bytes by absolute path (sha-checked), replays the recorded real
responses from real-inference-repro/run*/calls.jsonl, optionally transforms each
recorded response in the replay layer (never the engine), and answers any other
task with an honest scripted responder.  Traces the first rejecting line in the
compile validator (S0 compile_checked / S1 configure) per compile attempt.
"""
from __future__ import annotations

import collections, copy, hashlib, json, os, re, sys, threading, time
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/oro-private-test-deps")
sys.path.insert(0, "/work/_tensor/oro/private/oro/tests")
import r16_live_worlds as L  # noqa: E402

HERE = Path(__file__).resolve().parent
REPRO = Path("/work/_tensor/oro/private/oro/notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro")
STAGE = HERE / "stage"
VERSIONS = {
    "S0-v22": ("S0", STAGE / "S0-v22-86830260.py", "bc5cd1dec0b5", "single_precision.verification_fsm.v22"),
    "S0-v24": ("S0", STAGE / "S0-v24-bbd0acdb.py", "5b9e9c5ac1a4", "single_precision.verification_fsm.v24"),
    "S1-v20": ("S1", STAGE / "S1-v20-b393eeb4.py", "ea298fa09f94", "single_precision.obligation_graph.v20"),
    "S1-v21": ("S1", STAGE / "S1-v21-bbd0acdb.py", "c188340e3ead", "single_precision.obligation_graph.v21"),
}
GOALS = ["t-0040fbe66b", "t-20fcb00ff0", "t-fc0b16b797"]
GOAL_NAME = {"t-0040fbe66b": "router", "t-20fcb00ff0": "dining", "t-fc0b16b797": "glasses"}
ROOT_FN = {"S0": "compile_checked", "S1": "configure"}


def load(version):
    slot, path, sha, impl = VERSIONS[version]
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest().startswith(sha), (version, hashlib.sha256(raw).hexdigest()[:12])
    module = L.load_engine(slot, path=path)
    assert module.IMPLEMENTATION_ID == impl, module.IMPLEMENTATION_ID
    return module


def recorded(slot, task):
    rows = []
    for run in ("run1", "run2", "run3"):
        for line in open(REPRO / run / "calls.jsonl"):
            row = json.loads(line)
            if row.get("episode") == f"{slot}:{task}" and not row.get("capped"):
                rows.append(row)
    return rows


def content_of(body):
    try:
        return body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return None


def with_content(body, text, finish=None):
    body = copy.deepcopy(body)
    body["choices"][0]["message"]["content"] = text
    if finish:
        body["choices"][0]["finish_reason"] = finish
    return body


def task_of(payload):
    system = str(payload["messages"][0].get("content", ""))
    match = re.match(r"\s*(single\.[a-z_]+)", system)
    return match.group(1) if match else None


def diff_keys(a, b, prefix=""):
    """Short structural diff of two JSON values (for request comparison)."""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append(f"+{prefix}{k}")
            elif k not in b:
                out.append(f"-{prefix}{k}")
            elif a[k] != b[k]:
                out += diff_keys(a[k], b[k], prefix + k + ".")
    elif a != b:
        out.append(f"~{prefix.rstrip('.')}")
    return out


class Proxy(L.HarnessProxy):
    """Recorded single.request responses (optionally transformed) in order; scripted for other tasks."""

    def __init__(self, world, slot, rows, *, transform=None, scripted=None, strict_order=False, script_requests=False):
        super().__init__(world, responder=None, strict_models=True)
        self.script_requests = script_requests
        self.rows, self.slot = list(rows), slot
        self.transform, self.scripted, self.strict_order = transform, scripted, strict_order
        self.log = []   # one dict per inference request

    def _inference(self, json_data):
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        assert payload.get("model") in L.APPROVED, payload.get("model")
        task = task_of(payload)
        entry = {"n": len(self.log) + 1, "task": task, "model": payload.get("model"), "max_tokens": payload.get("max_tokens"),
                 "source": None}
        self.log.append(entry)
        use_record = task == "single.request" or self.strict_order
        pick = None
        if use_record and self.rows:
            if getattr(self, "select", "order") == "model":
                pick = next((i for i, row in enumerate(self.rows) if row["model"] == payload.get("model")), None)
            else:
                pick = 0
        if pick is not None:
            row = self.rows.pop(pick)
            req = row["request"]
            entry["recorded_call"] = row["call"]
            entry["recorded_model"] = row["model"]
            entry["same_model"] = req.get("model") == payload.get("model")
            entry["same_max_tokens"] = req.get("max_tokens") == payload.get("max_tokens")
            entry["same_system"] = req["messages"][0]["content"] == payload["messages"][0]["content"]
            entry["same_user"] = req["messages"][-1]["content"] == payload["messages"][-1]["content"]
            if not entry["same_user"]:
                try:
                    entry["user_diff"] = diff_keys(json.loads(req["messages"][-1]["content"]), json.loads(payload["messages"][-1]["content"]))[:12]
                except ValueError:
                    entry["user_diff"] = ["non-json"]
            body = row["response"]
            if getattr(self, "relabel", False) and body.get("model") != payload.get("model"):
                body = copy.deepcopy(body); body["model"] = payload.get("model"); entry["relabelled_from"] = row["model"]
            entry["source"] = "recorded"
            entry["finish"] = body["choices"][0].get("finish_reason")
            if self.transform is not None:
                new = self.transform(body, entry, payload)
                if new is not body:
                    entry["source"] = "recorded+normalised"
                body = new
            entry["usage"] = body.get("usage")
            return copy.deepcopy(body), None
        if use_record:
            entry["source"] = "BEYOND_RECORD"
            if self.scripted is None or task == "single.request" and not self.script_requests:
                return None, {"kind": "network", "status": None, "body": "no recorded response"}
        if self.scripted is None:
            entry["source"] = "none"
            return None, {"kind": "network", "status": None, "body": "no scripted responder"}
        answer = self.scripted(payload, self)
        entry["source"] = "scripted"
        if isinstance(answer, L.Truncated):
            message, finish = {"role": "assistant", "content": answer.content}, "length"
        else:
            message, finish = {"role": "assistant", "content": answer if isinstance(answer, str) else json.dumps(answer)}, "stop"
        return {"model": payload["model"], "choices": [{"finish_reason": finish, "message": message}],
                "usage": {"cost": 0.0, "prompt_tokens": 0, "completion_tokens": 0}}, None


def run(version, task, *, transform=None, scripted=None, strict_order=False, rows=None, world=None, trace=True, watchdog=300,
        script_requests=False, select="order", relabel=False):
    slot = VERSIONS[version][0]
    module = load(version)
    world = world or L.LiveWorld(task, search="complete")
    proxy = Proxy(world, slot, recorded(slot, task) if rows is None else rows, transform=transform, scripted=scripted,
                  strict_order=strict_order, script_requests=script_requests)
    proxy.select, proxy.relabel = select, relabel
    module.ProxyClient = lambda **kwargs: proxy
    clock = {"t": 1000.0}

    def monotonic():
        clock["t"] += 0.001
        return clock["t"]
    module.time = SimpleNamespace(monotonic=monotonic, time=time.time, sleep=lambda s: None, perf_counter=time.perf_counter,
                                  perf_counter_ns=time.perf_counter_ns, monotonic_ns=lambda: int(monotonic() * 1e9),
                                  process_time=time.process_time)
    target = str(VERSIONS[version][1])
    lines = Path(target).read_text().splitlines()
    root = ROOT_FN[slot]
    attempts = []           # one list of rejection rows per compile attempt
    depth = [0]

    def local(frame, event, arg):
        if frame.f_code.co_filename != target:
            return local
        name = frame.f_code.co_name
        if event == "return" and arg is False and name == root and depth[0] == 1:
            attempts[-1].append(("return False", name, frame.f_lineno, lines[frame.f_lineno - 1].strip()[:160]))
        elif event == "exception" and depth[0] >= 1:
            exc = arg[1]
            if type(exc).__name__ not in {"GeneratorExit", "StopIteration"}:
                row = ("raise", name, frame.f_lineno, f"{type(exc).__name__}: {str(exc)[:200]}")
                if row not in attempts[-1]:
                    attempts[-1].append(row)
        if event == "return" and name == root:
            depth[0] -= 1
            if depth[0] == 0:
                attempts[-1].append(("result", name, frame.f_lineno, repr(arg)[:40]))
        return local

    def global_trace(frame, event, arg):
        if frame.f_code.co_filename != target:
            return None
        if frame.f_code.co_name == root:
            depth[0] += 1
            if depth[0] == 1:
                attempts.append([])
            return local
        return local if depth[0] > 0 else None

    events, out = [], {}

    def body():
        if trace:
            sys.settrace(global_trace)
        try:
            module.run_episode(world.episode(), telemetry=events)
        except BaseException as exc:
            out["error"] = repr(exc)[:300]
        finally:
            sys.settrace(None)
    th = threading.Thread(target=body, daemon=True)
    th.start()
    th.join(watchdog)
    verdict = L.judge(world)
    return SimpleNamespace(version=version, task=task, module=module, world=world, proxy=proxy, events=events,
                           attempts=attempts, error=out.get("error"), hung=th.is_alive(), verdict=verdict)


def summary(r):
    blocked = [(e.get("reason"), e.get("task"), e.get("fields") or e.get("tool")) for e in r.events if e.get("event") == "blocked"]
    episode = [e for e in r.events if e.get("event") == "episode"]
    inf = [(e.get("model", "").split("/")[-1], e.get("outcome"), e.get("purpose") or e.get("task")) for e in r.events if e.get("event") == "inference"]
    return {"world_calls": [c.get("name") for c in r.world.calls], "orders": r.world.orders, "declines": r.world.declines,
            "verdict": r.verdict.category, "blocked": blocked[:8],
            "episode": {k: v for k, v in (episode[-1] if episode else {}).items() if k in {"outcome", "reason", "error_class", "stage"}},
            "inference": inf, "error": r.error, "hung": r.hung}
