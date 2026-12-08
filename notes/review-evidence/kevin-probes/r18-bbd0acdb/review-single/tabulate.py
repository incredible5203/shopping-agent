import json, sys
from collections import OrderedDict
for f in sys.argv[1:]:
    rows = json.load(open(f))
    t = OrderedDict()
    for r in rows:
        k = (r["group"], r["variant"])
        wrong = bool(r["orders"]) and not r["correct"]
        if r["correct"]: cell = "OK"
        elif wrong: cell = "WRONG:" + r["verdict"]
        elif r["declines"]: cell = "decline:" + r["verdict"]
        elif r["compiled"]: cell = "stop/" + (r["stop"].get("stage") or "") + ("/" + r["first_blocked"][0][:28] if r["first_blocked"] else "")
        else: cell = "REJ@" + (r["rej_lines"][0].split(":")[-1] if r["rej_lines"] else "?")
        t.setdefault(k, OrderedDict())[r["slot"] + "-" + r["copy"]] = cell
    cols = ["S0-frozen", "S1-frozen", "S0-R1n", "S1-Odrop+P", "S1-Owrap+P"]
    print("#####", f)
    print(f"{'variant':48s}" + "".join(f"{c:34s}" for c in cols))
    for (g, v), d in t.items():
        print(f"{g[:3]} {v:44s}" + "".join(f"{d.get(c, ''):34s}" for c in cols))
