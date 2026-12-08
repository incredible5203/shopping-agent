"""Every recorded S0/S1 single.request body, alone (repeated on repair), end to end
through frozen bytes and remediation-simulation copies (scratch), honest later tasks."""
import json, sys, collections
sys.path.insert(0, ".")
from mut_lib import *
P = SCR + "/patched/"
COPIES = {"S0": {"frozen": ART["S0"], "R1([]=unbound)": P+"S0_R1.py", "R1n([],null)": P+"S0_R1n.py"},
          "S1": {"frozen": ART["S1"], "O-wrap": P+"S1_Owrap.py", "O-drop": P+"S1_Odrop.py", "P(null/[]/str)": P+"S1_P.py",
                 "O-wrap+P": P+"S1_Owrap_P.py", "O-drop+P": P+"S1_Odrop_P.py"}}
rows = []
for run_ in ["run1", "run2", "run3"]:
    for line in open(f"{RI}/{run_}/calls.jsonl"):
        r = json.loads(line)
        slot, task = r["episode"].split(":")
        if slot not in COPIES or r.get("capped"): continue
        ch = r["response"]["choices"][0]
        rows.append((slot, task, r["call"], r["model"].split("/")[1], ch["message"]["content"], ch["finish_reason"]))
out = []
for slot, task, call, model, body, fin in rows:
    for name, path in COPIES[slot].items():
        res = run(slot, task, body, path=path, finish=fin)
        rec = {"slot": slot, "task": task, "call": call, "model": model, "finish": fin, "copy": name, **res}
        out.append(rec)
        print(f"{slot} {task} c{call} {model:16s} {fin:6s} {name:16s} compiled={res['compiled']!s:5s} rc={res['request_calls']} world={res['n_world']:2d} {res['verdict']:22s} orders={res['orders']} stop={res['stop']['stage']}/{res['stop']['reason']} blk={res['first_blocked'][:2]}", flush=True)
json.dump(out, open("real_bodies.json", "w"), indent=1, default=str)
