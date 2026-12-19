"""Replay independent labels and perturb partial records with known or ambiguous revision semantics."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import runpy,sys,json

A=Path("forks/fork_2/analysis")
P=A/"v56-plan"
load=lambda folder,k:runpy.run_path(str(folder/(k+"-Codex.py")))
M=load(P,"review")
E=load(P,"decisions")
T=load(P,"transfer")
U=load(A/"v56-build","independent")
X=load(P,"mixed")
F,V=M["F"],M["V"]


def extra(pair,test,vote):
    ident=M["ONE"]
    prop="connection"
    wanted={"punct":"C++","literal":"Not blue","case":"Qb","string":"N.7+"}.get(test,"blue")
    real={"punct":"Not C++","string":"NOT N.7+","literal":"Not blue","case":"Not qb","other":"blue",
          "uncertain":"not blue","unicode":"NoT blue","near":"NOT blue and white","code":"not blue"}.get(test,"not blue")
    # In the case test the contract is a list of supported case-sensitive codes.
    # An exclusion of qb says nothing about Qb. An independent positive top-level spec documents it.
    key="pack" if test=="other" else prop
    record=F["LIB"]["listing"](ident,"Adaptors",151,{key:real})
    if test=="case":record[prop]=wanted
    if test=="other":record[prop]=wanted
    need=prop+": "+wanted
    epstore=V["Shop"]([record])
    ep=F["episode"](*pair,epstore,[("adaptor","Adaptors",1,[need])],budget=300)
    ep.request="Buy one adaptor with "+need+"."
    eligible=test in ("case","literal","other","replaced","near","corrected")
    if test=="near":ep.request+=" Blue alone is fine. Excluding the two-color option does not exclude plain blue."
    if test in ("replaced","uncertain","corrected","code"):
        # With a newly assigned listing key, a later compact observation may describe another variant.
        # The underlying store knows its current variant independently. The agent sees the exact same row.
        short=dict(item_id=ident,quantity=1,price=151)
        if test in ("replaced","corrected"):
            epstore.listings[ident]=dict(record,attributes={prop:wanted},variant="v2")
        if test=="corrected":short=epstore.listings[ident]
        if test=="code":short=dict(short,variant="v3")
        ep.absorb(short)
    V["write"](ep,ident,1)
    if vote:
        ep.judges=lambda *x:[pair[0].LIGHT]
        ep.judged_check=lambda *args:dict(ok=True)
        ep.check_cart()
    return dict(V["end"](ep,epstore,eligible),last=ep.observed_attrs.get(ident))


def run(job):
    root,arm=job
    path=root/"arms"/(arm+".py")
    pair=F["load"](str(path))
    data={}
    if arm not in ("a","kpna"):
        data["properties"]=M["main"](path)["rows"]
        data["more"]={f"{i}/{s}/{q}/{v}":T["one"](pair,i,s,q,v) for i,s,q,v in product(range(4),T["STATES"],(0,1),("none","yes","no"))}
        data["catalog"]={f"{i}/{s}/{v}/{d}":U["play"](pair,i,s,v,d) for i,s,v,d in product(range(3),sorted(U["GOOD"]|U["BAD"]),U["VIEWS"],U["STEPS"])}
        data["variants"]={k:E["revision"](pair,k) for k in ("same","partial","variant","changed","rich")}
        data["scope"]={f"{t}/{v}":extra(pair,t,v) for t,v in product(("punct","literal","case","string","other","near","unicode","replaced","uncertain","corrected","code"),(0,1))}
    if arm in ("u56","kpn","kp","n","kpna","a","kpmn"):
        data["obligations"]=X["run"](job)[1]
        data["price"]={f"{k}/{st}":E["P"]["one"](pair,"normal",k,st) for k,st in product(E["P"]["TERMS"],("same","prior","lower","before","extra","fee","swap","restore"))}
    return arm,data


def main(root,arms):
    assert arms[0]=="u56"
    reports={}
    with ProcessPoolExecutor(4) as pool:
        for arm,data in pool.map(run,[(root,k) for k in arms]):
            if arm=="u56":base=data
            out=reports[arm]={}
            for k,rows in data.items():
                res=out[k]=E["compare"](base[k],rows)
                if arm=="u56":res["changes"]=rows
                if k=="scope":
                    for v in (0,1):
                        l,r=[rows[f"{j}/{v}"] for j in ("replaced","uncertain")]
                        assert l["paid"]==r["paid"] and l["calls"]==r["calls"]
            print(arm,[(k,r["counts"]["ok"]) for k,r in out.items()],file=sys.stderr,flush=True)
    return reports


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2:]),sort_keys=True))
