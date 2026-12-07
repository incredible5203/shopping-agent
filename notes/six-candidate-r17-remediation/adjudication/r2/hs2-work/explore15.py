import sys, json, collections, difflib
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
for idx in (474, 446):
    d = H.console_diff(idx)
    for l in d["stdout"]:
        print(idx, H.norm(l)[:2000])
        print()
