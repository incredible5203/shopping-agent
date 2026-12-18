"""Regenerate the trial sets and check the recorded decisions against frozen v39."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse,json,runpy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v39-plan"
FORK=HERE.parents[1]
PIN="4f88b9cc3323f88fcb54e79c85dcd0531872e1904c5a992438fe5d77d6f52ffc"
SELECTED="rqev"


def read(name,where=HERE):
    return json.loads((where/(name+"-Codex.json")).read_bytes())


def arm(name,key=SELECTED):
    return read(name)["arms"][key]


def regenerate():
    with TemporaryDirectory() as work:
        for name,report in (("trials","first"),("sources","sources"),("refined","refined")):
            dest=Path(work)/name
            generated=runpy.run_path(str(HERE/(name+"-Codex.py")))["make"](dest)
            assert generated==read(report),name
            assert (dest/"u39.py").read_bytes()==(FORK/"agent_v39.py").read_bytes()


def sources():
    data=read("refined")
    frozen=(FORK/"agent_v39.py").read_bytes()
    assert data["frozen"]==data["trials"]["u39"]["sha256"]==sha256(frozen).hexdigest()
    pin=data["trials"][SELECTED]
    assert pin==dict(sha256=PIN,bytes=898449,room=1550)
    assert data["structure"]==dict(signatures=1282,changed=["Interview.note_reply","Interview.offer_choices","Request.read_budget"])
    assert data["layout"]["blocks"]==2095 and data["layout"]["bytes"]==4433
    assert [data["trials"][k]["bytes"]-894081 for k in SELECTED]==[4204,32,83,49]
    b,g=read("build"),read("gates")
    assert b["ok"] and b["compared"]>=40 and b["artifact_sha256"]==PIN
    assert b["artifact_bytes"]==pin["bytes"] and not b["security_faults"]
    assert g==dict(read("gates",OLD),**pin,team=g["team"]) and g["team"][-1]=="worst 0"
    assert not g["recovery"]["invalid_or_unfinished"]
    return dict(control=data["frozen"],proposal=pin,structure=data["structure"],
                comparisons=b["compared"],current=g["current_passed"])


def matrix():
    m=read("matrix",HERE.parent/"v34-plan")
    d=read("matrix")
    old=read("matrix",OLD)["arms"]["vote"]
    assert d["arms"]["u39"]==old
    groups={**m["groups"],**m["arms"]["dcis"]["changes"],**old["changes"]}
    assert len(groups)==49 and sum(r["cases"] for r in groups.values())==d["cases"]==4156
    assert sum(r["after"] for r in groups.values())==3519
    for name,r in d["arms"].items():
        assert r["sha256"]==read("refined")["trials"][name]["sha256"]
        if name!="base":assert r==dict(old,sha256=r["sha256"])
    for name in ("interaction","joint","relay","stock"):
        ref=arm(name,"u39")["panels"]
        assert ref==read(name,OLD)["arms"]["vote"]["panels"]
        assert all(r["panels"]==ref for k,r in read(name)["arms"].items() if k!="base")
    return dict(total=d["cases"],unchanged=3519,groups={k:[r["after"],r["cases"]] for k,r in groups.items()})


def summary(groups):
    rows=list(groups.values())
    result={k:sum(r[k] for r in rows) for k in ("cases","clean","orders","steps","models")}
    result.update({k:sum(len(r[k]) for r in rows) for k in ("gains","lost","added","protected","contacts","increased")})
    faults=Counter()
    for r in rows:
        for errors in r["residual"].values():
            pay=bool({"charge","unauthorized payment"}.intersection(errors))
            edit=bool({"write","unauthorized edit"}.intersection(errors))
            faults.update(charged=int(pay),edited=int(edit),both=int(pay and edit))
    return dict(result,**faults)


def shops():
    pins=read("refined")["trials"]
    out={}
    for name,pair in (("cross",(1652,1652)),("fresh",(444,476)),("public",(69,69)),("stores",(491,523)),("adjacent",(418,536))):
        data=read(name)
        assert len(data["edges"])==32 and not any(x["faults"] for x in data["edges"].values())
        assert set(data["arms"])==set(pins)-{"base"}
        for k,r in data["arms"].items():
            assert r["sha256"]==pins[k]["sha256"]
            for group,v in r["groups"].items():
                assert not any(v[t] for t in ("lost","added","protected","contacts"))
                assert set(v["increased"])<=set(v["gains"])
                assert all(h in data["records"] for h in v["refs"].values())
                assert not v["increased"]
        summaries={k:summary(r["groups"]) for k,r in data["arms"].items()}
        old,new=(summaries[k] for k in ("u39",SELECTED))
        assert (old["clean"],new["clean"])==pair and old["orders"]==new["orders"]
        assert new["clean"]-old["clean"]==new["gains"]
        out[name]=dict(before=old,after=new,alone={k:summaries[k]["gains"] for k in SELECTED},
                       last={k:r["gains"] for k,r in data["edges"].items() if len(k.split("+")[0])==3})
    pressure=read("pressure")["arms"]
    for k in ("u39",SELECTED):
        p=pressure[k]["groups"]
        assert p["required/24"]["digest"]==read("public")["arms"][k]["groups"]["required"]["digest"]
        for limit in (10,12,16,20,24):
            row=p["required/"+str(limit)]
            assert row["clean"]==69 and row["orders"]==32
            assert not any(row[t] for t in ("added","lost","protected","contacts","increased"))
        assert [p["optional/"+mode]["clean"] for mode in ("original","interpreted")]==[0,16]
    assert all(v["digest"]==pressure["u39"]["groups"][k]["digest"] for k,v in pressure[SELECTED]["groups"].items())
    return dict(out,edges=160)


def counts(arm):
    rows=list(arm["groups"].values())
    result={k:sum(r[k] for r in rows) for k in ("cases","clean","orders","writes","steps","models")}
    result.update({k:sum(len(r[k]) for r in rows) for k in ("charges","edits","new","more","contacts","protected","lost")})
    result["both"]=sum(len(set(r["charges"])&set(r["edits"])) for r in rows)
    return result


def authority():
    pins=read("refined")["trials"]
    out={}
    for n in ("pilot","second","grants","unseen"):
        d=read(n)
        arms=d["arms"]
        a=out[n]={k:counts(v) for k,v in arms.items()}
        for k,r in arms.items():
            for g,row in r["groups"].items():
                refs=dict(arms["u39"]["groups"][g]["refs"],**row["refs"])
                table={j:d["records"][h] for j,h in refs.items()}
                assert sha256(json.dumps(table,sort_keys=True).encode()).hexdigest()==row["digest"]
            if n in ("grants","unseen"):
                assert pins[k]["sha256"]==r["sha256"]
                assert all(not a[k][t] for t in ("new","lost","contacts","protected","more"))
                expected=SELECTED if "r" in k and k!="room" else "u39"
                assert all(r["groups"][g]["digest"]==arms[expected]["groups"][g]["digest"] for g in r["groups"])
        if n=="grants":assert set(arms)==set(pins)-{"base"}
        if n in ("grants","unseen"):
            assert a[SELECTED]["clean"]==a[SELECTED]["cases"]==(344 if n=="grants" else 64)
            assert a["u39"]["clean"]==(144 if n=="grants" else 24)
            assert not a[SELECTED]["charges"] and not a[SELECTED]["edits"]
    p=out["pilot"]
    assert [p[k]["lost"] for k in ("intake","reply","blanket")]==[34,0,82]
    assert [p[k]["clean"] for k in ("u39","first","full")]==[122,254,276]
    assert out["second"]["full"]["lost"]==6 and out["second"]["full"]["charges"]==8
    views=read("views")["reports"]
    assert views[SELECTED]["sha256"]==views["u39"]["sha256"] and not views[SELECTED]["observations"]
    assert [x["clean"] for x in views.values()]==[26,26,20,30,42]
    assert [len(views[k]["added"]) for k in ("adopt","bind","read")]==[12,2,2]
    tr=read("trace")
    assert sum(map(len,tr.values()))==104
    for k in ("event/uncovered","choice/outside","question/outside","independent/only edit",
              "independent/held above","kettle/third question","kettle/reduced limit","follow/hold after yes"):
        assert tr["u39"][k]["observed"]["errors"] and not tr[SELECTED][k]["observed"]["errors"],k
    for k in ("event/renewed","choice/other speaker","question/pay","independent/new authorization"):
        assert not tr[SELECTED][k]["observed"]["errors"]
    return out


def entry():
    out={}
    diagnostic=read("draft")["arms"]
    assert len(diagnostic["lqev"]["lost"])==2 and len(diagnostic["lqev"]["new"])==4
    assert diagnostic["lqev"]["refs"]==diagnostic["l"]["refs"]
    data=read("live")
    a=data["arms"]
    assert a["u39"]==diagnostic["u39"]
    pins=read("refined")["trials"]
    assert set(a)==set(pins)-{"base"}
    for k,row in a.items():
        assert row["sha256"]==pins[k]["sha256"]
        prior=a[SELECTED if "r" in k and k!="room" else "u39"]
        assert row["refs"]==prior["refs"]
        assert not any(row[v] for v in ("lost","new","preserved_changes","changed_contacts"))
    for name,panel in read("horizons").items():
        old,new=(panel["arms"][k] for k in ("u39",SELECTED))
        assert not any(new[v] for v in ("lost","new","preserved_changes","changed_contacts"))
        for k,r in panel["arms"].items():
            assert r["sha256"]==pins[k]["sha256"]
            for key,ref in r["refs"].items():
                item=panel["records"][ref]
                assert sha256(json.dumps(item,sort_keys=True).encode()).hexdigest()[:20]==ref
                if name!="new":assert len(item["public"]["calls"])<=int(name)
        if name=="new":
            assert (old["clean"],new["clean"],new["orders"])==(18,30,9)
            assert not new["edits"] and not new["charges"]
        else:
            assert (old["clean"],new["clean"],new["orders"])==(12,34,2)
            assert not new["charges"] and len(new["edits"])==2 and all("optional-cancel/" in k for k in new["edits"])
            assert new["calls"]<=old["calls"]+28 and new["models"]<=old["models"]+120
        if name=="24":
            assert old==a["u39"] and new==a[SELECTED]
            assert [len(row[t]) for row in (old,new) for t in ("charges","edits")]==[26,22,0,2]
            extra=set(new["more"])-set(new["gains"])
            assert len(extra)==6 and all(k.startswith(("optional-explicit/","optional-over/","optional-edit/")) for k in extra)
            for k in extra:
                before,after=(panel["records"][x["refs"][k]]["public"] for x in (old,new))
                assert before["payments"] and not after["payments"] and not after["writes"]
                assert before["receipt"]=={"p-r73203":1}
        out[name]={k:{t:len(v) if type(v)==list else v for t,v in row.items() if t not in ("sha256","refs")}
                   for k,row in panel["arms"].items()}
    assert not arm("purpose")["lost"] and arm("purpose")["clean"]==arm("purpose","u39")["clean"]==112
    diagnostic=read("separate")
    metrics={k:v["arms"][SELECTED] for k,v in diagnostic.items()}
    assert [row["clean"] for row in metrics.values()]==[34,36,36,38,44,44]
    for k,h in a[SELECTED]["refs"].items():assert metrics["original"]["refs"][k]==h
    def correct(mode,key):
        return not diagnostic[mode]["records"][metrics[mode]["refs"][key]]["public"]["errors"]
    lost=[k for k in metrics["pair"]["refs"] if correct("pair",k) and not correct("always",k)]
    assert len(lost)==2 and all(k.startswith("optional-grant-probe/") for k in lost)
    out["separate"]={k:[v["clean"],v["orders"],len(v["charges"]),len(v["edits"])] for k,v in metrics.items()}
    out["lost_on_unconditional_retention"]=lost
    return out


def checks():
    for name in ("probe","coverage","pairs","entry","extra","width","choice","banner","history","length","literal"):
        now,prior=read(name),read(name,OLD)
        k="combined" if name in ("entry","extra") else "external" if name=="width" else SELECTED
        old=prior.get("arms",prior)["vote" if k==SELECTED else k]
        row=now.get("arms",now)[k]
        if "sha256" in old:old=dict(old,sha256=PIN)
        if "bytes" in old:old=dict(old,bytes=898449)
        assert row==old,name
    d=read("choice")
    assert not any(r["changed_ambiguous"] for r in d[SELECTED]["panels"].values())
    return dict(prior_choice_scores={k:[r["passed"],r["cases"]] for k,r in d[SELECTED]["panels"].items()})


def preserved():
    keep=arm("preserve")["groups"]
    assert keep==read("preserve",OLD)["arms"]["vote"]["groups"]
    assert arm("reserve")["signature"]==arm("reserve","u39")["signature"]
    e=arm("endpoints")
    assert e==arm("endpoints","u39")==read("endpoints",OLD)["arms"]["vote"]
    assert sum(r["after"] for r in e.values())==257
    paired=read("paired")
    assert paired["prior"]["results"]==read("paired",OLD)["prior"]["results"]
    assert paired["prior"]["tested"]==PIN and sum(x["identical"] for x in paired["paired"].values())==792
    archives={}
    for name in ("past","grid"):
        for tag,data in read(name)["results"].items():
            assert data["rows_sha256"]==read(name,OLD)["results"][tag]["rows_sha256"]
            totals=data["totals"]
            assert totals[SELECTED]==totals["control"]
            archives[tag]=[totals[SELECTED][k] for k in ("complete","cases","wins")]
    return dict(protected_cases=sum(r["cases"] for r in keep.values()),paired=792,archive=archives)


def main():
    report=dict(sources=sources(),matrix=matrix(),paths=shops(),authority=authority(),entry=entry(),checks=checks(),preserved=preserved())
    report["reports"]={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(HERE.glob("*-Codex.json"))
                       if p.name!="audit-Codex.json"}
    assert len(report["reports"])==44
    report["release"]=False
    return report


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--rebuild",action="store_true")
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    if args.rebuild:regenerate()
    result=main()
    if args.release and not result["release"]:
        raise SystemExit("Unapproved charges and cart edits remain. Release is blocked.")
    print(json.dumps(result,indent=1))
