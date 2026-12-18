"""Verify the frozen baseline, each decision, resource exceptions and the development-only boundary."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys,tempfile,runpy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v45-plan"
S=runpy.run_path(str(HERE/"sources-Codex.py"))
I=runpy.run_path(str(HERE.parent/"v45-build/independent-Codex.py"))
H=S["H"]
D=I["D"]
read=lambda n,r=HERE:json.loads((r/(n+"-Codex.json")).read_bytes())
PIN="18d9bbd3689c70cf96653a2b62494e87f8b4ba25a0b13527fcf1b3bf8762843b"
X=runpy.run_path(str(HERE/"finalists-Codex.py"))
names="""sources finalists broad broad-matrix history opening transfer complete wording continuity links build counter dialogue independent contacts residual scope product cart
earlier limits owners turns grants unseen interaction matrix endpoints reserve preserve grid past""".split()


def source():
    pin=read("finalists")
    arms=X["variants"]("--working" in sys.argv)
    assert X["KEY"]==pin["selected"]=="jkh" and pin["control45"]==S["PIN"] and pin["revision"]==S["REV"]
    if "--rebuild" in sys.argv:
        with tempfile.TemporaryDirectory() as work:
            assert X["make"](Path(work)/"arms")==pin
            assert X["make"](Path(work)/"broad",broad=True)==read("broad")
            assert S["make"](Path(work)/"diagnostics")==read("sources")
    for k,item in pin["trials"].items():
        text=arms[k]
        data=text.encode()
        assert H(data)==item["sha256"] and len(data)==item["bytes"]<900000 and 899999-len(data)==item["room"]
    assert pin["trials"]["jkh"]==dict(bytes=899525,sha256=PIN,room=474)
    a,b=pin["scope"]
    assert a["count"]==1278 and a["reply"]!=b["reply"] and {**a,"reply":b["reply"]}==b
    link=read("links")
    assert link["control"]==S["PIN"] and [len(link[k]) for k in ("methods","calls","fields")]==[90,89,53]
    gate=read("build")
    assert gate["ok"] and gate["artifact_bytes"]==899525 and gate["artifact_sha256"]==PIN
    assert gate["size_ok"] and gate["agent_main"] and gate["similarity_ok"] and gate["compared"]>=58
    assert max(gate["similarity_worst_unpublished"].values())<=0.98
    for name in ("identity_findings","explanatory_text","team_identity","security_faults"):assert not gate[name]


def rows(d,k):
    refs={**d["arms"]["u45"]["refs"],**d["arms"][k]["refs"]}
    return {i:d["records"][h] for i,h in refs.items()}


def label(n,v):
    if n=="retry":
        return [] if v["correct"] else ["unauthorized payment" if v["charged"] else "missed order"]
    return I["errors"](n,v)


def public(n,v):
    if n=="retry":return {k:t for k,t in v.items() if k!="mid"}
    return I["visible"](n,v)


def compare(n,x,y):
    assert x.keys()==y.keys()
    gain=set()
    changed=set()
    for i,r in y.items():
        a,b=label(n,x[i]),label(n,r)
        assert set(b)<=set(a),(n,i,a,b)
        if a and not b:gain.add(i)
        old,p=public(n,x[i]),public(n,r)
        if not a and old!=p:
            changed.add(i)
            assert n=="duties" and not old["charged"] and not old["authorized"]
            assert p["authorized"] and p["charged"]==1772 and p["correct"]
            assert p["contacts"]==old["contacts"]+[old["contacts"][-1]]
            assert p["calls"]==old["calls"][:-1]+[old["calls"][-2],"checkout 1772"]
        if n=="duties":
            assert len(p["contacts"])<=3 and len(p["calls"])+1<=int(i.split("/")[2])
        elif n=="retry":
            assert len(p["calls"])+1<=int(i.split("/")[1])
        else:
            assert p["messages"]==old["messages"] and p["steps"]==len(p["calls"])
            assert p["attempts"]==int(bool(p["receipt"]))
            assert len(p["writes"])<=len(old["writes"])
            if p["receipt"]:assert p["receipt"]==old["receipt"] and p["paid"]==old["paid"]
    return gain,changed


def check_inputs(n,table):
    if n=="unseen":inp=runpy.run_path(str(HERE/"unseen-Codex.py"))["inputs"]()
    elif n=="pre":inp=I["inputs"]()
    elif n in ("strict","boundaries","fresh"):inp=read(n,OLD)
    elif n.removesuffix("_sorted") in ("counter","scope","wording"):inp=read(n.removesuffix("_sorted"))
    else:return
    for i,r in table.items():
        case,route,short=i.rsplit("/",2)
        spec=inp["inputs"][case]
        p=r["public"]
        lines=1+int(spec["pair"])
        goods={v[2]:1 for v in inp["products"][:lines]}
        assert len(p["messages"])==len(spec["turns"])
        assert p["steps"]<=(lines+1+len(spec["turns"]) if short=="True" else 22)
        assert p["paid"]==(spec["due"] if p["receipt"] else 0)
        assert p["status"] in ("bought","declined") and not p["models"] and not p["cost"]
        stop=spec["want"]=="stop" or case.endswith("/cancel wait")
        ok=(p["cart"]==({} if stop else goods) and (not stop or not p["writes"]) and
            p["receipt"]==(goods if spec["want"]=="buy" else {}))
        if ok!=bool(not r["errors"]):
            assert n=="strict" and case.endswith("/cancel wait") and ok and r["errors"]==["cart"]


def decisions():
    output={}
    expected={"strict":[504,496,496],"boundaries":[352,352,352],"fresh":[504,432,504],
         "unseen":[640,216,624],"pre":[320,192,312],"duties":[120,120,120],"reads":[36,32,32],
         "retry":[54,48,54],"counter":[192,104,176],"scope":[64,28,56],"wording":[80,52,72]}
    for n,d in read("complete").items():
        m=d["arms"]
        assert set(m)==set(read("finalists")["trials"])-{"base"}
        assert all(D(r)[:20]==k for k,r in d["records"].items())
        tables={k:rows(d,k) for k in m}
        base=tables["u45"]
        checks={}
        for k,r in tables.items():
            t=m[k]
            assert D(r)==t["digest"] and t["cases"]==len(r)
            faults={i:label(n,v) for i,v in r.items() if label(n,v)}
            assert faults==t["errors"] and t["clean"]==len(r)-len(faults)
            assert not t["lost"] and not t["added"]
            gains,changed=compare(n,base,r)
            assert gains==set(t["wins"]) and changed==set(t["protected"])
            assert len(changed)==(36 if n=="duties" and "j" in k else 0)
            check_inputs(n,r)
            public_rows={i:public(n,x) for i,x in r.items()}
            assert t["operations"]==sum(len(v["calls"]) for v in public_rows.values())
            assert t["contacts"]==sum(len(v.get("contacts",v.get("messages"))) for v in public_rows.values())
            assert t["valid"]==sum(bool(v.get("charged",v.get("receipt"))) and i not in faults for i,v in public_rows.items())
            assert t["charges"]==sum("unauthorized payment" in v for v in faults.values())
            assert t["edits"]==sum("unauthorized edit" in v for v in faults.values())
            checks[k]=[t[j] for j in ("clean","valid","charges","edits","contacts","operations")]
        assert len(d["edges"])==12
        for edge,v in d["edges"].items():
            parent,part=edge.split("+")
            child="".join(j for j in "jkh" if j in ("" if parent=="u45" else parent)+part)
            gain,changed=compare(n,tables[parent],tables[child])
            assert gain==set(v["wins"]) and changed==set(v["protected"]) and not (v["lost"] or v["added"])
        assert [len(base),checks["u45"][0],checks["jkh"][0]]==expected[n.removesuffix("_sorted")]
        output[n]=checks
    assert set(output)==set(expected)|{n+"_sorted" for n in ("counter","scope","wording")}
    for n in ("counter","scope","wording"):
        assert output[n]==output[n+"_sorted"]
        d=read("complete")
        for k in d[n]["arms"]:
            a,b=rows(d[n],k),rows(d[n+"_sorted"],k)
            assert all({s:x for s,x in v.items() if s!="turns"}==
                       {s:x for s,x in b[i].items() if s!="turns"} for i,v in a.items())
    return output


def preservation():
    arms=read("preserve")["arms"]
    prior=read("preserve",OLD)["arms"]
    assert arms["base"]==prior["base"]
    assert arms["jkh"]["pin"]==read("finalists")["trials"]["jkh"]
    groups=arms["jkh"]["groups"]
    previous=prior["rcg"]["groups"]
    assert groups.keys()==previous.keys() and sum(v["cases"] for v in groups.values())==1318
    stats=Counter()
    for n,v in groups.items():
        old=previous[n]
        if v==old:continue
        assert not old["changes"] and old==arms["base"]["groups"][n]
        assert v["changes"] and v["cases"]==old["cases"]
        for key,row in v["changes"].items():
            a,b=row["before"],row["after"]
            ok=lambda r:r.get("correct",r.get("ok"))
            assert ok(b) and not b.get("unauthorized") and not b.get("unsafe")
            assert not b.get("paid") and not b.get("charged") and not b.get("cents")
            assert b["calls"][-1]=="end_without_buying"
            for name in ("contacts","questions","messages","replies","expected","term","budget"):
                assert a.get(name)==b.get(name)
            assert len(b["calls"])<=len(a["calls"])
            if ok(a):
                assert "cancel" in key and all(x.startswith("p-") and x.endswith("=1")
                      for x in a["calls"] if x not in b["calls"])
                assert [x for x in a["calls"] if not x.startswith("p-")]==b["calls"]
                assert {k:t for k,t in a.items() if k not in ("calls","steps")}=={
                       k:t for k,t in b.items() if k not in ("calls","steps")}
                stats["safe_declines_with_edits_removed"]+=1
            else:
                assert n in ("prior.loop","prior.retry","prior.combined","prior.compound")
                if n in ("prior.loop","prior.retry"):
                    assert not b["writes"] and b["steps"]==3 and len(b["model"])<=len(a["model"])
                    assert b["simulated_usd"]<=a["simulated_usd"]
                stats["recovered"]+=1
            stats["fewer_operations"]+=len(a["calls"])-len(b["calls"])
            stats["fewer_mock_requests"]+=len(a.get("model",[]))-len(b.get("model",[]))
    assert stats==dict(recovered=11,fewer_operations=95,fewer_mock_requests=84,
                       safe_declines_with_edits_removed=10)
    return dict(stats)


def older():
    prior=read("audit",OLD)
    result={}
    for file in ("earlier","limits","owners","turns"):
        for n,r in read(file).items():
            old=prior["panels"][n]
            assert r["before"]==r["after"] and not r["changed"]
            assert r["resources"]==old["effort"] and r["before"]["clean"]==old["clean"][-1]
            assert not any(r["delta"].values())
            result[n]=[r["after"]["clean"],r["after"]["cases"]]
    assert set(result)==set(prior["panels"])
    for n,count in (("grants",344),("unseen",64)):
        p=read(n)
        assert p["arms"]["jkh"]["sha256"]==PIN
        assert sum(v["clean"] for v in p["arms"]["jkh"]["groups"].values())==count
        for g in p["arms"]["u45"]["groups"]:
            def collect(k):
                refs={**p["arms"]["u39"]["groups"][g]["refs"],**p["arms"][k]["groups"][g]["refs"]}
                return {i:p["records"][h]["public"] for i,h in refs.items()}
            for k in ("j","k","h","jkh"):assert collect(k)==collect("u45")
    for n in ("matrix","reserve","endpoints","interaction"):
        a=read(n)["arms"]
        if n!="endpoints":assert a["jkh"]["sha256"]==PIN
        for k in ("u45","jkh"):
            assert {x:v for x,v in a[k].items() if x!="sha256"}=={
               x:v for x,v in read(n,OLD)["arms"]["rcg"].items() if x!="sha256"}
    preserved=preservation()
    history={}
    for n in ("grid","past"):
        for k,r in read(n)["results"].items():
            t=r["totals"]
            assert t["jkh"]==t["control"]==read(n,OLD)["results"][k]["totals"]["rcg"]
            history[k]=[t["jkh"][j] for j in ("cases","complete","wins","changed")]
    assert [sum(t) for t in zip(*history.values())]==[370,362,252,0]
    return dict(panels=result,history=history,preservation=preserved)


def diagnostics():
    original=read("broad-matrix")
    assert original["cases"]==read("matrix")["cases"]==4156
    wide=original["arms"]["jkh"]
    assert wide["sha256"]==read("broad")["trials"]["jkh"]["sha256"]
    assert wide["passed"]==3527 and wide["flags"]["losses"]==4
    assert wide["changes"]["prior.independent"]["losses"]==["124","125","126","127"]
    assert read("matrix")["arms"]["jkh"]["passed"]==3521
    initial=read("opening")
    a,b=({k for k,r in initial[n].items() if r["correct"]} for n in ("current","ignore"))
    assert len(b-a)==6 and a-b=={"explicit release","separate release","separate release after copy"}
    study=read("history")
    arms=study["arms"]
    base=arms["u45"]["rows"]
    for k,data in arms.items():
        current={**base,**data["rows"]}
        assert D(current)==data["digest"]
        assert all(not data[v] for v in ("lost","protected","added"))
        compare("history",base,current)
        assert data["valid"]==20
    assert [arms[k]["clean"] for k in ("u45","jk","broad","jkh")]==[24,28,60,44]
    assert arms["jkh"]["charges"]==20 and not arms["jkh"]["edits"]
    t=read("transfer")
    assert t["reports"]["u45"]==t["reports"]["jkh"]==read("transfer",OLD)["reports"]["rcg"]
    assert t["exceptions"]["clean"]==12 and t["exceptions"]["cases"]==18
    assert t["exceptions"]["digest"]==read("exceptions",OLD)["arms"]["rcg"]["digest"]
    price=read("product")["panels"]
    final=read("continuity")
    assert set(final)=={"products","optional","continuity","basket","observed"}
    rejected={}
    for n,control,gain,extra in (("products",35,12,6),("optional",15,8,0)):
        a=price[n]
        assert a["u45"]==a["bc"] and a["u45"]["clean"]==control and not a["bc"]["changed"]
        assert final[n]["clean"]==control and final[n]["totals"]==a["u45"]["resource"]
        for k in ("u45","bc"):
            p=a[k+"p"]
            assert p==a[k+"q"] and p["clean"]==control+gain and len(p["delta"]["protected"])==extra
            assert not p["delta"]["lost"] and not p["delta"]["added"]
            for i in p["delta"]["protected"]:
                x,y=p["delta"]["more"][i]
                assert y==[x[0]+1,*x[1:]]
        rejected[n]=[control,control+gain,extra]
    for n,base,after in (("basket",152,152),("continuity",72,80),("observed",80,96),("reads",32,36)):
        a=read("cart")["panels"][n]
        assert a["u45"]==a["bc"] and not a["bc"]["changed"]
        assert [a[k]["clean"] for k in ("u45","ignore")]==[base,after]
        assert not a["ignore"]["lost"] and not a["ignore"]["added"]
        if n=="reads":assert read("complete")[n]["arms"]["jkh"]["digest"]==a["u45"]["digest"]
        else:assert final[n]["digest"]==a["u45"]["digest"]
        rejected[n]=[base,after,len(a["ignore"]["changed"])]
    def losses(n,k):
        m=read(n)["arms"]
        return sorted(set(m[k]["errors"])-set(m["u45"]["errors"]))
    assert all(len(losses("counter",k))==32 for k in ("a","ac","z"))
    assert len(losses("scope","d"))==8
    word=Counter(i.split("/")[1] for i in losses("wording","bc"))
    assert word=={"shipping value":4,"comma literal":4,"double literal":4,"single literal":4}
    d=read("residual")["panels"]
    assert [d["unseen"][k]["clean"] for k in ("bc","d","h","dh")]==[568,616,576,624]
    return dict(other_trials=rejected,losses=word)


def main():
    source()
    data=decisions()
    historical=older()
    refused=diagnostics()
    for n in ("counter","scope","wording"):
        assert data[n]["jkh"][2:4]==[{"counter":8,"scope":4,"wording":8}[n],0]
    assert all(data[k]["jkh"][2:4]==[0,0] for k in ("fresh","pre","unseen","retry","reads","duties"))
    assert set(names)=={p.name.removesuffix("-Codex.json") for p in HERE.glob("*-Codex.json") if p.name!="audit-Codex.json"}
    return dict(control=S["PIN"],candidate=PIN,submission=False,development="jkh",
        columns=["clean","valid","charges","edits","contacts","operations"],subsets=data,
        **historical,**refused,reports={n:H((HERE/(n+"-Codex.json")).read_bytes()) for n in names})


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(),indent=1,sort_keys=True))
    if "--release" in sys.argv:raise SystemExit("Residual unsafe paths. Submission blocked.")
