import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
ms = H.marker_scan()
print(len(ms))
c = collections.Counter((m["inv"], (m["explanation"] or "UNEXPLAINED")[:70]) for m in ms)
for k, v in sorted(c.items()): print(v, k)
for m in ms:
    if m["explanation"] is None:
        print("UNEXPL", m["inv"], m["line"], m["in_control"], m["text"][:200])
