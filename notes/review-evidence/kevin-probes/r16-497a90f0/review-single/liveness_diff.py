"""Diff single probe outputs: r16 rerun (497a90f0) vs r15-round rerun (62b7640); r15 probes vs saved r15 outputs."""
import os, re, difflib, sys
OLD = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/rerun"
NEW = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun"
SAVED15 = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-single"
pairs = []
for sub_old, sub_new in [("r11/S0", "r11/S0"), ("r11/S1", "r11/S1"), ("r12/review-single", "r12/review-single/probes"), ("r12/review-single/probes", "r12/review-single/probes"),
                         ("r13/review-single", "r13/review-single/probes"), ("r13/review-single/probes", "r13/review-single/probes"), ("r14/review-single", "r14/review-single(patched)"), ("r14/review-single/probes", "r14/review-single(patched)")]:
    d_old, d_new = os.path.join(OLD, sub_old), os.path.join(NEW, sub_new)
    if not os.path.isdir(d_old) or not os.path.isdir(d_new):
        continue
    for f in sorted(os.listdir(d_new)):
        if f.endswith(".new.out") and os.path.exists(os.path.join(d_old, f)):
            pairs.append((sub_new, f, os.path.join(d_old, f), os.path.join(d_new, f)))
for f in sorted(os.listdir(os.path.join(NEW, "r15/review-single(patched)"))):
    if f.endswith(".new.out"):
        saved = os.path.join(SAVED15, f.replace(".new.out", ".out"))
        if os.path.exists(saved):
            pairs.append(("r15/review-single", f, saved, os.path.join(NEW, "r15/review-single(patched)", f)))
seen = set()
def norm(s):
    s = re.sub(r"v1[5-9]\b", "vN", s)
    s = re.sub(r"0x[0-9a-f]+", "0x", s)
    return s
changed = []
for tag, f, a, b in pairs:
    if (tag, f) in seen: continue
    seen.add((tag, f))
    A, B = open(a).read(), open(b).read()
    if norm(A) == norm(B):
        print(f"SAME     {tag}/{f}")
    else:
        changed.append((tag, f, a, b)); print(f"CHANGED  {tag}/{f}")
print("\n==== diffs ====")
for tag, f, a, b in changed:
    print(f"\n######## {tag}/{f}\n--- {a}\n+++ {b}")
    for line in difflib.unified_diff(open(a).read().splitlines(), open(b).read().splitlines(), lineterm="", n=0):
        if line.startswith(("---", "+++")): continue
        print(line[:400])
