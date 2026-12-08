import json, sys, copy
sys.path.insert(0, ".")
from mut_lib import *
w = L.LiveWorld("t-0040fbe66b", search="complete")
team = single_responder(w)
payload = {"messages": [{"role": "system", "content": "single.request"}, {"role": "user", "content": json.dumps({"query": w.query, "tools": []})}]}
T = team(payload, None)
print(json.dumps(T)[:3000])
for slot in ["S0", "S1"]:
    r = run(slot, "t-0040fbe66b", T)
    print(slot, "team", r["verdict"], r["orders"], r["stop"], r["n_world"], r["world_calls"])
H, _ = recorded("run1", "S0:t-0040fbe66b", 1)
N = strip_paths(json.loads(H))
# graft: team contract but Haiku's items
b = copy.deepcopy(T); b["items"] = N["items"]; b["items"][0]["constraints"][0].update(value="5V", unit="")
r = run("S0", "t-0040fbe66b", b); print("team+haikuItems", r["verdict"], r["stop"], r["n_world"])
b = copy.deepcopy(T); b["objective"] = N["objective"]
r = run("S0", "t-0040fbe66b", b); print("team+haikuObjective", r["verdict"], r["stop"], r["n_world"])
b = copy.deepcopy(T); b.pop("clauses")
r = run("S0", "t-0040fbe66b", b); print("team-clauses", r["verdict"], r["stop"], r["n_world"])
b = copy.deepcopy(T); b["procedures"] = []
r = run("S0", "t-0040fbe66b", b); print("team-procedures", r["verdict"], r["stop"], r["n_world"])
b = copy.deepcopy(T); b["searches"] = N["searches"]
r = run("S0", "t-0040fbe66b", b); print("team+haikuSearches", r["verdict"], r["stop"], r["n_world"])
