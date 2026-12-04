"""(1) M6: suite-160 plain router task with a deterministic fake clock that adds N seconds per model call.
(2) H5: hidden-need field ranking (A2 catalogue: r03 ports=2, so colour/ports/wifi all split the first three rows);
    bare 'Yes.' approval so a wrong pick becomes a purchase. Correct = r03 (only 5V Wi-Fi 6 in stock <=1500)."""
from base7 import *
import types, time as _time
import e2e_src as E
AG = with_history()

def shopper_factory(approval="Yes."):
    def shopper(m, w):
        if "observed property" in m or m.startswith("What "):
            return "Yes, it has to be Wi-Fi 6." if "wifi" in m.casefold() else "No preference."
        if m.startswith("May I buy") or "may I buy" in m:
            return approval
        return "I'm not sure what you mean."
    return shopper
def reply(ctx):
    text, qq = ctx["reply"], ctx["question"]
    if qq.get("propositions") == ["observed_property"]:
        if "Wi-Fi 6" in text:
            return {"answers": [], "changes": [{"target": "new:1:wifi_standard", "action": "add", "field": "wifi_standard", "op": "eq", "value": "Wi-Fi 6", "unit": "", "hard": True, "quote": "it has to be Wi-Fi 6"}], "conditions": [], "no_preference": False, "conditions_accounted": True}
        return {"answers": [], "changes": [], "conditions": [], "no_preference": True, "conditions_accounted": True}
    ans = True if re.match(r"\s*yes\b", text, re.I) else False if re.match(r"\s*no\b", text, re.I) else None
    return {"answers": [{"id": qq["id"], "answer": ans, "quote": text}] if ans is not None else [], "changes": [], "conditions": [], "no_preference": False, "conditions_accounted": True}

class FakeClock:
    def __init__(self): self.t = 1000.0
    def monotonic(self): return self.t
    def time(self): return 1.7e9 + self.t
    def perf_counter(self): return self.t
    def sleep(self, s): self.t += s
    def __getattr__(self, k): return getattr(_time, k)

def timed_run(agent, per_call, rows):
    clock = FakeClock()
    saved = agent.time
    agent.time = clock
    try:
        q = E.BASE
        w = World(rows, q, max_steps=38, shopper=shopper_factory())
        model = H.Model(w, E.compiled(q, cheapest=False), observe_hook=E.observe, relation_hook=E.relation, reply_hook=reply)
        orig = model.post
        def post(path, *, json_data):
            if path != "/environment/call":
                clock.t += per_call
            return orig(path, json_data=json_data)
        model.post = post
        agent.ProxyClient = lambda **kw: model
        events = []
        agent.run_episode(w.episode(), telemetry=events)
        return w, model
    finally:
        agent.time = saved

print("--- (1) fake clock, seconds per model call")
for per_call in (0, 20, 30):
    for which, agent in AG.items():
        w, m = timed_run(agent, per_call, E.catalog())
        print(f"[{which}] {per_call:>2}s/call -> {w.outcome:10s} steps={len(w.calls)} mc={len(m.requests)} msgs={[x[:70] for x in w.messages]}")

print("--- (2) A2 ranking with bare 'Yes.' approval (correct r03)")
for label, mutate in (("A2 key order wifi,color,ports", lambda rows: rows),
                      ("A2 key order color,ports,wifi", lambda rows: [dict(p, attributes={k: p['attributes'][k] for k in ('input_voltage', 'color', 'ports', 'wifi_standard')}) for p in rows])):
    def b(which, mutate=mutate):
        rows = E.catalog()
        for p in rows:
            if p["id"] == "r03": p["attributes"]["ports"] = 2
        rows = mutate(rows)
        w = World(rows, E.BASE, max_steps=38, shopper=shopper_factory())
        return w, E.compiled(E.BASE, cheapest=False), {"observe_hook": E.observe, "relation_hook": E.relation, "reply_hook": reply}
    run_all(label, b, AG, show_messages=True)
