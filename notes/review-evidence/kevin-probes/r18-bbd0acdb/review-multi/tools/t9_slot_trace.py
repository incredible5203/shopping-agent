import sys, json, copy, threading
sys.argv = [sys.argv[0], "frozen"]
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools")
import e2e as E, t6_mutations as M
import r16_live_worlds as L
from test_six_candidate_r16_multi_live_acceptance import honest_contract, honest_interpret
for slot in ("M0", "M1"):
    w = L.LiveWorld(M.T["router"], search="complete")
    c = honest_contract(w, slot)
    for a in c["actions"]:
        if a["role"] == "detail": a["slots"]["sku"] = []
    module = L.load_engine(slot, path=M.P[slot]); target = M.P[slot]
    found = []
    def local(frame, event, arg):
        if event == "exception" and frame.f_code.co_filename == target:
            exc = arg[1]
            if type(exc).__name__ not in ("StopIteration", "GeneratorExit"):
                found.append((frame.f_code.co_name, frame.f_lineno, f"{type(exc).__name__}: {str(exc)[:160]}"))
        return local
    def glob(frame, event, arg):
        return local if frame.f_code.co_filename == target else None
    def responder(payload, proxy):
        system = payload["messages"][0]["content"]
        if system.startswith("Extract a shopping constraint-table"): return copy.deepcopy(c)
        ctx = json.loads(payload["messages"][-1]["content"])
        if system.startswith("Interpret an actually opened listing"): return E.smart_relate(w, ctx)
        return honest_interpret(w, ctx, slot)
    sys.settrace(glob); threading.settrace(glob)
    try:
        res = L.run_engine(module, w, responder, watchdog=120)
    finally:
        sys.settrace(None); threading.settrace(None)
    seen = []
    for f in found:
        if f[2] not in [s[2] for s in seen]: seen.append(f)
    print("==", slot, [x.get("name") for x in w.calls])
    for s in seen[:12]: print("  ", s)
    print("  events:", [ {k: e.get(k) for k in ('event','stage','reason','reason_code','detail') if e.get(k)} for e in res.events if e.get('event') in ('blocked','episode','stop','dispatch_blocked')][-3:])
