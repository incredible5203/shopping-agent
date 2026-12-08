"""Detailed no-cost replay of recorded real responses (Kevin r18 review-mixed).

Usage: replay_detail.py ARTIFACT SLOT TASK CALLS_JSONL [--after network|scripted] [--out FILE]
Records: per inference call (model, max_tokens, request bytes, whether the
request messages equal the recorded request at the same index), world calls,
telemetry events, final world state and the oracle verdict.  After the
recorded responses run out, 'network' returns a network error (as the original
replay did) and 'scripted' continues with the R16 mixed scripted responder.
"""
import collections, copy, hashlib, json, re, sys, threading, time
from types import SimpleNamespace
sys.path.insert(0, "/tmp/oro-private-test-deps")
sys.path.insert(0, "/work/_tensor/oro/private/oro/tests")
import r16_live_worlds as r16  # noqa
import r16_mixed_live_responders as RM  # noqa

art, slot, task, calls_path = sys.argv[1:5]
after = "network"
out_path = None
if "--after" in sys.argv:
    after = sys.argv[sys.argv.index("--after") + 1]
if "--out" in sys.argv:
    out_path = sys.argv[sys.argv.index("--out") + 1]

recorded = []
for line in open(calls_path):
    row = json.loads(line)
    if row["episode"] == f"{slot}:{task}" and not row.get("capped"):
        recorded.append(row)


def h(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:12]


class Proxy(r16.HarnessProxy):
    def __init__(self, world, scripted):
        super().__init__(world, responder=None, strict_models=True)
        self.queue = list(recorded)
        self.scripted = scripted
        self.log = []

    def _inference(self, json_data):
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        idx = len(self.requests) - 1
        entry = {"i": idx, "model": payload.get("model"), "max_tokens": payload.get("max_tokens"),
                 "bytes": len(json.dumps(payload)), "tools": bool(payload.get("tools")),
                 "system_head": (payload.get("messages") or [{}])[0].get("content", "")[:60]}
        if self.queue:
            rec = self.queue.pop(0)
            req = rec.get("request") or {}
            norm=lambda m: re.sub(r'seconds_left(\\\\*)": [0-9.]+','seconds_left": N', json.dumps(m))
            same_msgs = norm(req.get("messages")) == norm(payload.get("messages"))
            same_model = req.get("model") == payload.get("model")
            entry.update(source="recorded", same_messages=same_msgs, same_model=same_model,
                         rec_model=req.get("model"))
            if not same_msgs:
                a, b = req.get("messages") or [], payload.get("messages") or []
                diff = [k for k in range(max(len(a), len(b))) if k >= len(a) or k >= len(b) or norm(a[k]) != norm(b[k])]
                entry["diff_msg_index"] = diff[:3]
                if diff and diff[0] < len(a) and diff[0] < len(b):
                    x, y = norm(a[diff[0]].get("content") or ""), norm(b[diff[0]].get("content") or "")
                    j = next((n for n in range(min(len(x), len(y))) if x[n] != y[n]), min(len(x), len(y)))
                    entry["diff_at"] = j
                    entry["rec_ctx"] = x[max(0, j - 80):j + 120]
                    entry["now_ctx"] = y[max(0, j - 80):j + 120]
            body = rec.get("response")
            status = rec.get("status")
            if status == 200 and isinstance(body, dict):
                ch = (body.get("choices") or [{}])[0]
                entry["finish"] = ch.get("finish_reason")
                entry["completion_tokens"] = (body.get("usage") or {}).get("completion_tokens")
                self.log.append(entry)
                return copy.deepcopy(body), None
            entry["error_status"] = status
            self.log.append(entry)
            return None, {"kind": "upstream", "status": status, "body": str(body)[:800]}
        if self.scripted is None:
            entry["source"] = "none->network"
            self.log.append(entry)
            return None, {"kind": "network", "status": None, "body": "no response (network error or timeout)"}
        entry["source"] = "scripted"
        self.log.append(entry)
        saved = self.responder
        self.responder = self.scripted
        try:
            return super()._inference(json_data) if False else self._scripted(json_data)
        finally:
            self.responder = saved

    def _scripted(self, json_data):
        answer = self.scripted(copy.deepcopy(json_data), self)
        if isinstance(answer, r16.ToolCalls):
            message = {"role": "assistant", "content": answer.content, "tool_calls": answer.calls}
            finish = "tool_calls"
        else:
            message = {"role": "assistant", "content": answer if isinstance(answer, str) else json.dumps(answer)}
            finish = "stop"
        return {"model": json_data["model"], "choices": [{"finish_reason": finish, "message": message}],
                "usage": {"cost": 0.002, "prompt_tokens": 1, "completion_tokens": 1}}, None


module = r16.load_engine(slot, path=art)
world = r16.LiveWorld(task, search="complete")
scripted = None
if after == "scripted":
    scripted = RM.x0(world) if slot == "X0" else RM.x1(world)
proxy = Proxy(world, scripted)
module.ProxyClient = lambda **kw: proxy
clock = {"t": 1000.0}


def monotonic():
    clock["t"] += 0.001
    return clock["t"]


module.time = SimpleNamespace(monotonic=monotonic, time=time.time, sleep=lambda s: None, perf_counter=time.perf_counter,
                              perf_counter_ns=time.perf_counter_ns, monotonic_ns=lambda: int(monotonic() * 1e9),
                              process_time=time.process_time)
events = []
err = {}


def target():
    try:
        module.run_episode(world.episode(), telemetry=events)
    except BaseException as exc:
        err["e"] = repr(exc)[:300]


t = threading.Thread(target=target, daemon=True)
t.start()
t.join(300)
verdict = r16.judge(world)
report = {
    "artifact": art, "slot": slot, "task": task, "after": after, "hung": t.is_alive(), "error": err.get("e"),
    "inference": proxy.log, "n_inference": len(proxy.log),
    "n_recorded_used": sum(1 for e in proxy.log if e.get("source") == "recorded"),
    "request_bytes_total": sum(e["bytes"] for e in proxy.log),
    "world_calls": [[c.get("name"), c.get("args")] for c in world.calls],
    "messages": world.messages, "replies": world.replies, "trolley": world.trolley, "orders": world.orders,
    "declines": world.declines, "end_reason": world.end_reason,
    "verdict": verdict.as_dict(),
    "events": [e for e in events if isinstance(e, dict) and e.get("event") in {"blocked", "stop", "stage", "finish", "terminal", "decision", "stopped"}][:40],
    "event_kinds": collections.Counter(str(e.get("event")) for e in events if isinstance(e, dict)),
}
text = json.dumps(report, indent=1, default=str)
if out_path:
    open(out_path, "w").write(text)
print(json.dumps({k: report[k] for k in ("slot", "task", "after", "n_inference", "n_recorded_used", "request_bytes_total",
                                         "world_calls", "orders", "declines", "end_reason", "error", "hung")}, default=str))
print("verdict:", report["verdict"]["category"], report["verdict"]["details"][:2])
print("same_messages:", [e.get("same_messages") for e in proxy.log if e.get("source") == "recorded"])
print("events:", dict(report["event_kinds"]))
for e in report["events"][:12]:
    print("  ev", json.dumps(e, default=str)[:300])
