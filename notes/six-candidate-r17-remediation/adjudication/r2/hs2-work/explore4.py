import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r2")
import adjudicate_hist_single as H
idx = int(sys.argv[1]); i = int(sys.argv[2])
b = H.raw_eps("current", idx)[i]; a = H.raw_eps("control", idx)[i]
print(b.keys())
print(H.ident(a), H.ident(b), H.outcome(a), H.outcome(b), H.steps(a), H.steps(b))
for k in b:
    if k in ("env_sequence", "events", "dialogue"): continue
    print(k, json.dumps(b[k], default=str)[:600])
ev = b.get("events") or []
print("n events", len(ev))
c = collections.Counter(e.get("event") for e in ev)
print(c)
for e in ev:
    s = json.dumps(e)
    if any(x in s for x in ("scope", "global", "coverage", "blocked", "episode", "objective")):
        print("  ", s[:400])
