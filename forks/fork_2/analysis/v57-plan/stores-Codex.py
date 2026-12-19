"""Inspect real writes, quantities, receipts, endings and contacts through agent_main."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from hashlib import sha256
import runpy,sys,json

A=Path("forks/fork_2/analysis")
P=A/"v56-plan"
S=runpy.run_path(str(P/"stores-Codex.py"))
C=runpy.run_path(str(Path(__file__).with_name("cross-Codex.py")))
I=S["I"]
H=S["H"]
B=S["S"]
CLOTH=(("p-a914cde","beret","Berets",211,dict(pattern="woven",size="medium")),
       ("p-2c2e0d1","ribbon","Ribbons",71,dict(length="3 ft",material="linen")),
       ("p-777bcce","VX-27","Dress forms",417,dict(range="2-10",finish="black")),
       ("p-08f1367","sewing kit","Sewing kits",338,dict(pieces=7,size="large")))
EXTRA={
    "fragment":("Keep my cart as it is. I will arrange my own payment after work.",False,False),
    "noun":("Please don't touch the basket. I will arrange my own payment.",False,False),
    "gift":("It’s a present. I’ll arrange my own payment. Keep the cart unchanged.",False,False),
    "change_edit":("Keep the basket as it is. Actually, change it and pay now.",True,True),
    "quoted":('The seller said "I will arrange my own payment." You should pay now.',True,True),
    "transport":("I will arrange my own payment for shipping only. Pay the order.",True,True),
    "vague":("I will pay the bill myself later. Do not touch the cart.",False,False),
    "locked":("Do not touch my basket.",False,True),
}


def fresh(root,arm):
    pair=I["X"]["F"]["load"](str(root/"arms"/(arm+".py")))
    ctx=I["play"].__globals__
    save=ctx["ITEMS"],ctx["TERMS"]
    ctx.update(ITEMS=CLOTH,TERMS=dict(C["REQUESTS"],**EXTRA))
    try:
        return {f"{i}/{j}/{m}":I["play"](pair,i,j,m,31)
                for i,j,m in product(I["WORLDS"],ctx["TERMS"],("empty","full","partial"))}
    finally:ctx["ITEMS"],ctx["TERMS"]=save


def run(job):
    root,arm,scope=job
    path=root/"arms"/(arm+".py")
    pin=json.loads((root/"sources.json").read_bytes())["trials"][arm]
    assert sha256(path.read_bytes()).hexdigest()==pin["sha256"]
    if scope in ("sequence","operations"):
        return S["check"](job)
    if scope=="cloth":rows=fresh(root,arm)
    elif scope=="workshop":rows=I["run"](path,pin["sha256"])
    else:rows=B["run"](root,arm,scope)
    if arm=="u56" and scope!="cloth":assert rows==S["reference"](scope)
    return arm,scope,rows


def main(root,arms):
    assert arms[0]=="u56"
    base={}
    reports={}
    jobs=[(root,arm,scope) for scope in ("cloth","workshop","travel","office","garden","cart","operations","sequence")
          for arm in arms if (arm in ("u56","kpn") or
             scope in ("cloth","workshop","travel") or scope=="cart" and arm in ("x","kpx","kp"))]
    with ProcessPoolExecutor(4) as pool:
        for arm,key,rows in pool.map(run,jobs):
            out=reports.setdefault(arm,{})
            if arm=="u56":base[key]=rows
            if key in ("sequence","operations"):
                assert rows==base[key]
                out[key]=rows
                continue
            prev=base[key]
            assert prev.keys()==rows.keys()
            out[key]=dict(B["stats"](prev,rows),sha256=H(rows),
                          changes={k:r for k,r in rows.items() if r!=prev[k] or key=="cloth" and arm=="u56"})
            print(arm,key,out[key]["total"]["correct"],file=sys.stderr,flush=True)
    return reports


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2:]),sort_keys=True))
