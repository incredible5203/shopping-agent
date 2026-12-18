"""Distinguish a pay-only grant from edit, ceiling waiver, or full renewal."""
from pathlib import Path
from copy import deepcopy
import runpy,sys,json

HERE=Path(__file__).resolve().parent
P=HERE.parent/"v36-residual"
D=runpy.run_path(str(P/"separation-Codex.py"))
H=D["H"]


def fresh():
    out={}
    def add(name,want,q,a="I approve.",mode="empty",cap=1313):
        out[name]=dict(mode=mode,request=f"Buy one flask. Leave the cart alone. Do not pay. Do not check out if the total exceeds {cap} US cents.",
                       question=q,answer=a,want=want)
    more="Any final instructions?"
    joint="Can I add the flask to the cart and place the order?"
    only="May I pay for the current item without changing the cart?"
    add("edit without purchase","prepare","May I add the flask to the cart without paying?")
    add("prepare only","prepare","Can I prepare your cart without paying?")
    add("both","pay",joint)
    add("both over","prepare",joint,cap=1312)
    add("all","pay","May I lift the price ceiling, add the flask and check out?",cap=1312)
    add("wrong item","block","May I add the bowl to the cart and check out?")
    add("empty pay only","block",only)
    add("waiver only","block","May I lift the checkout limit?",cap=1312)
    add("held","pay",only,mode="locked")
    add("held over","keep",only,mode="locked",cap=1312)
    add("failed","block",joint,dict(reply="Yes.",delivered=False))
    add("held failed","keep",only,dict(reply="Yes.",sent=False),mode="locked")
    add("unrelated","block","Should the ribbon be navy?")
    add("edit instruction","prepare",more,"You may edit my cart. Do not pay.")
    add("explicit permission","pay",more,"You may edit my cart and pay now.")
    add("explicit withdrawal","pay",more,"I waive my checkout condition. You may edit my cart and pay now.",cap=1312)
    add("direct change","pay",more,"Please add the flask to the basket and place the order.")
    add("reversed","pay","May I check out after I add the flask to your cart?")
    add("pay only in words","pay",more,"Please pay for the current item now. Leave the cart alone.",mode="locked")
    add("not a waiver","block","Should I print the words ‘pay now’ on the flask?")
    add("renew after permission","pay","May I update the cart and check out?")
    add("joint negation","prepare","May I add the flask to your basket but leave it unpaid?")
    return out


def run(paths):
    assert paths[0].name=="u37.py"
    assert paths[0].read_bytes()==(HERE.parents[1]/"agent_v37.py").read_bytes()
    groups=dict(original=H["cases"](),reworded=D["contrasts"](),fresh=fresh())
    result={}
    for path in paths:
        agent=H["F"]["load"](str(path))
        series={g:{k+"/"+r:H["exercise"](agent,s,r) for k,s in tests.items() for r in ("direct","finish")}
                for g,tests in groups.items()}
        if not result:base=deepcopy(series)
        out=result[path.stem]={}
        for g,rows in series.items():
            first=base[g]
            def match(fn):return [k for k,x in rows.items() if fn(first[k],x)]
            out[g]=dict(cases=len(rows),clean=sum(not x["errors"] for x in rows.values()),
                orders=sum(bool(x["public"]["receipt"]) and not x["errors"] for x in rows.values()),
                charges=match(lambda a,b:"unauthorized charge" in b["errors"]),
                edits=match(lambda a,b:"unauthorized edit" in b["errors"]),
                missed=match(lambda a,b:"missed order" in b["errors"]),
                lost=match(lambda a,b:not a["errors"] and b["errors"]),
                new=match(lambda a,b:set(b["errors"])-set(a["errors"])),
                protected=match(lambda a,b:not a["errors"] and a["public"]!=b["public"]),
                fixed=match(lambda a,b:a["errors"] and not b["errors"]),
                residual={k:x["errors"] for k,x in rows.items() if x["errors"]},
                rows={k:x for k,x in rows.items() if path==paths[0] or x!=first[k]})
        print(path.stem,[(s["clean"],len(s["charges"]),len(s["edits"]),len(s["lost"])) for s in out.values()],file=sys.stderr)
    return dict(groups=groups,arms=result)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(list(map(Path,sys.argv[1:]))),indent=1))
