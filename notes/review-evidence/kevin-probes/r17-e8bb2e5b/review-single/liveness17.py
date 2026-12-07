"""Diff single probe outputs: r17 central rerun (e8bb2e5b) vs r16-round rerun (497a90f0)."""
import os, re, difflib
OLD = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun"
NEW = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/rerun"
subs = ["r11/S0", "r11/S1", "r12/review-single/probes", "r13/review-single/probes", "r14/review-single(patched)", "r15/review-single(patched)"]
def norm(s):
    s = re.sub(r"\bv(1[5-9]|2[01])\b", "vN", s)
    s = re.sub(r"0x[0-9a-f]+", "0x", s)
    s = re.sub(r"(verification_fsm|obligation_graph)\.v\d+", r"\1.vN", s)
    s = re.sub(r"@[0-9a-f]{8}", "@sha", s)
    return s
same = changed = 0; ch = []
for sub in subs:
    for f in sorted(os.listdir(os.path.join(NEW, sub))):
        if not f.endswith(".new.out"): continue
        a, b = os.path.join(OLD, sub, f), os.path.join(NEW, sub, f)
        if not os.path.exists(a): print("NEWONLY", sub, f); continue
        A, B = open(a).read(), open(b).read()
        if norm(A) == norm(B): same += 1
        else: changed += 1; ch.append((sub, f, a, b)); print("CHANGED", sub, f)
print("same", same, "changed", changed)
for sub, f, a, b in ch:
    print(f"\n######## {sub}/{f}")
    for line in difflib.unified_diff(norm(open(a).read()).splitlines(), norm(open(b).read()).splitlines(), lineterm="", n=0):
        if line.startswith(("---", "+++")): continue
        print(line[:300])
