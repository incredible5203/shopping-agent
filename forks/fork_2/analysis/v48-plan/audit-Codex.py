"""Independent checks for the planning evidence. Fail closed on a release request."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys,runpy

HERE=Path(__file__).resolve().parent
Q=HERE.parent/"v47-plan"
B=HERE.parent/"v47-build"
R=runpy.run_path(str(HERE/"refine-Codex.py"))
KEY="btvf"
SHA="b15e15937a5d6d3e62be1c6d6b283745cb9dc84a1a9922485e65cda5a60a5f86"
HASH=lambda data:sha256(data).hexdigest()
D=lambda obj:HASH(json.dumps(obj,sort_keys=True).encode())


def read(n,root=HERE):
    return json.loads((root/(n+"-Codex.json")).read_bytes())


def signatures():
    m=read("sources")
    assert R["KEY"]==m["selected"]==KEY
    assert m["control47"]==R["S"]["PIN"]==read("links")["control"]
    assert m["revision"]==R["S"]["REV"]
    for file,arms in (("sources",R["variants"](KEY,"--working" in sys.argv,True)),
                      ("refine",R["variants"]("bnwf",extra=True)),
                      ("study",R["S"]["variants"](study=True))):
        manifest=read(file)
        assert set(arms)==set(manifest["trials"])
        for k,t in arms.items():
            raw=t.encode()
            assert len(raw)<900000 and manifest["trials"][k]==dict(bytes=len(raw),room=899999-len(raw),sha256=HASH(raw))
        if file=="sources":
            a,b,c=[R["shape"](arms[k]) for k in ("u47","room",KEY)]
            assert a==b and a["count"]==1278 and dict(a,methods=c["methods"])==c and m["scope"]==[a,b,c]
            assert m["changed"]==[k for k in a["methods"] if a["methods"][k]!=c["methods"][k]]==[
                "Interview.finish_ask","Interview.note_reply"]
    assert m["trials"][KEY]==dict(bytes=899352,room=647,sha256=SHA)
    return m["trials"][KEY]


def values(panel,k):
    arms=panel["arms"]
    ids={**arms["u47"]["refs"],**arms[k]["refs"]}
    rows={i:panel["records"][h] for i,h in ids.items()}
    row=arms[k]
    assert len(rows)==row["cases"] and D(rows)==row["digest"]
    assert {i:r["errors"] for i,r in rows.items() if r["errors"]}==row["errors"]
    assert row["clean"]==len(rows)-len(row["errors"])
    return rows


def metrics(r):
    p=r["public"]
    return (len(p["calls"]),p.get("models",len(p.get("model",[]))),p.get("cost",0),
            p.get("contacts",p.get("messages",[])))


def improvements(panel,old=False):
    arms=panel["arms"]
    keys=set(read("sources")["trials"])-{"base"}
    assert keys==set(arms) and arms["room"]["digest"]==arms["u47"]["digest"]
    expected={(k.replace(p,"") or "room")+"+"+p for k in keys-{"room","u47"} for p in k}
    assert set(panel["edges"])==expected and len(expected)==32
    rows={} if old else {k:values(panel,k) for k in keys}
    for edge,result in panel["edges"].items():
        assert not any(result.get(x) for x in ("lost","added","protected","more","contacts")),edge
        if old:continue
        parent,part=edge.split("+")
        child="".join(p for p in KEY if p==part or p in parent)
        a,b=rows[parent],rows[child]
        assert a.keys()==b.keys()
        gains=[]
        for i,v in b.items():
            u=a[i]
            assert set(v["errors"])<=set(u["errors"]),(edge,i)
            if not u["errors"]:assert u["public"]==v["public"],(edge,i)
            elif not v["errors"]:gains.append(i)
            x,y=metrics(u),metrics(v)
            assert x[3]==y[3] and all(h<=g for g,h in zip(x[:3],y[:3])),(edge,i)
        assert set(gains)==set(result.get("wins",result.get("gained",[])))
    return rows


def panels():
    data=read("subsets")
    extra=read("boundary")
    expected={"store":(472,408,456),"trace":(96,68,88),"fresh":(664,352,584),
              "delivery":(18,12,18),"extra":(27,15,27),"product":(85,35,40),"boundary":(496,312,384)}
    assert data.keys()==expected.keys()
    out={}
    for name,p in data.items():
        rows=improvements(p)
        a=p["arms"]
        assert (a[KEY]["cases"],a["u47"]["clean"],a[KEY]["clean"])==expected[name]
        ref=extra["stores"] if name=="boundary" else read("screen")[name]
        for k in (("u47",*KEY,KEY) if name=="boundary" else ("u47","b","f")):
            assert a[k]["digest"]==ref["arms"][k]["digest"]
        if name=="fresh":
            gained=lambda k:set(a[k]["delta"]["gained"])
            shared=gained(KEY)-set.union(*(gained(x) for x in KEY))
            assert len(shared)==16 and shared==gained("bf")-gained("b")-gained("f")
            assert all(i.startswith("retry with fact/") for i in shared)
            assert [len(gained(KEY)-gained(KEY.replace(x,""))) for x in KEY]==[72,80,48,48]
        if name=="boundary":
            common=set(a["v"]["delta"]["gained"]) & set(a["f"]["delta"]["gained"])
            assert len(common)==8 and all(i.startswith("live failure/") for i in common)
            key="live failure/1/0/direct/0"
            assert rows["v"][key]["public"]["writes"] and not rows["v"][key]["public"]["paid"]
            assert not rows[KEY][key]["public"]["writes"]
        result={}
        for k in ("u47",KEY):
            rec=rows[k]
            calls=[metrics(v) for v in rec.values()]
            assert a[k]["resources"]==[round(sum(v[j] for v in calls),8) for j in range(3)]
            assert a[k]["contacts"]==sum(len(v[3]) for v in calls)
            for i,r in rec.items():
                public=r["public"]
                if name in ("store","fresh","boundary"):
                    assert public["steps"]==len(public["calls"]) and public["status"]==("bought" if public["receipt"] else "declined")
                    assert bool(public["receipt"])==bool(public["paid"])==public["attempts"]
                    assert not public["models"] and not public["cost"]
                elif name in ("delivery","extra","product"):
                    assert public["end"] in ("bought","declined") and len(public["calls"])<=int(i.split("/")[0])
                else:assert public["steps"]==len(public["calls"])
            result[k]=[a[k][q] for q in ("clean","orders","pay","edit","contacts")]+a[k]["resources"][:2]
        assert result["u47"][1]==result[KEY][1]
        out[name]=dict(cases=len(rows[KEY]),arms=result,
            clean={k:a[k]["clean"] for k in KEY},gained=len(a[KEY]["delta"]["gained"]))
    assert out["store"]["arms"][KEY][1:4]==[176,0,0]
    assert out["boundary"]["arms"][KEY][1:4]==[272,88,24]
    return out


def alternatives():
    initial=read("pilot")
    screen=read("screen")
    bad=read("boundary")
    def lost(panel,k):return len(panel["arms"][k]["delta"]["lost"])
    assert [lost(initial["delivery"],k) for k in ("blanket","contains")]==[12,9]
    assert lost(initial["store"],"string")==48
    assert lost(read("challenge")["fresh"],"blanket")==128
    assert read("pilot-matrix")["arms"]["anwf"]["flags"]["losses"]==4
    assert read("screen-matrix")["arms"]["bnwf"]["flags"]["losses"]==0
    assert [lost(bad["stores"],k) for k in ("a","n","w","bnwf","erase",KEY)]==[32,16,16,32,8,0]
    assert [bad["stores"]["arms"][k]["pay"] for k in ("u47","erase")]==[160,176]
    assert [sum(v["correct"] for v in bad["scopes"][k].values()) for k in ("u47","skip","o",KEY)]==[8,11,14,8]
    for name,count in (("delivery",6),("extra",12),("product",5)):
        z=screen[name]["arms"]
        assert len(z["slow"]["delta"]["more"])==count and not z["f"]["delta"]["more"]
    return dict(earlier_losses=4,delivery_marker_losses=32,reset_added_charges=16,slower_histories=[6,12,5])


def previous():
    totals={}
    for n in ("prior","fresh"):
        base=read(n,Q)
        data=read(n)
        assert base.keys()==data.keys()
        groups={}
        for name,p in data.items():
            a=p["arms"]
            assert a["u47"]["digest"]==base[name]["arms"]["pdc"]["digest"]
            improvements(p,n=="prior")
            for k,v in a.items():
                assert not (v["lost"] or v["added"] or v["protected"])
                assert v["valid"]==a["u47"]["valid"] and v["contacts"]==a["u47"]["contacts"]
                assert all(v[f]<=a["u47"][f] for f in ("operations","requests","cost"))
                if n=="prior":
                    for i,h in v["refs"].items():
                        assert D(p["records"][h])[:20]==h and i in a["u47"]["errors"]
            groups[name]=[a[KEY]["cases"],a["u47"]["clean"],a[KEY]["clean"],a["u47"]["charges"],a[KEY]["charges"]]
        totals[n]=groups
    assert [sum(v[0] for k,v in totals["prior"].items() if k.endswith("_sorted")==sort) for sort in (False,True)]==[2866,336]
    return totals


def continuity():
    data=read("rechecked")
    earlier=read("rechecked",Q)
    assert data.keys()==earlier.keys() and data["continuity"]==earlier["continuity"]
    report={}
    for k,r in data.items():
        if k=="continuity":continue
        a,b=r["before"],r["after"]
        old=earlier[k]
        if k in ("products","optional"):
            assert a["digest"]==old[k]["digest"] and old[k]["totals"]==r["resources"][0]
        else:assert a==old["after"]
        assert not any(r["delta"][x] for x in ("lost","protected","added","contacts","more")),k
        for i,(before,after) in r["changed"].items():
            assert set(after["errors"])<=set(before["errors"])
            if not before["errors"]:assert before["public"]==after["public"]
        assert b["orders"]==a["orders"]
        report[k]=[a["cases"],a["clean"],b["clean"],a["pay"],b["pay"],a["edit"],b["edit"]]
    oldrows=[v for k,v in report.items() if k not in ("exceptions","products","optional")]
    assert len(oldrows)==12 and sum(v[0] for v in oldrows)==5742
    return report


def regression():
    panel=read("matrix")
    a,b=[panel["arms"][k] for k in ("u47",KEY)]
    assert [panel["cases"],a["passed"],b["passed"]]==[4156,3523,3531]
    assert a==read("matrix",Q)["arms"]["pdc"]
    for k,r in panel["arms"].items():
        assert not any(v for n,v in r["flags"].items() if n!="gains")
        if k!="base":
            assert all(set(v["gains"])<=set(r["changes"][name]["gains"]) for name,v in a["changes"].items())
    assert b["sha256"]==SHA
    diff={k:sorted(set(v["gains"])-set(a["changes"].get(k,{}).get("gains",[]))) for k,v in b["changes"].items()
          if a["changes"].get(k)!=v}
    assert sum(map(len,diff.values()))==8
    groups=read("preserve")["arms"][KEY]["groups"]
    assert groups==read("preserve",Q)["arms"]["pdc"]["groups"] and sum(v["cases"] for v in groups.values())==1318
    for name in ("grants","unseen","interaction","reserve","endpoints"):
        def body(k,root):
            return {f:v for f,v in read(name,root)["arms"][k].items() if f!="sha256"}
        assert body(KEY,HERE)==body("pdc",Q),name
    outcome=Counter()
    for name in ("grid","past"):
        for k,r in read(name)["results"].items():
            t=r["totals"]
            assert t[KEY]==t["control"]==read(name,Q)["results"][k]["totals"]["pdc"]
            outcome.update({i:t[KEY][i] for i in ("cases","complete","wins","changed")})
    assert outcome==dict(cases=370,complete=362,wins=252,changed=0)
    return dict(matrix=[3523,3531,4156],gains=diff,preservation=1318,archive=outcome)


def probes():
    t=read("transfer")
    assert t==dict(read("transfer",Q),candidate=SHA)
    assert t["probes"]==540 and t["checkouts"]==292 and not (t["changed_probes"] or t["checkout_changes"])
    repeated=read("preference")
    for group,r in repeated.items():
        assert not r["changed"] and r["hashes"][0]==r["hashes"][1],group
    return dict(product=t["probes"],checkout=t["checkouts"],choice={k:v["count"] for k,v in repeated.items()})


def gates():
    g,b=read("gates"),read("build")
    old=read("gates",Q)
    assert g["sha256"]==SHA==b["artifact_sha256"] and g["bytes"]==b["artifact_bytes"]==899352
    assert g["current_passed"]==49 and g["team"][-1]=="worst 0" and not g["static_findings"]
    assert {k for k in g.keys()|old.keys() if g.get(k)!=old.get(k)}=={"sha256","bytes","room","team"}
    assert b["ok"] and b["similarity_ok"] and b["compared"]>=61
    assert max(b["similarity_worst_unpublished"].values())<=.98
    return dict(current=g["current_passed"],compared=b["compared"],similarity=b["similarity_worst_unpublished"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    assert set(sys.argv[1:])<={"--working","--release"}
    result=dict(trial=signatures(),panels=panels(),previous=previous(),continuity=continuity(),
                regression=regression(),probes=probes(),alternatives=alternatives(),gates=gates(),submission=False)
    print(json.dumps(result,sort_keys=True,indent=1))
    if "--release" in sys.argv:raise SystemExit("Residual unsafe paths. Submission blocked.")
