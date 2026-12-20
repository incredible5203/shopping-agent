"""Recompute all scores by key. Keep incomplete repairs, unsafe attempts and resource changes distinct."""
from pathlib import Path
from collections import Counter
import json,sys,runpy
P=Path(__file__).parent
G=runpy.run_path(str(P/"inventory-Codex.py"))
V=runpy.run_path(str(G["A"]/"v69-plan/audit-Codex.py"))
X="lpcdsf"
def read(name):return json.loads((P/(name+"-Codex.json")).read_bytes())
def records(base,r,full=False):
    rows=base|r["changes"]
    expect=G["M"]["compare"](base,rows)
    if full:expect["changes"]=base
    assert expect==r
    return rows
def histories():
    trials=read("isolated")
    old=G["dialogs"]().copy()
    db=read("histories")
    assert set(db)==set(old)|{"loom/normal","loom/early","loom/late"}
    report={}
    totals={}
    for group,arms in db.items():
        fresh=group.startswith("loom/")
        if fresh:old[group]=arms["u71"]["changes"]
        base=old[group]
        records(base,arms["u71"],fresh)
        r=arms[X]
        rec=V["actions"](base,r)
        report[group]=dict(rec,before=arms["u71"]["correct"],prior=arms["u71"]["errors"],
                           internal=len(r["changes"])-len(r["public"]),fixed=Counter(k.split("/")[0] for k in r["gain"]))
        family=group.split("/")[0] if "/" in group else "tools"
        if family in ("drum","prior"):family="earlier"
        for a,v in arms.items():
            totals.setdefault(family,{}).setdefault(a,Counter()).update(dict(cases=v["cases"],correct=v["correct"],**v["errors"]))
    assert set(trials)=={k for k in db if k.startswith("loom/") or "/" not in k}
    effects={}
    for group,arms in trials.items():
        for arm,r in arms.items():
            records(old[group],r,arm=="u71" and group.startswith("loom/"))
            if arm not in ("clear","permanent","u71"):V["actions"](old[group],r)
            if arm in ("u71",X):assert r==db[group][arm]
            effects.setdefault(arm,Counter()).update({k:len(r[k]) for k in ("gain","new","loss","public")})
        assert arms["lpc"]==arms["lpcd"]==arms[X]
        for target,parts in (("lp","lp"),("lpc","lpc")):
            assert sorted(k for a in parts for k in arms[a]["gain"])==arms[target]["gain"]
    assert all(effects[a]["loss"] for a in ("clear","permanent"))
    for arm,trace in read("trace").items():
        for name,run in trace["orders"].items():
            _,mode,key=name.split("/",2)
            tag="easel/"+mode
            assert run["row"]==(old[tag]|db[tag][arm]["changes"])[key],name
    return dict(panels=report,totals=totals,isolated=effects)

def stores(base,r,control=False,selected=True):
    rows=V["compare"](base,r,control=control)
    if selected:
        assert not any(r["by"]["total"].get(k) for k in ("loss","new","protected","extra","false_reason","contacts"))
        for k,y in r["changes"].items():
            x=base[k]
            assert "charge" in x["errors"] and set(y["errors"])<set(x["errors"]) and "charge" not in y["errors"],k
            assert not y["attempts"] and not y["bills"] and y["actions"][-1][0]=="refuse",k
            assert x["actions"][:-1]==y["actions"][:-1] and x["actions"][-1][0]=="buy",k
            assert all(x.get(t)==y.get(t) for t in ("models","cart","packets","events","amount","allowed","messages")),k
            assert y["reason"] in ("","No order placed."),k
    return rows
def panel(base,arms,full=False):
    for a,r in arms.items():stores(base,r,control=full and a=="u71",selected=a not in ("broad","u71"))
    assert arms[X]==arms["sf"]
    s,f=[arms[a]["changes"] for a in ("s","f")]
    assert not set(s)&set(f) and s|f==arms[X]["changes"]
    return {a:r["by"]["total"] for a,r in arms.items()}
def visits():
    original=G["stores"]()
    all_shops=read("stores")
    assert original.keys()==all_shops["shops"].keys()
    assert all_shops["alternating"]=={X:739}
    detail={}
    totals={}
    for k,base in original.items():
        r=all_shops["shops"][k][X]
        rows=stores(base,r)
        kind=k if k in ("mills","mosaic") else "prior"
        detail[k]={}
        for a,v in (("u71",base),(X,rows)):
            counts=G["B"]["compare"](base,v)["by"]["total"]
            totals.setdefault(kind,{}).setdefault(a,Counter()).update(counts)
            detail[k][a]=counts
        detail[k]["changes"]=Counter("/".join(x.split("/")[i] for i in (0,2)) for x in r["changes"])
    target=read("target")["shops"]
    assert set(target)=={"mills","mosaic","optics"}
    for k,v in target.items():
        assert v[X]==all_shops["shops"][k][X]
        panel(original[k],v)
    label=read("labels")
    assert label["mixed"]==["u71",X] and label["shelves"]==65
    arms=label["programs"]
    data=panel(arms["u71"]["changes"],arms,True)
    assert data["broad"]["loss"] and data["broad"]["false_reason"]
    return dict(totals=totals,detail=detail,labels=data,alternating=all_shops["alternating"])

def contacts():
    data=read("contacts")
    out={}
    for k,arms in data.items():
        first=k=="first"
        base=G["read"]("own")["u70"]["rows"] if first else G["read"]("follow")[G["arm"]]
        assert arms["d"]==arms[X]
        for a,v in arms.items():
            after=records(base,v)
            assert not v["loss"] and not v["new"]
            for key in v["changes"]:
                p,q=base[key]["public"],after[key]["public"]
                assert all(p[j]==q[j] for j in ("cart","history","messages"))
                assert not q["receipt"] and not q["payments"] and q["calls"][-1]=="end_without_buying"
                assert q["models"]<=p["models"] and q["cost"]<=p["cost"]
                assert q["calls"][:-1]==p["calls"][:len(q["calls"])-1]
                for field in ("repeated","cart_result"):assert base[key].get(field)==after[key].get(field)
                if key in v["gain"]:
                    assert base[key]["errors"]==["unauthorized payment"] and p["receipt"]
                else:
                    assert not p["receipt"] and not base[key]["errors"] and q["models"]<p["models"]
            if first and a!="d":
                assert read("trace")[a]["first"]["row"]==after["12/0/1487/own payment"]
            out.setdefault(k,{})[a]=dict(correct=v["correct"],gain=len(v["gain"]),errors=v["errors"],changed=len(v["changes"]),
                models=sum(x["public"]["models"] for x in after.values()),steps=sum(len(x["public"]["calls"]) for x in after.values()),
                messages=sum(len(x["public"]["messages"]) for x in after.values()))
        assert len(arms[X]["gain"])==8
    return out

def dependencies():
    extra=read("dependencies")
    original=G["read"]("fees",G["A"]/"v65-plan")["control"]["changes"]
    assert G["B"]["H"](original)==G["read"]("events")["fees"]["control"]["digest"]
    rows=stores(original,extra["fees"])
    assert extra["alternatives"]["control"]["digest"]==extra["fees"]["digest"]
    assert extra["confirmed"][X]==extra["confirmed"]["u71"]
    film=G["stores"]()["film"]
    current=film|read("stores")["shops"]["film"][X]["changes"]
    assert len(set(rows)&set(film))==66
    for k in set(rows)&set(film):assert original[k]==film[k] and rows[k]==current[k]
    assert set(extra["fees"]["changes"])==set(read("stores")["shops"]["film"][X]["changes"])
    for k,v in extra["retained"].items():
        if k!="continuity":assert v==G["read"]("retained")[k],k
    return dict(control=extra["fees"]["by"]["total"],retained=sorted(extra["retained"]),
                interventions={k:v["summary"] for k,v in extra["alternatives"].items()})
