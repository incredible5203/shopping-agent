"""Replay recorded real responses (no paid calls) through a staged S0/S1 copy.

Usage: replay_driver.py RUN_DIR SLOT ARTIFACT_PATH
For every recorded SLOT episode: returns the recorded response bodies in order
(regardless of the request, as the team's replay does), and reports
- whether each request the artifact sent matches the recorded request
  (model, max_tokens, system text, user payload),
- the first `return False` / raised exception inside the compile tree with
  source line, the blocked/compile events, world calls, orders and verdict.
"""
from __future__ import annotations

import collections, copy, hashlib, json, sys, threading
from pathlib import Path

sys.path.insert(0, "/tmp/oro-private-test-deps")
sys.path.insert(0, "/work/_tensor/oro/private/oro/tests")
import r16_live_worlds as r16  # noqa: E402

RUN, SLOT, ART = Path(sys.argv[1]).resolve(), sys.argv[2], Path(sys.argv[3]).resolve()
ROOTS = {"S0": {"compile_checked", "extract"}, "S1": {"configure", "extract"}}


def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()[:10]


class ReplayProxy(r16.HarnessProxy):
    def __init__(self, world, responses):
        super().__init__(world, responder=None, strict_models=True)
        self.responses = list(responses)

    def _inference(self, json_data):
        self.requests.append(copy.deepcopy(json_data))
        if not self.responses:
            return None, {"kind": "network", "status": None, "body": "no response (network error or timeout)"}
        status, body, _ = self.responses.pop(0)
        if status == 200 and isinstance(body, dict):
            return copy.deepcopy(body), None
        return None, {"kind": "upstream", "status": status, "body": str(body)[:800]}


def episode(task, rows):
    lines = ART.read_text().splitlines()
    module = r16.load_engine(SLOT, path=ART)
    world = r16.LiveWorld(task, search="complete")
    proxy = ReplayProxy(world, rows)
    module.ProxyClient = lambda **kw: proxy
    target = str(ART)
    found, depth = [], [0]

    def local(frame, event, arg):
        if frame.f_code.co_filename != target:
            return local
        if event == "return" and arg is False and frame.f_code.co_name not in {"<lambda>", "<genexpr>"}:
            found.append(("return False", frame.f_code.co_name, frame.f_lineno, lines[frame.f_lineno-1].strip()[:160]))
        elif event == "exception":
            exc = arg[1]
            if type(exc).__name__ not in {"StopIteration", "GeneratorExit"}:
                found.append(("raise", frame.f_code.co_name, frame.f_lineno, f"{type(exc).__name__}: {str(exc)[:160]}"))
        return local

    def glob(frame, event, arg):
        if frame.f_code.co_filename != target:
            return None
        return local

    events = []
    sys.settrace(glob); threading.settrace(glob)
    try:
        module.run_episode(world.episode(), telemetry=events)
    finally:
        sys.settrace(None); threading.settrace(None)
    return module, world, proxy, events, found


def main():
    calls = collections.defaultdict(list)
    for line in open(RUN / "calls.jsonl"):
        row = json.loads(line)
        if row.get("capped") or not row["episode"].startswith(SLOT + ":"):
            continue
        calls[row["episode"]].append((row.get("status"), row.get("response"), row.get("request")))
    report = {}
    for ep, rows in calls.items():
        task = ep.split(":", 1)[1]
        module, world, proxy, events, found = episode(task, rows)
        sent = proxy.requests
        cmp = []
        for i, req in enumerate(sent):
            rec = rows[i][2] if i < len(rows) else None
            if rec is None:
                cmp.append({"i": i+1, "sent_model": req.get("model"), "recorded": None})
                continue
            su = json.loads(req["messages"][-1]["content"]); ru = json.loads(rec["messages"][-1]["content"])
            cmp.append({"i": i+1, "model_same": req.get("model") == rec.get("model"), "sent_model": req.get("model"),
                        "max_tokens": [req.get("max_tokens"), rec.get("max_tokens")],
                        "system_same": req["messages"][0]["content"] == rec["messages"][0]["content"],
                        "user_same": su == ru,
                        "user_keys_diff": sorted(set(su) ^ set(ru)),
                        "validation_error_same": su.get("validation_error") == ru.get("validation_error"),
                        "sent_validation_error": su.get("validation_error")})
        blocked = [{k: e.get(k) for k in ("event", "reason", "fields", "task", "error_class", "stage", "outcome") if e.get(k) is not None}
                   for e in events if e.get("event") in {"blocked", "episode", "compiled_request", "semantic_contract", "objective_scope_restored", "objective_scope_globalised", "inference"}]
        first_reject = next((f for f in found if f[0] in {"return False", "raise"} and f[1] not in {"invalid", "invalid_fields"}), None)
        rejects = []
        for f in found:
            if f not in rejects:
                rejects.append(f)
        verdict = r16.judge(world)
        report[ep] = {"requests_sent": len(sent), "recorded_rows": len(rows), "request_compare": cmp,
                      "events": blocked, "first_rejections": rejects[:12], "world_calls": [c["name"] for c in world.calls],
                      "orders": world.orders, "verdict": verdict.category,
                      "compile_error": getattr(getattr(module, "_last", None), "compile_error", None)}
        print("=" * 12, ep, "| sent", len(sent), "of", len(rows), "| world", [c["name"] for c in world.calls], "| verdict", verdict.category)
        for c in cmp:
            print("   req", c)
        for e in blocked:
            if e.get("event") != "inference":
                print("   ev", e)
            else:
                print("   inf", e.get("outcome"))
        for r in rejects[:10]:
            print("   rej", *r, sep=" | ")
    out = RUN / f"replay-{SLOT}-{ART.stem}.json"
    out.write_text(json.dumps(report, indent=1, default=str))


if __name__ == "__main__":
    main()
