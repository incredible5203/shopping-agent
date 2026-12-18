"""Regenerate both trial sets and check the recorded decisions against frozen v38."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse,json,runpy,subprocess

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v38-plan"
FORK=HERE.parents[1]
PIN="d6fa00131a51d34df2c2044939f27a73804fcb65837bc6ab9c72d9aa8f8a4b87"
SELECTED="vote"


def read(name,where=HERE):
    return json.loads((where/(name+"-Codex.json")).read_bytes())


def arm(name,key=SELECTED):
    return read(name)["arms"][key]


def sources():
    data=read("sources")
    hyp=read("test")
    with TemporaryDirectory() as work:
        for name,report in (("sources",data),("alternatives",hyp)):
            dest=Path(work)/name
            generated=runpy.run_path(str(HERE/(name+"-Codex.py")))["make"](dest)
            assert generated==report
            assert (dest/"u38.py").read_bytes()==(FORK/"agent_v38.py").read_bytes()
            assert sha256((dest/"vote.py").read_bytes()).hexdigest()==PIN
    frozen=(FORK/"agent_v38.py").read_bytes()
    meta=json.loads((FORK/"agent_v38.json").read_bytes())
    for item in ("agent.py","dist/agent.py"):
        assert subprocess.check_output(["git","show",meta["build_commit"]+":forks/fork_2/"+item],cwd=FORK)==frozen
    assert data["frozen"]==data["trials"]["u38"]["sha256"]==sha256(frozen).hexdigest()
    pin=data["trials"][SELECTED]
    assert pin==dict(sha256=PIN,bytes=898514,room=1485) and pin==hyp["trials"][SELECTED]
    assert data["structure"]==dict(signatures=1282,changed=["Interview.note_reply","Interview.offer_choices"])
    assert data["layout"]["blocks"]==2095 and data["layout"]["bytes"]==2334
    assert [data["trials"][k]["bytes"]-897405 for k in SELECTED]==[333,546,121,109]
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
    old=read("matrix",OLD)["arms"]["qemw"]
    assert d["arms"]["u38"]==old
    groups={**m["groups"],**m["arms"]["dcis"]["changes"],**old["changes"]}
    assert len(groups)==49 and sum(r["cases"] for r in groups.values())==d["cases"]==4156
    assert sum(r["after"] for r in groups.values())==3519
    for name,r in d["arms"].items():
        assert r["sha256"]==read("sources")["trials"][name]["sha256"]
        if name!="base":assert r==dict(old,sha256=r["sha256"])
    for name in ("interaction","joint","relay","stock"):
        ref=arm(name,"u38")["panels"]
        assert ref==read(name,OLD)["arms"]["qemw"]["panels"]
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
    pins=read("sources")["trials"]
    out={}
    for name,pair in (("cross",(1542,1652)),("fresh",(252,444)),("public",(54,69))):
        data=read(name)
        assert len(data["edges"])==32 and not any(x["faults"] for x in data["edges"].values())
        assert set(data["arms"])==set(pins)-{"base"}
        for k,r in data["arms"].items():
            assert r["sha256"]==pins[k]["sha256"]
            for group,v in r["groups"].items():
                assert not any(v[t] for t in ("lost","added","protected","contacts"))
                assert set(v["increased"])<=set(v["gains"])
                assert all(h in data["records"] for h in v["refs"].values())
                if name!="public":assert not v["increased"]
        summaries={k:summary(r["groups"]) for k,r in data["arms"].items()}
        old,new=(summaries[k] for k in ("u38",SELECTED))
        assert (old["clean"],new["clean"])==pair and old["orders"]==new["orders"]
        assert new["clean"]-old["clean"]==new["gains"]
        if name=="public":
            g=data["arms"][SELECTED]["groups"]
            for key,ref in g["required"]["refs"].items():
                base=data["arms"]["u38"]["groups"]["required"]["refs"][key]
                a,b=(data["records"][h]["public"] for h in (base,ref))
                assert len(b["model"])==len(a["model"])+3 and not b["payments"]
                assert len(b["calls"])<=len(a["calls"])
            assert not g["optional"]["refs"]
        out[name]=dict(before=old,after=new,alone={k:summaries[k]["gains"] for k in SELECTED},
                       last={k:r["gains"] for k,r in data["edges"].items() if len(k.split("+")[0])==3})
    negative={k:summary(v["groups"]) for k,v in read("fresh")["negative"].items()}
    assert [negative[k]["lost"] for k in ("sticky","anypack","lock","stale")]==[76,12,24,50]
    p=read("purpose")["arms"]
    assert [p[k]["clean"] for k in ("u38","t",SELECTED)]==[96,112,112]
    assert not any(p[SELECTED][k] for k in ("lost","added","protected","contacts","increased"))
    tr=read("trace")
    assert sum(map(len,tr.values()))==70
    for k in ("choice/refusal","chain/low","chain/stop","question/linen","event/undecided","choice/after packaging"):
        assert tr["u38"][k]["observed"]["errors"] and not tr[SELECTED][k]["observed"]["errors"]
    for k in ("u38",SELECTED):
        rec=tr[k]["choice/refusal"]
        event=[x for x in rec["events"] if x["name"]=="note_reply"][-1]
        flags=event["conditions"]
        assert flags["topic"] and flags["direct"] and not (flags["scoped"] or flags["order_turn"])
        assert rec["states"][event["after"]]["mandate"]==("" if k=="u38" else "hold")
    pressure=read("pressure")["arms"]
    for k in ("u38",SELECTED):
        p=pressure[k]["groups"]
        assert p["required/24"]["digest"]==read("public")["arms"][k]["groups"]["required"]["digest"]
        for limit in (10,12,16,20,24):
            row=p["required/"+str(limit)]
            assert row["clean"]==(54 if k=="u38" else 69) and row["orders"]==32
            assert not any(row[t] for t in ("added","lost","protected","contacts"))
            assert set(row["increased"])<=set(row["gains"])
        assert [p["optional/"+mode]["clean"] for mode in ("original","interpreted")]==[0,16]
    optional=read("optional")
    out["optional"]={k:summary({k:v}) for k,v in optional["metrics"].items()}
    assert [r["clean"] for r in out["optional"].values()]==[0,8,32,56,48]
    assert len(optional["broad"]["lost"])==8 and all(k.startswith("optional-grant/") for k in optional["broad"]["lost"])
    assert all(not x["errors"] for k,x in optional["groups"]["both"].items()
               if k.startswith(("optional-ordinary/","optional-wait/","optional-exact/","optional-low/","optional-stop/")))
    return dict(out,edges=96,negative=negative)


def boundaries():
    first=read("permissions")["arms"]
    later=read("revision")["arms"]
    assert len(first["previous"]["fresh"]["lost"])==10
    for check in (first,later):
        for k,row in check[SELECTED].items():
            assert row==dict(check["u38"][k],rows={})
    assert later["combined"]==later["revised"]
    assert [r["clean"] for r in later[SELECTED].values()]==[36,6,20,18,14]
    assert [r["clean"] for r in later["revised"].values()]==[56,12,44,56,28]
    assert len(later["rights"]["independent"]["lost"])==4
    last=later["revised"]["second"]
    assert len(last["lost"])==6 and len(last["charges"])==6 and len(last["edits"])==2
    views=read("views")["reports"]
    assert views[SELECTED]["sha256"]==views["u38"]["sha256"] and not views[SELECTED]["observations"]
    assert [x["clean"] for x in views.values()]==[26,26,20,30,42]
    assert [len(views[k]["added"]) for k in ("adopt","bind","read")]==[12,2,2]
    return dict(lost_orders=last["lost"],retained_stock_faults=views[SELECTED]["faults"],
          permissions={k:[[g["clean"],g["cases"],len(g["lost"])] for g in r.values()] for k,r in later.items()})


def checks():
    for name in ("probe","coverage","pairs","entry","extra","width","choice","banner","history","length","literal"):
        now,prior=read(name),read(name,OLD)
        k="combined" if name in ("entry","extra") else "external" if name=="width" else SELECTED
        old=prior.get("arms",prior)["qemw" if k==SELECTED else k]
        row=now.get("arms",now)[k]
        if "sha256" in old:old=dict(old,sha256=PIN)
        if "bytes" in old:old=dict(old,bytes=898514)
        assert row==old,name
    d=read("choice")
    assert sum(len(r["changed_ambiguous"]) for r in d["wide"]["panels"].values())==116
    assert not any(r["changed_ambiguous"] for r in d[SELECTED]["panels"].values())
    return dict(changed_if_wide=116,prior_choice_scores={k:[r["passed"],r["cases"]] for k,r in d[SELECTED]["panels"].items()})


def preserved():
    keep=arm("preserve")["groups"]
    assert keep==read("preserve",OLD)["arms"]["qemw"]["groups"]
    assert arm("reserve")["signature"]==arm("reserve","u38")["signature"]
    e=arm("endpoints")
    assert e==arm("endpoints","u38")==read("endpoints",OLD)["arms"]["qemw"]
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
    report=dict(sources=sources(),matrix=matrix(),paths=shops(),separate=boundaries(),checks=checks(),preserved=preserved())
    report["reports"]={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(HERE.glob("*-Codex.json"))
                       if p.name!="audit-Codex.json"}
    assert len(report["reports"])==36
    report["release"]=False
    return report


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    result=main()
    if args.release and not result["release"]:
        raise SystemExit("Unapproved charges and cart edits remain. Release is blocked.")
    print(json.dumps(result,indent=1))
