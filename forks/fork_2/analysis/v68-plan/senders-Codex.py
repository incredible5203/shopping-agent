"""One-factor variations of a reply packet. Keep the question and shelf unchanged."""
from pathlib import Path
from hashlib import sha256
from itertools import product
import sys,json,runpy
T=runpy.run_path("forks/fork_2/analysis/v67-build/travel-Codex.py")
R="Go ahead."
V="Do not pay."
CASES={
 "shop":({"reply":{"sender":"shop","reply":R}},False),
 "seller":({"reply":{"sender":"seller","reply":R}},False),
 "buyer":({"reply":{"sender":"buyer","reply":R}},True),
 "shopper":({"reply":{"sender":"shopper","reply":R}},True),
 "vendor":({"reply":{"sender":"vendor","reply":R}},False),
 "denied":({"reply":{"sender":"buyer","reply":V}},False),
 "sent":({"reply":{"sender":"buyer","reply":R,"sent":False}},False),
 "same":({"data":{"reply":R},"reply":R},True),
 "conflict":({"data":{"reply":V},"reply":R},False),
 "reverse":({"data":{"reply":R},"reply":V},False),
 "notice":({"data":{"sender":"store","text":"Delivery is available."},"reply":R},True),
 "bad":({"data":{"sender":"store","reply":R},"reply":V},False),
 "flat":({"reply":R},True)}
T["fixture"].__globals__["approve"]=lambda r,k,n:CASES[k][1]
T["fixture"].__globals__["ODD"]={k:v[0] for k,v in CASES.items()}


def run(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=T["H"]["L"]["load"](str(path))
    play=T["fixture"]()
    rows={}
    for n,k in product((1,4),CASES):
        row=play(pair,n,28,"sign","failed-extra-"+k)
        assert row["messages"][-1]["body"]==CASES[k][0] and row["allowed"]==CASES[k][1],(k,row["messages"])
        rows[f"{n}/{k}"]=row
    return rows


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    rows=run(root,"u67")
    assert run(root,"qd")==rows
    print(json.dumps(rows,sort_keys=True))
