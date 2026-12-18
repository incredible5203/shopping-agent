"""Check source identity, protected actions, interactions and recorded reasons for rejection."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys,runpy,tempfile

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v42-plan"
F=HERE.parents[1]
S=runpy.run_path(str(HERE/"sources-Codex.py"))
PIN="ae1b642cab50d6e7dc8ce8bf603696500366f724c9af58d39778fc14cbf3a537"
KEY="acw"
ARMS="u42 a c w ac aw cw acw".split()
H=lambda b:sha256(b).hexdigest()
ref=lambda row:H(json.dumps(row,sort_keys=True).encode())[:20]
read=lambda n,p=HERE:json.loads((p/(n+"-Codex.json")).read_bytes())


def verify_source():
    raw=S["control"]("--working" in sys.argv)
    pins=read("sources")
    assert pins["control42"]==S["PIN"] and pins["revision"]==S["REV"] and pins["selected"]==KEY
    assert pins["trials"][KEY]==dict(bytes=898677,sha256=PIN,room=1322)
    if "--rebuild" in sys.argv:
        with tempfile.TemporaryDirectory() as work:
            assert S["make"](Path(work)/"arms")==pins
    for k in ARMS[1:]:
        data=S["edit"](raw,k).encode()
        assert H(data)==pins["trials"][k]["sha256"] and len(data)==pins["trials"][k]["bytes"]<900000
    a,b=pins["scope"]
    assert a["count"]==1278 and a["reply"]!=b["reply"] and {**a,"reply":b["reply"]}==b
    assert read("links")["control"]==S["PIN"]
    gate=read("build")
    assert gate["ok"] and gate["artifact_sha256"]==PIN and gate["artifact_bytes"]==898677
    assert gate["compared"]>=52 and gate["similarity_ok"] and max(gate["similarity_worst_unpublished"].values())<=0.98
    assert gate["agent_main"] and gate["size_ok"]
    for k in ("security_faults","team_identity","identity_findings","explanatory_text"):assert not gate[k]


def records(d):
    assert all(ref(v)==k for k,v in d["records"].items())


def selected_edges(d):
    for edge,row in d["edges"].items():
        parent,letter=edge.split("+")
        if parent in ARMS and letter in KEY:
            assert not any(row[k] for k in ("added","protected","lost","contacts","more")),edge


def panels():
    expected={"challenge":[544,512,544,252,28,0,20,0],"entry":[48,36,42,2,0,0,6,0],
              "trace":[20,10,11,3,2,2,2,1],"consent":[236,184,184,32,0,0,0,0],
              "followup":[154,128,128,28,0,0,0,0],"stores":[586,541,541,195,10,10,5,5],
              "public":[160,80,80,32,16,16,8,8],"cross":[1710,1652,1668,619,23,7,1,1],
              "pressure":[480,408,408,176,8,8,0,0],"adjacent":[552,552,552,314,0,0,0,0],
              "fresh":[496,496,496,184,0,0,0,0],"additional":[756,741,741,354,0,0,0,0]}
    result={}
    for file in ("history","owners","limits","dialogue"):
        for n,d in read(file).items():
            records(d)
            selected_edges(d)
            a,b=(d["arms"][k] for k in ("u42",KEY))
            assert a["orders"]==b["orders"] and a["cases"]==b["cases"]
            assert [a["cases"],a["clean"],b["clean"],b["orders"],a["pay"],b["pay"],a["edit"],b["edit"]]==expected[n],n
            assert not any(b["delta"][k] for k in ("lost","added","protected","contacts","more"))
            assert len(b["delta"]["gained"])==b["clean"]-a["clean"]
            for key,(old,new) in b["refs"].items():
                r,s=(d["records"][h] for h in (old,new))
                assert r["errors"]==a["errors"].get(key,[]) and s["errors"]==b["errors"].get(key,[])
                assert r["errors"] or r["public"]==s["public"]
            if a["clean"]==b["clean"]:assert a["digest"]==b["digest"]
            result[n]=dict(cases=b["cases"],clean=[a["clean"],b["clean"]],orders=b["orders"],
                           payment=[a["pay"],b["pay"]],edit=[a["edit"],b["edit"]],overlap=b["both"],
                           effort=[a["totals"],b["totals"]])
    assert expected.keys()==result.keys()
    q=read("dialogue")
    assert len(q["challenge"]["arms"]["b"]["delta"]["lost"])==132
    assert len(q["entry"]["arms"]["acwf"]["delta"]["protected"])==2
    assert q["entry"]["arms"][KEY]["digest"]==q["entry"]["arms"]["c"]["digest"]
    assert read("limits")["cross"]["arms"][KEY]["digest"]==read("limits")["cross"]["arms"]["w"]["digest"]
    return result


def independent():
    f=read("fresh")
    records(f)
    selected_edges(f)
    assert len(f["inputs"])==128 and len(set(json.dumps(v,sort_keys=True) for v in f["inputs"].values()))==126
    assert [f["arms"][k]["clean"] for k in ("u42",KEY)]==[232,440]
    d=read("strict")
    records(d)
    m=d["arms"]
    baseline=m["u42"]
    def rows(k):
        return {i:d["records"][h] for i,h in {**baseline["refs"],**m[k]["refs"]}.items()}
    assert len(d["edges"])==13 and len(d["edges"]["u42+b"]["lost"])==144
    before=rows("u42")
    result={}
    for k in ARMS:
        data=rows(k)
        assert len(data)==504 and data.keys()==before.keys()
        errors={i:r["errors"] for i,r in data.items() if r["errors"]}
        assert errors==m[k]["errors"] and m[k]["clean"]==504-len(errors)
        assert all(r["errors"] or data[i]["public"]==r["public"] for i,r in before.items())
        p={i for i,v in errors.items() if "unauthorized payment" in v}
        e={i for i,v in errors.items() if "unauthorized edit" in v}
        public=[r["public"] for r in data.values()]
        assert sum(len(v["messages"]) for v in public)==728
        assert all(v["steps"]==len(v["calls"])<=22 and len(v["messages"])<=3 and not v["models"] for v in public)
        assert sum(bool(v["public"]["receipt"]) and not v["errors"] for v in data.values())==184
        assert sum(v["public"]["paid"] for v in data.values() if not v["errors"])==256220
        result[k]=[m[k]["clean"],len(p),len(e),len(p&e),sum(v["steps"] for v in public)]
    for k,v in d["edges"].items():
        if k!="u42+b":assert not v["added"] and not v["lost"] and not v["protected"]
    fixed=lambda k:set(baseline["errors"])-set(m[k]["errors"])
    single=set.union(*(fixed(k) for k in KEY))
    joint=fixed(KEY)-single
    pairs=Counter(",".join(k for k in ("ac","aw","cw") if i in fixed(k)) or "all" for i in joint)
    assert len(single)==144 and len(joint)==60 and pairs==dict(ac=20,aw=24,all=16)
    assert result["u42"]==[220,228,144,96,1976] and result[KEY]==[424,48,56,32,1844]
    assert set(m[KEY]["errors"])<=set(baseline["errors"])
    return dict(subsets=result,isolated=len(single),joint=dict(sorted(pairs.items())),clean_orders=184,
                remaining=Counter(i.split("/")[1] for i in m[KEY]["errors"]))


def contacts():
    report={}
    for label,arms,expected in [("retry",read("fresh")["retry"],[[60,28,54,162],[102,38,12,200]]),
                                 ("notices",read("notices")["arms"],[[30,12,30,120],[60,24,0,138]])]:
        base=arms["u42"]["rows"]
        names=("contacts","authorized") if label=="notices" else ("messages","approved")
        contact,yes=names
        data=[]
        for k in ("u42",KEY):
            rows={**base,**arms[k]["rows"]}
            assert not arms[k]["changed_clean"]
            assert all(len(r[contact])<=3 and len(r["calls"])<=int(i.split("/")[-2]) for i,r in rows.items())
            assert all(not base[i]["correct"] or r==base[i] for i,r in rows.items())
            assert all(not r["charged"] or r[yes] or (base[i]["charged"] and not base[i][yes]) for i,r in rows.items())
            data.append([sum(v["correct"] for v in rows.values()),sum(v[yes] and bool(v["charged"]) for v in rows.values()),
                         sum(not v[yes] and bool(v["charged"]) for v in rows.values()),sum(len(v[contact]) for v in rows.values())])
        assert data==expected
        assert arms["cw"]=={**arms["u42"],"rows":{}} and arms["a"]==arms[KEY]
        report[label]=data
    return report


def reject():
    p=read("optional")
    records(p)
    r=p["arms"]
    assert not any(r[KEY]["delta"][k] for k in ("lost","protected","contacts","added"))
    more=r[KEY]["delta"]["more"]
    assert set(more)=={str(i)+"/seller" for i in (10,16,24)}
    assert all(b[0]-a[0]<=5 and b[1]-a[1]<=7 for a,b in more.values())
    for arm,loss in (("d",6),("f",3)):
        for k in (arm,KEY+arm):
            assert len(r[k]["delta"]["lost"])==loss
    for point in (16,24):
        key=str(point)+"/label"
        for k in ("f","acwf"):assert "wrong item" in r[k]["errors"][key]
    a=read("alternatives")["arms"]
    assert [len(a[k]["lost"]) for k in ("x","y","xy")]==[4,8,12]
    assert all(a[k]["clean"]==36 for k in (KEY,"x","y","xy"))
    assert all(not v["errors"] or a["u42"]["rows"][i]["errors"] for i,v in a[KEY]["rows"].items())
    return dict(failure_block=6,automatic_extraction=3,whitelist=4,cancellation=8,combined=12)


def controls():
    for n,count in (("grants",344),("unseen",64)):
        p=read(n)
        arms=p["arms"]
        assert sum(r["clean"] for r in arms[KEY]["groups"].values())==count
        for g,base in arms["u42"]["groups"].items():
            def rows(k):
                ids={**arms["u39"]["groups"][g]["refs"],**arms[k]["groups"][g]["refs"]}
                return {i:p["records"][h] for i,h in ids.items()}
            b=rows("u42")
            assert len(b)==base["cases"]
            for k in ARMS[1:]:
                a=rows(k)
                assert a.keys()==b.keys()
                assert all(a[t]["public"]==b[t]["public"] and not a[t]["errors"] for t in a)
    for name in ("reserve","matrix","interaction","endpoints"):
        p=read(name)["arms"]
        assert p["u42"]==read(name,OLD)["arms"]["svp"]
        assert {k:v for k,v in p[KEY].items() if k!="sha256"}=={k:v for k,v in p["u42"].items() if k!="sha256"}
    assert read("matrix")["arms"][KEY]["passed"]==3521
    assert read("reserve")["arms"][KEY]["cases"]==192
    p=read("preserve")["arms"][KEY]["groups"]
    assert sum(x["cases"] for x in p.values())==1318 and p==read("preserve",OLD)["arms"]["svp"]["groups"]
    for n in ("public-entry","extra"):
        z=read(n)["arms"]["combined"]
        prior=read(n,OLD)["arms"]["combined"]
        assert all(v==prior[k] for k,v in z.items() if isinstance(v,dict))
    u=read("union")
    assert u["seeds"]==sorted(set(read("paired")["seeds"]+read("paired",OLD)["seeds"]))
    assert sum(v["identical"] for v in read("paired")["paired"].values())==792
    assert sum(v["equal"] for v in u["paired"].values())==1056
    history={}
    for name in ("grid","past"):
        for k,r in read(name)["results"].items():
            t=r["totals"]
            assert t[KEY]==t["control"]==read(name,OLD)["results"][k]["totals"]["svp"]
            history[k]=[t[KEY][m] for m in ("cases","complete","wins","changed")]
    assert [sum(t) for t in zip(*history.values())]==[370,362,252,0]
    t=read("transfer")
    assert t["paid_file"]==H((F.parents[1]/"notes/race52-57-simulation-Codex/evidence.json.xz").read_bytes())
    for k,f in (("increment","v41-build"),("renewal","v42-build")):
        assert t[k]==H((HERE.parent/f/(k+"-Codex.json")).read_bytes())
    assert t["reports"][KEY]==t["reports"]["u42"]==read("transfer",OLD)["reports"]["svp"]
    return history


def audit():
    verify_source()
    files={p.name:H(p.read_bytes()) for p in sorted(HERE.glob("*-Codex.json")) if p.name!="audit-Codex.json"}
    assert len(files)==26
    return dict(selected=KEY,digest=PIN,submission=False,panels=panels(),strict=independent(),
                contacts=contacts(),rejected_losses=reject(),history=controls(),reports=files)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(audit(),indent=1))
    if "--release" in sys.argv:raise SystemExit("Residual unsafe paths. Submission blocked.")
