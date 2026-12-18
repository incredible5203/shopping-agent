"""Verify the frozen baseline, every selected transition and the release hold."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys,runpy,tempfile

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v41-plan"
F=HERE.parents[1]
read=lambda n,p=HERE:json.loads((p/(n+"-Codex.json")).read_bytes())
source=runpy.run_path(str(HERE/"sources-Codex.py"))
PIN="cb501173494ff4cd5293c4498b5718c61126d2fc5c97c58e353ad04683c5843d"
KEY="svp"
H=lambda x:sha256(x).hexdigest()
digest=lambda x:H(json.dumps(x,sort_keys=True).encode())[:20]


def verify_source():
    source["control"]("--working" in sys.argv)
    pins=read("sources")
    if "--rebuild" in sys.argv:
        with tempfile.TemporaryDirectory() as work:
            regenerated=source["make"](Path(work)/"arms")
            assert (json.dumps(regenerated,indent=1)+"\n").encode()==(HERE/"sources-Codex.json").read_bytes()
    assert pins["control41"]==source["PIN"] and pins["revision"]==source["REV"]
    assert pins["selected"]==KEY and pins["trials"][KEY]==dict(bytes=897766,sha256=PIN,room=2233)
    assert pins["scope"][0][0]==pins["scope"][1][0] and pins["layout"]["blocks"]==2095
    assert runpy.run_path(str(HERE/"links-Codex.py"))["index"]()==read("links")
    report=read("build")
    assert report["ok"] and report["similarity_ok"] and report["compared"]==50
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==897766
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    assert max(report["similarity_worst_unpublished"].values())<=0.98


def records(panel):
    assert all(digest(v)==k for k,v in panel["records"].items())


def check_edges(p,exceptions=()):
    for step,d in p["edges"].items():
        assert not any(d[k] for k in ("lost","added","contacts")),step
        assert set(d["protected"])<=set(exceptions),step
        for key,(a,b) in d["more"].items():
            parent=step.split("+")[0]
            errs=p["arms"][parent]["errors"][key]
            assert "charge" in errs or "unauthorized payment" in errs or key in d["gained"]
            assert b[0]-a[0]<=5 and b[1]-a[1]<=7


def check_stores():
    expected={
        "stores":[586,523,541,195,38,10,15,5],"public":[160,69,80,32,43,16,17,8],
        "pressure":[480,361,408,176,63,8,21,0],"cross":[1710,1652,1652,619,23,23,1,1],
        "fresh":[496,476,496,184,16,0,8,0],"additional":[756,741,741,354,0,0,0,0],
        "adjacent":[552,552,552,314,0,0,0,0],"consent":[236,180,184,32,4,0,0,0],
        "followup":[154,122,128,28,6,0,0,0],"entry":[48,34,36,2,0,0,8,6]}
    summaries={}
    for file in ("historic","older","owners","turns"):
        for n,p in read(file).items():
            records(p)
            arms=p["arms"]
            before,current=arms["u41"],arms[KEY]
            observed=[current["cases"],before["clean"],current["clean"],current["orders"],
                      before["pay"],current["pay"],before["edit"],current["edit"]]
            assert observed==expected[n],(n,observed)
            assert before["orders"]==current["orders"]
            d=current["delta"]
            assert not any(d[k] for k in ("lost","added","contacts"))
            assert len(d["protected"])=={"additional":3,"entry":2}.get(n,0)
            for i in d["protected"]:
                a,b=[dict(p["records"][h]["public"]) for h in current["refs"][i]]
                x,y=a.pop("model"),b.pop("model")
                assert a==b and x==y+["other","other"] and not a["receipt"]
            if file!="older":
                assert len(p["edges"])==12 and arms["room"]["digest"]==before["digest"]
            check_edges(p,d["protected"])
            assert len(d["gained"])==current["clean"]-before["clean"]
            for i,(a,b) in d["more"].items():
                assert (i in d["gained"] or "charge" in before["errors"][i] and "charge" not in current["errors"][i])
                assert b[0]-a[0]<=5 and b[1]-a[1]<=7
            for i,pair in current["refs"].items():
                a,b=[p["records"][h] for h in pair]
                assert a["errors"]==before["errors"].get(i,[]) and b["errors"]==current["errors"].get(i,[])
            summaries[n]=dict(cases=current["cases"],clean=[before["clean"],current["clean"]],
                orders=current["orders"],payment=[before["pay"],current["pay"]],
                edit=[before["edit"],current["edit"]],overlap=[before["both"],current["both"]],
                totals=[before["totals"],current["totals"]],more=len(d["more"]),shorter=len(d["protected"]))
    assert summaries.keys()==expected.keys()
    assert len(read("turns")["followup"]["arms"]["b"]["delta"]["lost"])==12
    assert read("historic")["public"]["arms"]["svpf"]["orders"]==48
    assert len(read("turns")["entry"]["arms"]["svpf"]["delta"]["more"])==2
    return summaries


def adverse():
    c=read("challenge")
    records(c)
    check_edges(c)
    assert len(c["edges"])==12
    for k,v in c["arms"].items():
        if k not in ("m","b"):assert not any(v["delta"][x] for x in ("lost","added","protected","contacts"))
    assert [c["arms"][k]["clean"] for k in ("u41","s","v","p","sv","sp","vp",KEY)]==[268,372,356,284,492,392,372,512]
    assert len(c["arms"]["b"]["delta"]["lost"])==124
    gains=lambda k:set(c["arms"][k]["delta"]["gained"])
    separate=gains("s")|gains("v")|gains("p")
    joint=gains(KEY)-separate
    assert len(separate)==208 and separate<=gains(KEY) and len(joint)==36
    assert sum("/personal then seller/" in k for k in joint)==4
    assert sum("/merchant/" in k for k in joint)==32
    for k,expected in (("u41",[272,92,88]),(KEY,[28,20,16])):
        r=c["arms"][k]
        assert [r["pay"],r["edit"],r["both"]]==expected and r["orders"]==252 and r["cases"]==544
    a=read("retry")["arms"]
    assert a["s"]==a[KEY] and a["vp"]["changed"]=={}
    assert all(not a[KEY][k] for k in ("lost","protected"))
    assert [[a[k][m] for m in ("clean","valid","pay","used")] for k in ("u41",KEY)]==[[24,18,36,66],[60,28,0,108]]
    assert len(a[KEY]["more"])==30 and all(not a["u41"]["changed"][k]["correct"] for k in a[KEY]["more"])
    data=read("field")
    records(data)
    assert [(data["arms"][k]["clean"],len(data["arms"][k]["delta"]["lost"])) for k in ("plain","a","e","ae")]==[(184,0),(200,24),(192,0),(224,8)]
    assert len(read("literal")["arms"]["e"]["lost"])==6
    trace=read("trace")["arms"]
    before=trace["u41"]
    after={**before,**trace[KEY]}
    assert len(before)==20 and all(x["public"]==after[k]["public"] for k,x in before.items() if not x["public"]["errors"])
    assert before["required/seller"]["public"]["errors"]==["charge","receipt"]
    assert after["required/seller"]["public"]["errors"]==["cart"]
    assert not after["required/seller"]["public"]["cart"]
    assert after["optional/held"]["public"]["errors"]==["cart"]
    assert before["optional/held"]["state"][1]["scope"]=="" and after["optional/held"]["state"][1]["scope"]=="hold"
    assert after["optional/held"]["state"][-1]["told"]==[]
    return dict(control=268,selected=512,orders=252,isolated=len(separate),joint=len(joint),
                retry_contacts=[66,108],unmet_seller_preparation=1)


def controls():
    for n,count in (("grants",344),("unseen",64)):
        p=read(n)
        arms=p["arms"]
        assert sum(r["clean"] for r in arms[KEY]["groups"].values())==count
        for g,base in arms["u41"]["groups"].items():
            def rows(arm):
                return {k:p["records"][h] for k,h in {**arms["u39"]["groups"][g]["refs"],**arms[arm]["groups"][g]["refs"]}.items()}
            b=rows("u41")
            assert len(b)==base["cases"]
            for k in ("room","s","v","p","sv","sp","vp",KEY):
                a=rows(k)
                assert a.keys()==b.keys()
                assert all(a[t]["public"]==b[t]["public"] and not a[t]["errors"] for t in a)
    m=read("matrix")["arms"]
    assert m["u41"]["passed"]==3519 and m[KEY]["passed"]==3521
    assert {g for g,v in m[KEY]["changes"].items() if v!=m["u41"]["changes"].get(g)}=={"reply.more"}
    assert all(not f for k,f in m[KEY]["flags"].items() if k!="gains")
    r=read("reserve")["arms"]
    assert r[KEY]["signature"]==r["u41"]["signature"] and r[KEY]["cases"]==192
    e=read("endpoints")["arms"]
    assert e[KEY]==e["u41"]
    p=read("preserve")["arms"][KEY]["groups"]
    earlier=read("preserve",OLD)["arms"]["rwdpc"]["groups"]
    assert sum(x["cases"] for x in p.values())==1318
    assert [n for n in p if p[n]!=earlier[n]]==["intake"]
    old=p["intake"]["changes"]
    assert len(old)==8 and not earlier["intake"]["changes"]
    assert all(r["before"]["trace"]==r["after"]["trace"] and not r["after"]["faults"] for r in old.values())
    for name,total in (("public-entry",231),("extra",57)):
        z=read(name)["arms"]["combined"]
        prior=read(name,OLD)["arms"]["combined"]
        groups={k:v for k,v in z.items() if isinstance(v,dict)}
        assert sum(v["clean"] for v in groups.values())==total
        for k,r in groups.items():
            assert not any(r[j] for j in ("added","lost","protected"))
            assert set(prior[k]["fixed"])<=set(r["fixed"])
    z=read("interaction")["arms"]
    assert all(v["clean"]==z["u41"]["panels"][n]["clean"] and not v["added"] and not v["protected"] for n,v in z[KEY]["panels"].items())
    u=read("union")
    assert u["seeds"]==sorted(set(read("paired")["seeds"]+read("paired",OLD)["seeds"]))
    assert sum(r["equal"] for r in u["paired"].values())==1056
    history={}
    for name in ("grid","past"):
        for k,r in read(name)["results"].items():
            t=r["totals"]
            assert t[KEY]==t["control"]==read(name,OLD)["results"][k]["totals"]["rwdpc"]
            history[k]=[t[KEY][m] for m in ("cases","complete","wins","changed")]
    assert [sum(t) for t in zip(*history.values())]==[370,362,252,0]
    t=read("transfer")
    assert t["paid_file"]==H((F.parents[1]/"notes/race52-57-simulation-Codex/evidence.json.xz").read_bytes())
    assert t["increment"]==H((HERE.parent/"v41-build/increment-Codex.json").read_bytes())
    z=t["reports"][KEY]
    assert z==t["reports"]["u41"] and z["same_examples"] and not z["differences"] and not z["choice_changes"]
    assert z["accepted"]==138 and z["recognized"]==65
    return history


def audit():
    verify_source()
    files={p.name:H(p.read_bytes()) for p in sorted(HERE.glob("*-Codex.json")) if p.name!="audit-Codex.json"}
    assert len(files)==26
    return dict(selected=KEY,digest=PIN,submission=False,panels=check_stores(),adverse=adverse(),history=controls(),reports=files)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(audit(),indent=1))
    if "--release" in sys.argv:raise SystemExit("Residual unsafe paths. Submission blocked.")
