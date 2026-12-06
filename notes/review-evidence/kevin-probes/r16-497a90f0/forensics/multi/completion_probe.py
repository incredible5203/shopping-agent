"""Can the submitted MULTI complete at all? Synthetic goal = real t-38edeb49f9 goal with the 'cheapest' sentence
removed (stands in for the 21/30 goals without a cheapest objective). Shopper answers optional-preference questions
with the control 'No preference.' (the live shopper never used that wording) or a live phrase."""
import sys, json, copy
import run_multi as R
h = R.h
path, tag = sys.argv[1], sys.argv[2]
m = h.load_agent(path, "multi_cp_" + tag)
base = h.GOALS["t-38edeb49f9"]
h.GOALS["syn-nocheap"] = base.replace("Among those that fit, the cheapest one gets the lead role. ", "")
h.CATALOG["syn-nocheap"] = h.CATALOG["t-38edeb49f9"]
results = []
for variant, req_cart in (("unit", False), ("unit", True), ("neutral", True)):
    for phrase in ("No preference.", "Pick whichever you like, I won't be fussed."):
        c = R.compile_dining(variant)
        if req_cart:
            c["requires_cart"] = True
            for a in c["actions"]:
                if a["role"] == "cart_view":
                    a["cart"] = {"rows": ["lines_lines"], "id": ["chosen_item_id"], "quantity": ["how_many"]}
        c["objective"] = {"mode": "none", "scope": "item", "criteria": [], "quote": ""}
        w = R.HonestWorld("syn-nocheap")
        orig = w.call
        def call(envelope, w=w, orig=orig, phrase=phrase):
            a = envelope["action"]
            if a["name"] == "contact_customer" and "preference" in str(a["args"].get("note_text", "")).lower():
                w.steps += 1
                w.calls.append({"step": w.steps, "name": a["name"], "args": a["args"]})
                return {"observation": {"value": phrase}, "finished": False, "step": w.steps, "replayed": False}
            return orig(envelope)
        w.call = call
        h.ROUTER.world = w
        resp = R.Responder([c]); h.ROUTER.responder = resp
        tel = []
        m.run_episode(h.problem("syn-nocheap", variant), telemetry=tel)
        blocked = [e.get("reason") for e in tel if e.get("event") == "blocked"]
        purposes = {}
        for x in resp.calls: purposes[x["purpose"]] = purposes.get(x["purpose"], 0) + 1
        r = {"requires_cart": req_cart, "variant": variant, "phrase": phrase, "inference_calls": len(resp.calls), "by_purpose": purposes,
             "steps": w.steps, "outcome": w.outcome, "blocked": blocked[-1:], "tools": [(x["name"], x["args"]) for x in w.calls]}
        results.append(r)
        print(variant, "req_cart=%s" % req_cart, "|", phrase[:30].ljust(30), "| calls", len(resp.calls), purposes, "| steps", w.steps, "| outcome", w.outcome, "|", blocked[-1:])
        print("   ", [x["name"] for x in w.calls])
json.dump(results, open(f"/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/multi/completion_{tag}.json", "w"), indent=1, default=str)
