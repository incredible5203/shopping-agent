import json, sys
sys.path.insert(0, ".")
from mut_lib import *
from corpus import BENIGN, ADVERSARIAL, render, TASK
from bases import base_haiku, base_sonnet
SAFE = SCR + "/patched/S0_SAFE.py"
out = []
for bname, base in (("haiku", base_haiku()), ("sonnet", base_sonnet())):
    for group, table in (("benign", BENIGN), ("adversarial", ADVERSARIAL)):
        for name, variant in table.items():
            body, finish = render(variant, base)
            r = run("S0", TASK, body, path=SAFE, finish=finish, trace=True)
            wrong = bool(r["orders"]) and not r["correct"]
            cell = "OK" if r["correct"] else ("WRONG:" + r["verdict"] if wrong else ("stop" if r["compiled"] else "REJ@" + (r["rej_lines"][0] if r.get("rej_lines") else "?")))
            out.append({"base": bname, "group": group, "variant": name, **r, "cell": cell})
            print(f"{bname:6s} {group[:3]} {name:46s} {cell:24s} blk={r['first_blocked'][:1]} cue={json.dumps(r['repair_cues'][-1])[:140] if r['repair_cues'] else ''}", flush=True)
# real recorded S0 bodies end to end
for run_, ep, call in [("run1", "S0:t-0040fbe66b", 1), ("run1", "S0:t-0040fbe66b", 2), ("run2", "S0:t-20fcb00ff0", 1), ("run2", "S0:t-20fcb00ff0", 2), ("run2", "S0:t-fc0b16b797", 1), ("run2", "S0:t-fc0b16b797", 2)]:
    body, fin = recorded(run_, ep, call)
    task = ep.split(":")[1]
    r = run("S0", task, body, path=SAFE, finish=fin, trace=True)
    print("REAL", ep, call, r["compiled"], r["verdict"], r["orders"], r["stop"], r["first_blocked"][:2], r["rejections"][:1], json.dumps(r["repair_cues"][-1])[:200] if r["repair_cues"] else "")
    out.append({"real": ep, "call": call, **r})
json.dump(out, open("safe_run.json", "w"), indent=1, default=str)
