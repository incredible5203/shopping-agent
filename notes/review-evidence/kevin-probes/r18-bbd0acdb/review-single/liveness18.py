"""Diff single probe outputs: r18 central rerun (frozen bbd0acdb4) vs r17 central rerun (e8bb2e5b)."""
import os, re, difflib
OLD = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/rerun"
NEW = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/rerun"
subs = ["r11/S0", "r11/S1", "r12/review-single/probes", "r13/review-single/probes", "r14/review-single(patched)", "r15/review-single(patched)"]
def norm(s):
    s = re.sub(r"\bv(1[5-9]|2[0-4])\b", "vN", s)
    s = re.sub(r"0x[0-9a-f]+", "0x", s)
    s = re.sub(r"(verification_fsm|obligation_graph)\.v\d+", r"\1.vN", s)
    s = re.sub(r"@[0-9a-f]{8}", "@sha", s)
    return s
same = changed = 0; ch = []
for sub in subs:
    if not os.path.isdir(os.path.join(NEW, sub)): print("MISSING", sub); continue
    for f in sorted(os.listdir(os.path.join(NEW, sub))):
        if not f.endswith(".new.out"): continue
        a, b = os.path.join(OLD, sub, f), os.path.join(NEW, sub, f)
        if not os.path.exists(a): print("NEWONLY", sub, f); continue
        A, B = open(a).read(), open(b).read()
        if f == "p_envelope2.new.out" and not B.strip():
            B = open("/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-single/p_envelope2.rerun.out").read()
        if norm(A) == norm(B): same += 1
        else: changed += 1; ch.append((sub, f, A, B)); print("CHANGED", sub, f)
print("same", same, "changed", changed)
for sub, f, A, B in ch:
    print(f"\n######## {sub}/{f}")
    for line in difflib.unified_diff(norm(A).splitlines(), norm(B).splitlines(), lineterm="", n=0):
        if line.startswith(("---", "+++")): continue
        print(line[:300])
