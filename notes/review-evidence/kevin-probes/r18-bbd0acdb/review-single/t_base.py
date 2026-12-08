import json, time, sys
sys.path.insert(0, ".")
from mut_lib import *
H, _ = recorded("run1", "S0:t-0040fbe66b", 1)
h = json.loads(H)
for label, body in [("raw", H), ("omit_empty", strip_paths(h))]:
    t = time.time()
    r = run("S0", "t-0040fbe66b", body)
    print(label, round(time.time()-t, 1), json.dumps(r)[:900])
