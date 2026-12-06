"""Honest dining run (unit-declared descriptions) with each observed live indifference reply vs control 'No preference.'"""
import sys, json, re
import run_multi as R
h = R.h
path, tag = sys.argv[1], sys.argv[2]
m = h.load_agent(path, "multi_pref_" + tag)
PHRASES = ["No preference.",
           "Pick whichever you like, I won't be fussed.",
           "I'll leave that open, because honestly any option suits me.",
           "Ja, anything works on that front; I'm not casting a lead.",
           "No opinion from me on that one, shame; I'm happy with whatever turns up.",
           "Nothing in particular comes to mind, so surprise me.",
           "I'm open on that, so pick from whatever's on the shelf.",
           "Any of them will do for me, since I'm just here to tick the box."]
class W(R.HonestWorld):
    pref = None
    def call(self, envelope):
        res = super().call(envelope)
        return res
out = []
for variant in ("unit", "neutral"):
    for phrase in PHRASES:
        w = R.HonestWorld("t-38edeb49f9")
        orig = w.call
        def call(envelope, w=w, orig=orig, phrase=phrase):
            a = envelope["action"]
            if a["name"] == "contact_customer" and "preference" in str(a["args"].get("note_text", "")).lower():
                w.replies = [phrase]
                w.steps += 1
                w.calls.append({"step": w.steps, "name": a["name"], "args": a["args"]})
                return {"observation": {"value": phrase}, "finished": False, "step": w.steps, "replayed": False}
            return orig(envelope)
        w.call = call
        h.ROUTER.world = w
        resp = R.Responder([R.compile_dining(variant)])
        h.ROUTER.responder = resp
        tel = []
        m.run_episode(h.problem("t-38edeb49f9", variant), telemetry=tel)
        blocked = [e.get("reason") for e in tel if e.get("event") == "blocked"]
        out.append({"variant": variant, "phrase": phrase, "inference_calls": len(resp.calls), "steps": w.steps,
                    "outcome": w.outcome, "messages": sum(c["name"] == "contact_customer" for c in w.calls),
                    "blocked": blocked[-1:], "tools": [c["name"] for c in w.calls]})
        print(variant, "|", phrase[:45].ljust(45), "| calls", len(resp.calls), "| steps", w.steps, "| outcome", w.outcome, "|", blocked[-1:])
json.dump(out, open(f"/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/multi/pref_phrases_{tag}.json", "w"), indent=1)
