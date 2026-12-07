import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
A, B = H.raw_eps("control", 535), H.raw_eps("current", 535)
c = collections.Counter()
for i, e in enumerate(B):
    g, unit, decl, slot, label = H.live16_row(535, i)
    if slot in ("S0", "S1"):
        c[(g, unit or "EMPTY", decl, slot, H.outcome(A[i])[:12], H.outcome(e)[:12])] += 1
for k, v in sorted(c.items()): print(v, k)
