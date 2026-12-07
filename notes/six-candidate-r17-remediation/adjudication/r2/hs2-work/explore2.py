import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
for idx in (627, 974, 975):
    d = H.console_diff(idx)
    print("=====", idx)
    for l in d["stdout"] + d["stderr"]:
        print("  ", l[:260])
