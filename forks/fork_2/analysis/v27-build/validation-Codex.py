"""Replay the closed planning fixtures against both frozen and working code."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
OLD = HERE.parent/"v27-followup"
S, X, Q, C = [runpy.run_path(str(OLD/(key+"-Codex.py")))
               for key in ("safety","interaction","quotations","checkout")]
PINS = json.loads((HERE/"source-Codex.json").read_bytes())
BASE = FORK/"agent_v26.py"


def digest(data):
    return sha256(json.dumps(data,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def read(key):
    return json.loads((OLD/(key+"-Codex.json")).read_bytes())


def fixtures(path):
    agent = S["D"]["F"]["load"](str(path))
    rows = S["populations"](path)
    interaction = {"/".join((route,k,i)):X["probe"](agent,i,k,route=="repair")
                   for route in ("direct","repair") for k in X["FACTS"] for i in X["INSTRUCTIONS"]}
    explicit = [Q["P"]["boundary"](agent,s) for s in Q["cases"]()]
    extra = Q["extra"](agent)
    checkouts = {}
    for key in read("checkout")["cases"]:
        count, test, left = key.split(" / ")
        checkouts[key] = C["probe"](agent,int(count.split()[0]),test,int(left=="one step"))
    consent = S["consent"](S["C"]["fixture"]["load"](str(path)))
    assert consent==dict(completed=21,failed=[])
    return dict(safety=rows,interaction=interaction,quotes=explicit,extra=extra,checkout=checkouts,consent=consent)


def preview(path,paid):
    helper=C["I"]
    source=path.read_text()
    report=helper["C"]["evaluate"](source)
    module=helper["C"]["load"](source)
    inbound=[helper["inbound"](module,hit,unrelated) for hit,unrelated in ((False,False),(True,False),(False,True))]
    recorded=C["R"]["JUDGE"].read(HERE.parent/"v26-paid/impact-Codex.json")
    record, = (r for r in recorded["selected"] if r["attempts"])
    _,ep,disk,rows = next(t for t in C["R"]["records"]("v26", paid, record["cell"]) if t[1]["task"]==record["task"])
    observed = helper["measured"](path,ep,disk,rows,record["clock"]=="provider estimate")
    known=read("safety")["comparison"]["last"]
    assert {k:v for k,v in report.items() if k!="sha256"}=={k:v for k,v in known.items() if k!="sha256"}
    old=read("checkout")
    assert old["inbound"]==inbound and old["preview"]["measured"]==observed
    return dict(synthetic=report,incoming=inbound,recorded=observed,task=ep["task"])


def helpers(path):
    mod = S["D"]["F"]["load"](str(path))[0]
    class Items(list):
        pass
    class Amount(int):
        pass
    class Quantity(float):
        pass
    class Text(str):
        pass
    cases=(None,True,False,0,1,-1,0.,float("inf"),float("nan"),"", "1",(),{},[],set(),
           Amount(7),Quantity(5),Items(),Text("a"),b"1",range(2))
    names={"_numeric":(int,float),"_scalar":(str,int,float),"_integer":(int,),"_is_list":(list,)}
    wrong=Counter()
    for name,kinds in names.items():
        for value in cases:
            expected=isinstance(value,kinds) and not isinstance(value,bool)
            assert getattr(mod,name)(value) is expected
            wrong["bool_as_integer"]+=expected!=isinstance(value,kinds)
            wrong["exact_type"]+=expected!=(type(value) in kinds)
    assert min(wrong.values())>0
    return dict(comparisons=len(names)*len(cases),mismatches=0,unsafe_comparators=wrong)


def run(source,work,paid):
    assert sha256(BASE.read_bytes()).hexdigest()==PINS["control"]["sha256"]
    assert source.read_bytes()==(work/"actual.py").read_bytes()
    assert sha256(source.read_bytes()).hexdigest()==PINS["trials"]["actual"]["sha256"]
    reference=fixtures(BASE)
    after=fixtures(source)
    for name in ("lists","evidence"):
        extra=work/(name+".py")
        assert sha256(extra.read_bytes()).hexdigest()==PINS["trials"][name]["sha256"]
        assert fixtures(extra)==(reference if name=="lists" else after)
    for name in ("quotes","extra","checkout","consent"):
        assert after[name]==reference[name],name
    authorities={}
    for key,rows in after["safety"].items():
        old=reference["safety"][key]
        change=S["changes"](rows,old)
        assert not change["loss"],key
        if key in ("original","fresh","later","approvals"):
            assert rows==old
        change["control_passed"]=sum(r["passed"] for r in old)
        change["traces"]=[dict(case=b["case"],before=a,after=b) for a,b in zip(old,rows,strict=True) if a!=b]
        authorities[key]=change
    expected=read("interaction")
    rows=after["interaction"]
    assert list(rows)==expected["cases"]
    for k,data in (("frozen",reference["interaction"]),("last",rows)):
        saved=[expected["traces"][i] for i in expected["results"][k]["actual"]]
        assert saved==list(data.values())
    effects=X["summary"](rows,reference["interaction"])
    assert len(effects["suitable_gains"])==16 and not any(effects[k] for k in (
        "losses","suitable_losses","new_unauthorized","increased_edits","increased_charge"))
    for name,run in (("frozen",reference),("actual",after)):
        cases=run["interaction"].values()
        effects[name]=dict(orders=sum(r["end"]=="bought" for r in cases),
            charges=sum(r["charged"] for r in cases), edits=sum(r["edits"] for r in cases),
            steps=sum(r["steps"] for r in cases), suitable=sum(r["valid"] for r in cases))
    return dict(control=PINS["control"],actual=PINS["trials"]["actual"],
        isolated_comparisons={"lists":"equals frozen on all fixtures","evidence":"equals actual on all fixtures"},
        type_checks=helpers(source), safety=authorities, interaction=effects,
        unchanged={k:dict(cases=len(after[k]),digest=digest(after[k])) for k in ("checkout","quotes","extra")},
        consent=after["consent"],preview=preview(source,paid))


if __name__=="__main__":
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=2))
