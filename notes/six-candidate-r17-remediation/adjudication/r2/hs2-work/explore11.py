import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
for idx in (56, 57, 37, 535, 616):
    per = H.HANDLER[idx](idx)
    c = collections.Counter((p["verdict"], p["reason"].split(" [")[0][:150]) for p in per)
    print("=====", idx)
    for k, v in c.most_common(): print("  ", v, k)
