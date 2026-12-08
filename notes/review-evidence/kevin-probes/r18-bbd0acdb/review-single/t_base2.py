import json, sys
sys.path.insert(0, ".")
from mut_lib import *
H, _ = recorded("run1", "S0:t-0040fbe66b", 1)
h = strip_paths(json.loads(H))
world = L.LiveWorld("t-0040fbe66b", search="complete")
resp = make_responder(world, h)
res = L.run_engine(L.load_engine("S0", path=ART["S0"]), world, resp)
for e in res.events:
    if e.get("event") not in {"inference", "context_budget", "compiled"}:
        print({k: (str(v)[:200]) for k, v in e.items() if k not in {"family"}})
for c, o in zip(world.calls, world.observations):
    print("CALL", c, "->", str(o)[:300])
