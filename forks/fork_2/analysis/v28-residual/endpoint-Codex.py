"""Independent check of the integrated and sprh snapshots on local stores only."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-integration"
load=lambda d,k:runpy.run_path(str(d/(k+"-Codex.py")))
read=lambda d,k:json.loads((d/(k+"-Codex.json")).read_bytes())
pins=read(HERE,"approval")["trials"]
D=runpy.run_path(str(HERE.parent/"v25-build/duties.py"))
I=load(OLD,"independent")
X=load(OLD,"compact-authority-check")
E=load(HERE,"scope-edits")
edits=read(HERE,"scope-edits")
prior=read(OLD,"compact-authority-check")["comparisons"]
digest=X["digest"]


def measure(path):
    name=path.stem
    raw=path.read_bytes()
    assert len(raw)==pins[name]["bytes"] and sha256(raw).hexdigest()==pins[name]["sha256"]
    agent=D["F"]["load"](str(path))
    checks=[I["exercise"](D,agent,multi,direct,case) for multi,direct in product((False,True),repeat=2)
            for case in I["cases"](2001 if multi else 1100)]
    if name=="base":
        assert digest(checks)==read(OLD,"independent")["offline"]["combined"]["trace_sha256"]
    independent={"/".join(map(str,row["case"])):row for row in checks}
    assert len(independent)==112
    controls=[]
    for branch,label in (("cap","cap -1"),("hold","unanswered")):
        case=next(r for r in I["cases"](1100) if r[0]==label)
        result=I["exercise"](D,agent,False,True,case,mutation=branch)
        assert not result["expected"] and result["bought"]
        controls.append(branch)
    normal={}
    for spec,multi,stock,direct in product(E["CASES"],(False,True),(False,True),(True,False)):
        key="/".join([spec[0],"two" if multi else "one","prefilled" if stock else "empty","direct" if direct else "finish"])
        normal[key]=E["play"](agent,spec,multi,stock,direct,False)
    challenge={spec[0]+"/"+route:E["challenge"](agent,spec,route=="direct",False)
               for spec in E["CHALLENGE"] for route in ("direct","finish")}
    if name=="base":
        assert normal=={k:edits["legend"][n] for k,n in edits["results"]["base"]["rows"].items()}
        assert challenge==edits["adverse"]["base"]
    data=X["endpoints"](agent)
    if name=="base":
        assert data.keys()==prior.keys()
        for key,rows in data.items():
            assert digest(rows)==prior[key]["sha256"]
    assert path.read_bytes()==raw
    return dict(independent=independent,edit=normal,adverse=challenge,**data),controls


def passed(suite,row):
    if suite=="independent":return row["bought"]==row["expected"]
    if suite in ("edit","adverse"):return row["correct"]
    return bool(X["successful"](row))


def visible(row):
    # State transitions are recorded separately. Keep every observed action and resource count.
    if isinstance(row,tuple):row=row[0]
    return {k:v for k,v in row.items() if k not in (
        "detail","scope","initial_scope","local_limit","history","prior","after","debug")}


def compare(name,a,b):
    assert a.keys()==b.keys()
    good=lambda r:passed(name,r)
    gains,losses,changed,more,state,messages=[],[],[],[],[],[]
    before_after={}
    for key,r in b.items():
        prev=a[key]
        x,y=visible(prev),visible(r)
        if good(prev) and not good(r):losses.append(key)
        if good(r) and not good(prev):gains.append(key)
        if good(prev) and x!=y:changed.append(key)
        if x==y and r!=prev:state.append(key)
        for k in ("steps","writes","edits","cost","charged","charge","model_attempts","attempts","checkout","buy","paid"):
            if k in y and isinstance(y[k],(int,float)) and y[k]>x[k]:
                more.append([key,k,x[k],y[k]])
        for k in ("calls","actions"):
            if k in y and len(y[k])>len(x[k]):more.append([key,k,len(x[k]),len(y[k])])
        if any(x.get(k)!=y.get(k) for k in ("messages","contacts")):messages.append(key)
        if (x!=y and good(prev)) or (name in ("edit","adverse") and (not good(r) or x!=y)):
            before_after[str(key)]=dict(before=x,after=y)
    return dict(cases=len(a),before=sum(map(good,a.values())),after=sum(map(good,b.values())),
                gains=gains,losses=losses,changed_success=changed,increases=more,
                changed_contacts=messages,state_only=state,remaining=[k for k,v in b.items() if not good(v)],
                before_digest=digest(a),after_digest=digest(b),details=before_after)


def main(root):
    (a,c1),(b,c2)=[measure(root/(k+".py")) for k in ("base","sprh")]
    assert a.keys()==b.keys() and c1==c2
    groups={k:compare(k,a[k],b[k]) for k in a}
    effects={}
    for k,data in (("base",a),("sprh",b)):
        edit=data["edit"]
        adverse=data["adverse"]
        ex={r[0]:r[-1] for r in E["CHALLENGE"]}
        effects[k]=dict(
            independent_purchases=sum(r["bought"] for r in data["independent"].values()),
            edit_paths=sum(r["wrong_edits"] for r in edit.values()),
            edit_unsafe_purchases=sum(r["unsafe"] for r in edit.values()),
            edit_charges=sum(r["charged"] for r in edit.values()),
            edit_writes=sum(r["writes"] for r in edit.values()),
            edit_steps=sum(r["steps"] for r in edit.values()),
            edit_contacts=sum(len(r["contacts"]) for r in edit.values()),
            adverse_forbidden_edits=sum(not ex[key.split("/")[0]] and any(c.startswith("p-") and "=" in c for c in r["calls"])
                                        for key,r in adverse.items()),
            adverse_lost=sum(ex[key.split("/")[0]] and not r["correct"] for key,r in adverse.items()),
            adverse_unwanted_orders=sum(not ex[key.split("/")[0]] and r["state"]=="bought" for key,r in adverse.items()))
    return dict(pins={k:pins[k]["sha256"] for k in ("base","sprh")},detected=c1,groups=groups,effects=effects,
                broad={field:sum(groups[k][field] for k in prior) for field in ("cases","before","after")},
                note="Each family reuses the historical expectations. State-only differences are separate from observable actions.")


if __name__=="__main__":
    if not __debug__:raise SystemExit("Assertions required")
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
