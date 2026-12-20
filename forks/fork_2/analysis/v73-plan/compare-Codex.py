"""Recompute the alternatives per order and verify actions, obligations and resource use."""
from pathlib import Path
from collections import Counter
import runpy,sys,json
P=Path(__file__).parent
G=runpy.run_path(str(P/"inventory-Codex.py"))
C,V=G["C"],G["C"]["V"]
X="bpqcsr"
def read(name):return json.loads((P/(name+"-Codex.json")).read_bytes())
def short(v):
    return dict(cases=v["cases"],correct=v["correct"],gain=len(v["gain"]),loss=len(v["loss"]),new=len(v["new"]),
                public=len(v["public"]),internal=len(v["changes"])-len(v["public"]),**v["errors"])
def trials(base,arms,fresh=False):
    for a,v in arms.items():
        C["records"](base,v,fresh and a=="u72")
        if a not in ("clear","permanent","u72"):V["actions"](base,v)
    assert arms["bpqc"]==arms[X]
    for a in ("bp","bpq","bpqc",X,"pqcsr"):
        if a not in arms:continue
        effects={}
        for part in a:
            if part not in "bpqc":continue
            for key in arms[part]["public"]:
                assert key not in effects
                effects[key]=arms[part]["changes"][key]["public"]
        assert effects=={k:arms[a]["changes"][k]["public"] for k in arms[a]["public"]}
    return {a:short(v) for a,v in arms.items()}
def accumulated(data):
    out={}
    for arms in data.values():
        for label,v in arms.items():
            out.setdefault(label,Counter()).update(v)
    return out
def fixed():
    base=G["dialogs"]()
    isolated=read("isolated")
    assert set(isolated)=={k for k in base if k.startswith(("loom/","drafting/"))}
    part={name:trials(base[name],arms) for name,arms in isolated.items()}
    new={name:trials(arms["u72"]["changes"],arms,True) for name,arms in read("bookbinding").items()}
    for db in (part,new):
        t=accumulated(db)
        assert t["clear"]["loss"] and t["permanent"]["loss"] and t[X]["gain"]
    return dict(isolated=accumulated(part),bookbinding=accumulated(new))
def histories():
    old=G["dialogs"]()
    db=read("histories")
    assert set(db)==set(old)
    detail={}
    isolated=read("isolated")
    for group,arms in db.items():
        v=arms[X]
        V["actions"](old[group],v)
        if group in isolated:assert v==isolated[group][X]
        detail[group]={"u72":short(G["M"]["compare"](old[group],old[group])),X:short(v)}
    adjacent=read("adjacent")
    assert set(adjacent)=={"prior/permission","easel/early","easel/normal","easel/late"}
    for group,arms in adjacent.items():
        for v in arms.values():V["actions"](old[group],v)
        assert arms[X]==db[group][X]==arms["b" if group=="prior/permission" else "p"]
    return dict(detail=detail,total=accumulated(detail))
def contacts():
    originals=G["contacts"]()
    data=read("contacts")
    trials=read("contactarms")
    out={}
    for name,base in originals.items():
        arms=data[name]|trials[name]
        assert arms[X]==arms["b"]==arms["bpqc"]
        for a,v in arms.items():
            rows=C["records"](base,v)
            assert not v["new"] and not v["loss"]
            for key in v["public"]:
                p,q=base[key]["public"],rows[key]["public"]
                assert all(p[j]==q[j] for j in ("cart","history","messages"))
                assert not q["receipt"] and not q["payments"] and q["calls"][-1]=="end_without_buying"
                assert q["models"]<=p["models"] and q["cost"]<=p["cost"]
                assert q["calls"][:-1]==p["calls"][:len(q["calls"])-1]
                assert base[key]["errors"]==["unauthorized payment"] and p["receipt"]
                assert all(base[key].get(t)==rows[key].get(t) for t in ("repeated","cart_result"))
        out[name]={a:short(v) for a,v in arms.items()}
    return out
def visits():
    original=G["stores"]()
    db=read("stores")
    assert set(original)==set(db["shops"]) and db["alternating"]=={X:739}
    detail={}
    errors={}
    for name,base in original.items():
        v=db["shops"][name][X]
        rows=C["stores"](base,v)
        detail[name]={"u72":G["B"]["compare"](base,base)["by"]["total"],X:v["by"]["total"]}
        for k,r in rows.items():
            for err in r["errors"]:errors.setdefault(err,Counter())[k.split("/")[2]]+=1
    packets=read("packets")["shops"]
    for name,arms in packets.items():
        for a,v in arms.items():C["stores"](original[name],v,selected=a not in ("a","fee","broad"))
        assert arms[X]==db["shops"][name][X]==arms["sr"]==arms["pqcsr"]
        s,r=[arms[a]["changes"] for a in "sr"]
        assert not s.keys()&r.keys() and s|r==arms[X]["changes"]
    return dict(detail=detail,total=accumulated(detail),remaining=errors,alternating=db["alternating"],
                packets={k:{a:v["by"]["total"] for a,v in d.items()} for k,d in packets.items()})
def observations():
    db=read("observe")
    visits=read("stores")["shops"]["aquarium"]
    prior=G["stores"]()["aquarium"]
    orders=read("histories")
    for a,info in db.items():
        for key,d in info["store"].items():
            assert d["row"]==(prior if a=="u72" else prior|visits[a]["changes"])[key],key
        for key,d in info["fixed"].items():
            mode,k=key.split("/",1)
            name="drafting/"+mode
            rows=G["dialogs"]()[name]
            if a!="u72":rows=rows|orders[name][a]["changes"]
            assert d["row"]==rows[k],key
    return {name:len(rows) for name,rows in db[X].items()}
def supplies():
    b=runpy.run_path(str(P/"billing-Codex.py"))
    data=read("supplies")
    original=data["u72"]["changes"]
    assert set(original)=={"/".join(map(str,k)) for k in b["keys"]()}
    for a,v in data.items():
        rows=original|v["changes"]
        for key,m in rows.items():
            n,event,count,slack,form,word=key.split("/")
            assert m["score"]==b["score"](m["row"],event,int(n),int(slack),word)
        r=b["summarize"](original,rows)
        if a=="u72":r["changes"]=original
        assert {k:sorted(t) for k,t in r.pop("flags").items()}=={k:sorted(t) for k,t in v["flags"].items()}
        assert r=={k:t for k,t in v.items() if k!="flags"},a
    assert data[X]==data["r"]
    assert set(data[X]["flags"])=={"gain"}
    for k,m in data[X]["changes"].items():
        x,y=original[k]["row"],m["row"]
        assert x["attempts"] and not y["attempts"] and not y["bills"] and k.endswith("/own")
        assert x["actions"][:-1]==y["actions"][:-1] and y["actions"][-1][0]=="refuse"
        assert all(x[t]==y[t] for t in ("messages","events","models","amount","allowed","cart","packets"))
    assert data["fee"]["flags"]["extra"] and data["fee"]["flags"]["new_risk"]
    return {a:dict(v["by"]["all"],**{k:len(w) for k,w in v["flags"].items()}) for a,v in data.items()}
def dependencies():
    extra=read("dependencies")
    original=G["read"]("fees",G["A"]/"v65-plan")["control"]["changes"]
    assert G["B"]["H"](original)==G["read"]("events")["fees"]["control"]["digest"]
    rows=C["stores"](original,extra["fees"])
    assert extra["alternatives"]["control"]["digest"]==extra["fees"]["digest"]
    assert extra["confirmed"][X]==extra["confirmed"]["u72"]
    film=G["stores"]()["film"]
    current=film|read("stores")["shops"]["film"][X]["changes"]
    assert len(set(rows)&set(film))==66
    for k in set(rows)&set(film):assert rows[k]==current[k]
    assert not any(film[k]!=current[k] for k in set(rows)&set(film))
    assert set(extra["retained"])==set(G["read"]("dependencies",G["P"])["retained"])-{"continuity"}
    life=extra["continuity"]["observed"]
    assert not life["sticky"] and len(life["control"])==len(life["clear"])==4
    for v in life.values():
        for name,(x,y) in v.items():
            assert name.startswith("print/") and "unauthorized edit" in x["errors"] and not y["errors"]
            assert not any(y["public"][k] for k in ("receipt","writes","attempts","paid","cart"))
    for k,v in extra["retained"].items():
        if k!="continuity":assert v==G["read"]("dependencies",G["P"])["retained"][k],k
    return dict(control=extra["fees"]["by"]["total"],retained=sorted(extra["retained"]),
                interventions={k:v["summary"] for k,v in extra["alternatives"].items()})
