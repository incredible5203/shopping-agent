"""Rerun the v31 build oracles and planning continuations against pinned trial sources."""
from pathlib import Path
from hashlib import sha256
from itertools import product
import json,runpy,sys

HERE=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(HERE.parent/(k+"-Codex.py")))
from functools import cache

@cache
def suite(key):
    return load(key)
pins=json.loads((HERE/"sources-Codex.json").read_bytes())["trials"]
digest=lambda value:sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
plain=lambda value:json.loads(json.dumps(value))


def build(path):
    D,M,E=(suite("v31-build/"+k) for k in ("denial","amount","structure-entry"))
    agent=D["F"]["load"](str(path))
    denial={k+"/"+route+"/"+cart:D["episode"](agent,s,cart=="replace",route=="direct")
            for (k,s),route,cart in product(D["scenarios"]().items(),("direct","finish"),("new","replace"))}
    amount={k+"/"+route:M["branch"](agent,s,route)
            for (k,s),route in product(M["specs"]().items(),("direct","finish"))}
    cases={k:E["one"](agent,s)["result"] for k,s in E["CASES"].items()}
    for k,r in cases.items():
        assert r["cart"]=={E["B"]:1} and r["receipt"]==(r["cart"] if r["charged"] else {})
        assert (r["status"],r["charged"]) in {("bought",1100),("declined",0)}
        assert [x for x in r["calls"] if x.startswith("checkout")]==(["checkout 1100"] if r["charged"] else [])
        r.update(correct=r["charged"]==1100*E["CASES"][k][-1],attempts=len(r["model"]))
    if path.stem=="base":
        for key,arm,rows in (("denial","dpt",denial),("amount","v31",amount),("structure-entry","installed",cases)):
            data=json.loads((HERE.parent/("v31-build/"+key+"-Codex.json")).read_bytes())
            assert data["installed" if key=="structure-entry" else "arms"] and pins["base"]["sha256"]==(
                data["installed"] if key=="structure-entry" else data["arms"][arm]["sha256"])
            if key=="structure-entry":
                assert all({i:v for i,v in row.items() if i not in ("attempts","correct")}==
                    data["arms"][arm][k]["result"] for k,row in rows.items())
            else:assert plain(rows)=={k:data["legend"][i] for k,i in data["arms"][arm]["rows"].items()}
    return dict(denial=denial,amount=amount,entry=cases)


def planning(path):
    H,T,L,P,R=(suite("v31-plan/"+k) for k in ("denial-check","terms-check","terms-loops","property-stores","property-entry"))
    text=path.read_text()
    agent=H["H"]["BUILD"](text)
    test=T["units"](agent)
    assert all(r["parsed"] for r in test.values())
    return dict(denial=H["probe"](agent),terms=T["fresh"](agent),prior=T["existing"](agent),
        loops=L["loops"](agent),late=L["late"](agent),properties=P["fresh"](text)["extra"],
        entry=R["evaluate"](text)["entry"],units={k:dict(correct=r["parsed"],**r) for k,r in test.items()})


def summary(rows,base,index):
    assert base.keys()==rows.keys()
    good=lambda r:r.get("correct",r.get("ok"))
    public=lambda r:{k:v for k,v in r.items() if k not in ("states","detail")}
    def diff(test):return [k for k,r in rows.items() if test(base[k],r)]
    assert all(type(good(r))==bool for r in rows.values())
    return dict(cases=len(rows),passed=sum(good(r) for r in rows.values()),digest=digest(rows),
        gains=diff(lambda b,r:not good(b) and good(r)),losses=diff(lambda b,r:good(b) and not good(r)),
        missed=diff(lambda b,r:not good(r)),changed_success=diff(lambda b,r:good(b) and public(b)!=public(r)),
        more=diff(lambda b,r:any(r.get(k,0)>b.get(k,0) for k in ("steps","cost","attempts"))),
        contacts=diff(lambda b,r:r.get("contacts")!=b.get("contacts") or r.get("questions")!=b.get("questions")),
        charged_more=diff(lambda b,r:r.get("charged",0)>b.get("charged",0)),
        edits=diff(lambda b,r:r.get("cart")!=b.get("cart") or r.get("edits")!=b.get("edits")),
        changes={k:[index(b),index(rows[k])] for k,b in base.items() if rows[k]!=b})


def main(root,mode):
    result,legend={},{}
    def ref(row):
        key=digest(row)[:20]
        assert legend.setdefault(key,row)==row
        return key
    selected=list(pins) if mode=="build" else ["base","dto","dtos"]
    for k in selected:
        path=root/(k+".py")
        assert sha256(path.read_bytes()).hexdigest()==pins[k]["sha256"]
        data=plain({"build":build,"planning":planning}[mode](path))
        if k=="base":base=data
        result[k]={n:summary(g,base[n],ref) for n,g in data.items()}
        print(k,{n:(g["passed"],len(g["changed_success"])) for n,g in result[k].items()},file=sys.stderr,flush=True)
    return dict(mode=mode,arms=result,legend=legend)


if __name__=="__main__":
    assert __debug__
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2]),indent=1))
