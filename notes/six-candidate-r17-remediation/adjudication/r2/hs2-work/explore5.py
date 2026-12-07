import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
idx = int(sys.argv[1]); i = int(sys.argv[2])
ce = [e for e in H.REC[idx]["comparison"]["episodes"] if e["index"] == i][0]
print(json.dumps(ce, default=str)[:4000])
