"""Retain each original oracle and compare every subset on the same calls, states and receipts."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
import runpy,sys,json

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v44-plan"
S=runpy.run_path(str(OLD/"strict-Codex.py"))
D,summary=S["D"],S["summary"]
read=lambda p:json.loads(p.read_bytes())


def run(path):
    S["run"].__globals__["data"]=data
    return S["run"](path)


def main(root,pins):
    names="u44 room r c g rc rg cg rcg b".split()
    paths=[root/(k+".py") for k in names]
    for k,path in zip(names,paths):assert sha256(path.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
    out,records,edges={},{},{}
    with ProcessPoolExecutor(4) as pool:
        results=dict(zip(names,pool.map(run,paths)))
    def ref(r):
        h=D(r)[:20]
        assert records.setdefault(h,r)==r
        return h
    base=results["u44"]
    for k,r in results.items():
        out[k]=dict(**summary(r),refs={i:ref(x) for i,x in r.items() if r is base or x!=base[i]})
        if k in ("u44","room"):continue
        for x in k:
            parent=k.replace(x,"") or "room"
            prior=results[parent]
            edges[parent+"+"+x]=dict(gain=[i for i,v in r.items() if prior[i]["errors"] and not v["errors"]],
                lost=[i for i,v in r.items() if not prior[i]["errors"] and v["errors"]],
                added=[i for i,v in r.items() if set(v["errors"])-set(prior[i]["errors"])],
                protected=[i for i,v in r.items() if not prior[i]["errors"] and prior[i]["public"]!=v["public"]])
    return dict(arms=out,edges=edges,records=records,**data)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root,manifest=map(Path,sys.argv[1:3])
    name=sys.argv[3]
    if name=="fresh":
        data=runpy.run_path(str(HERE/"fresh-Codex.py"))["inputs"]()
    else:
        assert name in ("strict","boundaries")
        previous=read(OLD/(name+"-Codex.json"))
        raw=previous if name=="boundaries" else read(HERE.parent/"v43-plan/fresh-Codex.json")
        data={k:raw[k] for k in ("inputs","products")}
    result=main(root,read(manifest))
    if name!="fresh":
        old=previous["arms"]
        assert {**old["u43"]["refs"],**old["ncq"]["refs"]}==result["arms"]["u44"]["refs"]
    print(json.dumps(result,sort_keys=True))
