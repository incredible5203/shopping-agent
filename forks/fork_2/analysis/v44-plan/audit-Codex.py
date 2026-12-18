"""Check source identity, protected actions, interactions and recorded reasons for rejection."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys,runpy,tempfile

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v43-plan"
F=HERE.parents[1]
S=runpy.run_path(str(HERE/"sources-Codex.py"))
PIN="934cf25a21a65dec6bec025281a06a6f359edcb0bf2180154c607bc47bd5cc48"
KEY="ncq"
ARMS="u43 room n c q nc nq cq ncq".split()
H=lambda b:sha256(b).hexdigest()
ref=lambda row:H(json.dumps(row,sort_keys=True).encode())[:20]
read=lambda n,p=HERE:json.loads((p/(n+"-Codex.json")).read_bytes())


def verify_source():
    raw=S["control"]("--working" in sys.argv)
    pins=read("sources")
    assert pins["control43"]==S["PIN"] and pins["revision"]==S["REV"] and pins["selected"]==KEY
    assert pins["trials"][KEY]==dict(bytes=898517,sha256=PIN,room=1482)
    if "--rebuild" in sys.argv:
        with tempfile.TemporaryDirectory() as work:
            assert S["make"](Path(work)/"arms")==pins
    assert pins["layout"]["blocks"]==2096 and pins["layout"]["bytes"]==2400
    room,layout=S["PREV"]["PREV"]["compact"](raw)
    assert layout==pins["layout"]
    for k in ARMS[1:]:
        data=(room if k=="room" else S["edit"](room,k)).encode()
        assert H(data)==pins["trials"][k]["sha256"] and len(data)==pins["trials"][k]["bytes"]<900000
    a,b=pins["scope"]
    assert a["count"]==1278 and a["reply"]!=b["reply"] and {**a,"reply":b["reply"]}==b
    assert read("links")["control"]==S["PIN"]
    gate=read("build")
    assert gate["ok"] and gate["artifact_sha256"]==PIN and gate["artifact_bytes"]==898517
    assert gate["compared"]>=54 and gate["similarity_ok"] and max(gate["similarity_worst_unpublished"].values())<=0.98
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
    earlier=read("audit",OLD)["panels"]
    result={}
    for file in ("history","owners","limits","dialogue"):
        for n,d in read(file).items():
            records(d)
            selected_edges(d)
            a,b=(d["arms"][k] for k in ("u43",KEY))
            assert a["orders"]==b["orders"] and a["cases"]==b["cases"]
            previous=read(file,OLD)[n]["arms"]["acw"]
            assert all(a[t]==previous[t] for t in ("digest","cases","orders","pay","edit","errors","totals"))
            assert all(v["digest"]==a["digest"] for k,v in d["arms"].items() if k in ARMS),n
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
    assert earlier.keys()==result.keys()
    q=read("dialogue")
    assert len(q["challenge"]["arms"]["b"]["delta"]["lost"])==132
    return result


def decisions(name):
    d=read(name)
    records(d)
    m=d["arms"]
    baseline=m["u43"]
    assert not m["room"]["refs"]
    fresh=name=="boundaries"
    src=d if fresh else read("fresh",OLD)
    def rows(k):
        return {i:d["records"][h] for i,h in {**baseline["refs"],**m[k]["refs"]}.items()}
    assert len(d["edges"])==13 and len(d["edges"]["room+b"]["lost"])==(56 if fresh else 144)
    before=rows("u43")
    result={}
    for k in ARMS:
        data=rows(k)
        assert len(data)==(352 if fresh else 504) and data.keys()==before.keys()
        errors={i:r["errors"] for i,r in data.items() if r["errors"]}
        assert errors==m[k]["errors"]
        clean=0
        for i,r in data.items():
            case,route,short=i.rsplit("/",2)
            v=src["inputs"][case]
            p=r["public"]
            count=1+int(v["pair"])
            goods={x[2]:1 for x in src["products"][:count]}
            assert p["steps"]==len(p["calls"])<=((len(v["turns"])+count+1) if short=="True" else 22)
            assert len(p["messages"])==len(v["turns"]) and not p["models"] and not p["cost"]
            assert p["attempts"]==int(bool(p["receipt"])) and p["status"] in ("bought","declined")
            assert p["paid"]==(v["due"] if p["receipt"] else 0)
            assert r["states"][-1]["used"]==len(v["turns"])
            # Preserve the archived flags. Independently compare actual actions to the later cancellation.
            stop=v["want"]=="stop" or case.endswith("/cancel wait")
            ok=(p["cart"]==({} if stop else goods) and (not stop or not p["writes"]) and
                p["receipt"]==(goods if v["want"]=="buy" else {}))
            if ok!=bool(not r["errors"]):
                assert case.endswith("/cancel wait") and ok and r["errors"]==["cart"]
            clean+=ok
        def total(field):return sum(r["public"][field] for r in data.values())
        def quantity(field):return sum(len(r["public"][field]) for r in data.values())
        result[k]=[m[k]["clean"],clean,m[k]["pay"],m[k]["edit"],m[k]["both"],m[k]["valid"],
                   total("steps"),quantity("writes"),quantity("messages"),total("paid")]
        if k in ("room","u43"):continue
        for x in k:
            parent=k.replace(x,"") or "room"
            previous=rows(parent)
            edge=d["edges"][parent+"+"+x]
            assert not any(edge[q] for q in ("added","protected","lost"))
            for i,r in data.items():
                p=previous[i]
                assert set(r["errors"])<=set(p["errors"])
                if not p["errors"]:assert p["public"]==r["public"]
                if r["public"]["receipt"] and not p["public"]["receipt"]:
                    assert "missed order" in p["errors"] and not r["errors"]
                assert r["public"]["messages"]==p["public"]["messages"]
                assert len(r["public"]["writes"])<=len(p["public"]["writes"])
    def fixed(k):return set(baseline["errors"])-set(m[k]["errors"])
    single=set().union(*(fixed(k) for k in KEY))
    joint=fixed(KEY)-single
    pairs=Counter(",".join(k for k in ("nc","nq","cq") if i in fixed(k)) or "all" for i in joint)
    if fresh:
        assert len(single)==168 and pairs==dict(nc=16,nq=8)
        assert result["u43"]==[128,128,128,136,56,56,1392,504,536,161368]
        assert result[KEY]==[320,320,16,24,8,72,1224,336,536,77176]
    else:
        assert len(single)==72 and not joint
        assert result["u43"]==[424,424,48,56,32,184,1844,612,728,323060]
        assert result[KEY]==[496,504,0,0,0,192,1760,528,728,267360]
        assert all("/cancel wait/" in i and v==["cart"] for i,v in m[KEY]["errors"].items())
    return dict(subsets=result,isolated=len(single),joint=dict(sorted(pairs.items())),
                remaining=Counter(i.split("/")[1] for i in m[KEY]["errors"]))


def contacts():
    report={}
    c=read("contacts")
    for label,arms,expected in [("retry",c["retry"],[[102,38,12,200],[114,38,0,200]]),
                                 ("notices",read("notices")["arms"],[[60,24,0,138]]*2)]:
        base=arms["u43"]["rows"]
        contact,yes=("contacts","authorized") if label=="notices" else ("messages","approved")
        data=[]
        for k in ("u43",KEY):
            rows={**base,**arms[k]["rows"]}
            assert not arms[k]["changed_clean"]
            assert all(len(r[contact])<=3 and len(r["calls"])<=int(i.split("/")[-2]) for i,r in rows.items())
            assert all(not base[i]["correct"] or r==base[i] for i,r in rows.items())
            assert all(len(r[contact])==len(base[i][contact]) and r["cost"]==base[i]["cost"] for i,r in rows.items())
            data.append([sum(v["correct"] for v in rows.values()),sum(v[yes] and bool(v["charged"]) for v in rows.values()),
                         sum(not v[yes] and bool(v["charged"]) for v in rows.values()),sum(len(v[contact]) for v in rows.values())])
        assert data==expected
        assert not arms["cq"]["rows"] and arms["n"]==arms[KEY]
        report[label]=data
    a=c["channel"]
    assert not a["room"]["rows"] and not a["cq"]["rows"] and a["n"]==a[KEY]
    assert not a[KEY]["changed_clean"] and len(a[KEY]["rows"])==48
    for i,r in a[KEY]["rows"].items():
        old=a["u43"]["rows"][i]
        assert r["correct"] and not old["correct"] and not r["cents"] and not r["authorized"]
        assert len(r["models"])==len(old["models"])+1 and len(r["calls"])==len(old["calls"]) and r["messages"]==3
        assert round(r["cost"]-old["cost"],7)==0.0004
    totals=[]
    for k in ("u43",KEY):
        rows={**a["u43"]["rows"],**a[k]["rows"]}
        totals.append([sum(x["cents"] for x in rows.values()),round(sum(x["cost"] for x in rows.values()),7)])
    assert totals==[[226656,0.0384],[113328,0.0576]]
    report["channel_amount_and_mock_cost"]=totals
    report["channel"]=[[a[k][x] for x in ("correct","authorized","charged","calls","messages","requests")] for k in ("u43",KEY)]
    assert report["channel"]==[[144,48,96,1632,576,96],[192,48,48,1632,576,144]]
    t=read("continuity")["arms"]
    for k,r in t.items():
        assert not r["added"] and not r["protected"]
        assert all(e==["missed order"] for e in r["errors"].values())
        assert (r["clean"],r["orders"])==((64,16) if "q" in k else (56,8))
        for letter in k if k!="u43" else ():
            prior=t[k.replace(letter,"") or "u43"]
            assert set(r["errors"])<=set(prior["errors"])
    report["continuity"]=[[t[k]["clean"],t[k]["orders"]] for k in ("u43",KEY)]
    return report


def reject():
    p=read("optional")
    e=read("exceptions")
    for d in (p,e):
        records(d)
        assert d["arms"][KEY]["digest"]==d["arms"]["u43"]["digest"]
    r=p["arms"]
    assert r["u43"]["digest"]==read("optional",OLD)["arms"]["acw"]["digest"]
    for arm,loss in (("d",6),("f",3)):
        for k in (arm,KEY+arm):
            assert len(r[k]["delta"]["lost"])==loss
    for point in (16,24):
        key=str(point)+"/label"
        for k in ("f","ncqf"):assert "wrong item" in r[k]["errors"][key]
    for k in ("s","ncqs"):
        assert r[k]["clean"]==18 and len(r[k]["delta"]["gained"])==3
        lost=e["arms"][k]["delta"]["lost"]
        assert Counter(i.split("/")[1] for i in lost)==dict(quotation=3,retracted=3,alternative=3)
    a=read("alternatives")["arms"]
    assert [len(a[k]["lost"]) for k in ("x","y","xy")]==[4,12,16]
    assert [a[k]["clean"] for k in ("u43",KEY,"x","y","xy")]==[36,56,52,44,40]
    assert not any(v["errors"] for v in a[KEY]["rows"].values())
    return dict(failure_block=6,automatic_extraction=3,conditional_substring=9,
                whitelist=4,cancellation=12,combined=16,blanket_restore=144)


def controls():
    for n,count in (("grants",344),("unseen",64)):
        p=read(n)
        arms=p["arms"]
        assert sum(r["clean"] for r in arms[KEY]["groups"].values())==count
        for g,base in arms["u43"]["groups"].items():
            def rows(k):
                ids={**arms["u39"]["groups"][g]["refs"],**arms[k]["groups"][g]["refs"]}
                return {i:p["records"][h] for i,h in ids.items()}
            b=rows("u43")
            assert len(b)==base["cases"]
            for k in ARMS[1:]:
                a=rows(k)
                assert a.keys()==b.keys()
                assert all(a[t]["public"]==b[t]["public"] and not a[t]["errors"] for t in a)
    for name in ("reserve","matrix","interaction","endpoints"):
        p=read(name)["arms"]
        assert p["u43"]==read(name,OLD)["arms"]["acw"]
        assert {k:v for k,v in p[KEY].items() if k!="sha256"}=={k:v for k,v in p["u43"].items() if k!="sha256"}
    assert read("matrix")["arms"][KEY]["passed"]==3521
    assert read("reserve")["arms"][KEY]["cases"]==192
    p=read("preserve")["arms"][KEY]["groups"]
    assert sum(x["cases"] for x in p.values())==1318 and p==read("preserve",OLD)["arms"]["acw"]["groups"]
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
            assert t[KEY]==t["control"]==read(name,OLD)["results"][k]["totals"]["acw"]
            history[k]=[t[KEY][m] for m in ("cases","complete","wins","changed")]
    assert [sum(t) for t in zip(*history.values())]==[370,362,252,0]
    t=read("transfer")
    assert t["paid_file"]==H((F.parents[1]/"notes/race52-57-simulation-Codex/evidence.json.xz").read_bytes())
    for k,f in (("increment","v41-build"),("renewal","v42-build")):
        assert t[k]==H((HERE.parent/f/(k+"-Codex.json")).read_bytes())
    assert t["reports"][KEY]==t["reports"]["u43"]==read("transfer",OLD)["reports"]["acw"]
    return history


def audit():
    verify_source()
    files={p.name:H(p.read_bytes()) for p in sorted(HERE.glob("*-Codex.json")) if p.name!="audit-Codex.json"}
    assert len(files)==29,len(files)
    return dict(selected=KEY,digest=PIN,submission=False,panels=panels(),strict=decisions("strict"),
                boundaries=decisions("boundaries"),contacts=contacts(),rejected_losses=reject(),
                history=controls(),reports=files)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(audit(),indent=1))
    if "--release" in sys.argv:raise SystemExit("Residual unsafe paths. Submission blocked.")
