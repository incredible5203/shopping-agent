"""Tool-path validation regression check: harmless empty/null paths on a no-argument tool (cart_view),
and args omitted, old vs new, both slots, TF6 top-k world, model repeats the same output on repair."""
import sys, copy
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/S0")
import lib
from harness import World, ScriptedModel, tf6_contract, run
A = lib.agents(old=True)
MUT = {
    "baseline": lambda c: None,
    "cart_view paths=[]": lambda c: next(t for t in c["tools"] if t["role"] == "cart_view").update(paths=[]),
    "cart_view paths=null": lambda c: next(t for t in c["tools"] if t["role"] == "cart_view").update(paths=None),
    "cart_view no paths key": lambda c: next(t for t in c["tools"] if t["role"] == "cart_view").pop("paths"),
    "all tools args=null": lambda c: [t.update(args=None) for t in c["tools"]],
    "message tool omitted": lambda c: c.update(tools=[t for t in c["tools"] if t["role"] != "message"]),
}
for slot in ("S0old", "S0", "S1old", "S1"):
    print("=====", slot)
    for label, mutate in MUT.items():
        w = World(); c = tf6_contract(w); mutate(c)
        with lib.MP():
            r = run(w, ScriptedModel(w, c), A[slot])
        ep = [e for e in r.events if e.get("event") == "episode"][-1]
        print(f"  {label:24} {r.outcome:30} steps={r.steps} infer={r.inference} end={ep.get('reason') or ep.get('outcome')} err={ep.get('error_class')}")
