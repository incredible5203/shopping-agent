import sys, json, collections, time
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
t = time.time()
print(json.dumps(H.unchanged_extras(), indent=0)[:3000])
print(json.dumps(H.loop_scan()))
print(H.probe7_check())
print(time.time() - t)
