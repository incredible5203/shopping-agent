import sys, json
import run_multi as R
h = R.h
m = h.load_agent(sys.argv[1], "multi_sz")
h.GOALS["syn-nocheap"] = h.GOALS["t-38edeb49f9"].replace("Among those that fit, the cheapest one gets the lead role. ", "")
h.CATALOG["syn-nocheap"] = h.CATALOG["t-38edeb49f9"]
c = R.compile_dining("unit"); c["objective"] = {"mode": "none", "scope": "item", "criteria": [], "quote": ""}; c["requires_cart"] = True
w = R.HonestWorld("syn-nocheap"); orig = w.call
def call(envelope):
    a = envelope["action"]
    if a["name"] == "contact_customer" and "preference" in str(a["args"].get("note_text", "")).lower():
        w.steps += 1; w.calls.append({"step": w.steps, "name": a["name"], "args": a["args"]})
        return {"observation": {"value": "No preference."}, "finished": False, "step": w.steps, "replayed": False}
    return orig(envelope)
w.call = call
h.ROUTER.world = w; h.ROUTER.responder = R.Responder([c]); h.ROUTER.inference = []
m.run_episode(h.problem("syn-nocheap", "unit"), telemetry=[])
rows = [{"model": x["model"], "system": x["system_head"][:30], "request_chars": x["chars_in"]} for x in h.ROUTER.inference]
for r in rows: print(r)
print("outcome", w.outcome, "steps", w.steps)
json.dump(rows, open("/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/multi/completion_request_sizes.json", "w"), indent=1)
