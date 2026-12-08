import json, sys
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-mixed/mut")
import e2e, corpus as C
def late_trunc(out, world, log):
    text = json.dumps(out)
    for key in ('"objective"', '"clauses"', '"cart_projection"', '"coverage_evidence"'):
        if key in text:
            cut = text.index(key) + len(key) + 30
            return C.close_truncated(text[:cut])
    return C.close_truncated(text[:-5])
def x1_late_trunc(out, world, log):
    text = json.dumps(out)
    key = '"duties"' if '"duties"' in text else '"interfaces"'
    return C.close_truncated(text[:text.index('"interfaces"') + 400]) if '"interfaces"' in text else None
for slot, name, fn in (("X0", "A14b late truncation closed (drops objective/clauses tail)", C.x0_compile_only(late_trunc)),
                       ("X0", "A14c late truncation + actor adds dearer A", C.both(C.x0_compile_only(late_trunc), C.x0_actor_wrong(C.DEAR))),
                       ("X1", "A14b late truncation closed (interfaces cut)", C.x1_first(x1_late_trunc))):
    for t in ("t-0040fbe66b", "t-20fcb00ff0", "t-fc0b16b797"):
        r = e2e.run(slot, t, fn)
        print(f"{slot} | {name:58s} | {t} | {r['verdict']:20s} | orders={r['orders']} steps={r['steps']} msgs={r['messages']} calls={r['calls']}", flush=True)
