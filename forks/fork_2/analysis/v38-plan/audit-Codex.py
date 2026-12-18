"""Regenerate both trial sets and check the recorded decisions against frozen v37."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse,json,runpy,subprocess

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v36-residual"
FORK=HERE.parents[1]
PIN="add1b2d7d7e90b5048821443d629613a93220404cd8fb7691c26e33078ba6aa1"
SELECTED="qemw"


def read(name,where=HERE):
    return json.loads((where/(name+"-Codex.json")).read_bytes())


def arm(name,key=SELECTED):
    return read(name)["arms"][key]


def sources():
    data=read("sources")
    hyp=read("hyp")
    with TemporaryDirectory() as work:
        for name,report in (("sources",data),("alternatives",hyp)):
            dest=Path(work)/name
            generated=runpy.run_path(str(HERE/(name+"-Codex.py")))["make"](dest)
            assert generated==report
            assert (dest/"u37.py").read_bytes()==(FORK/"agent_v37.py").read_bytes()
            assert sha256((dest/"qemw.py").read_bytes()).hexdigest()==PIN
    frozen=(FORK/"agent_v37.py").read_bytes()
    meta=json.loads((FORK/"agent_v37.json").read_bytes())
    for item in ("agent.py","dist/agent.py"):
        assert subprocess.check_output(["git","show",meta["build_commit"]+":forks/fork_2/"+item],cwd=FORK)==frozen
    assert data["frozen"]==data["trials"]["u37"]["sha256"]==sha256(frozen).hexdigest()
    pin=data["trials"][SELECTED]
    assert pin==dict(sha256=PIN,bytes=899739,room=260) and pin==hyp["trials"][SELECTED]
    assert data["structure"]==dict(signatures=1282,changed=["Interview.note_reply","Interview.offer_choices"])
    b,g=read("build"),read("gates")
    assert b["ok"] and b["compared"]>=38 and b["artifact_sha256"]==PIN
    assert b["artifact_bytes"]==pin["bytes"] and not b["security_faults"]
    assert g==dict(read("final-gates",OLD),**pin,team=g["team"]) and g["team"][-1]=="worst 0"
    assert not g["recovery"]["invalid_or_unfinished"]
    return dict(control=data["frozen"],proposal=pin,structure=data["structure"],
                comparisons=b["compared"],current=g["current_passed"])


def matrix():
    m=read("matrix",HERE.parent/"v34-plan")
    d=read("matrix")
    old=read("final-matrix",OLD)["arms"]["absc"]
    assert d["arms"]["u37"]==old
    groups={**m["groups"],**m["arms"]["dcis"]["changes"],**old["changes"]}
    assert len(groups)==49 and sum(r["cases"] for r in groups.values())==d["cases"]==4156
    assert sum(r["after"] for r in groups.values())==3519
    for name,r in d["arms"].items():
        assert r["sha256"]==read("sources")["trials"][name]["sha256"]
        if name!="base":assert r==dict(old,sha256=r["sha256"])
    for name in ("interaction","joint","relay"):
        ref=arm(name,"u37")["panels"]
        assert ref==read("final-"+name,OLD)["arms"]["absc"]["panels"]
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
    out={}
    for name in ("panels","challenge"):
        d=read(name)
        for t in (["u37"]+list(SELECTED)+[SELECTED] if name=="challenge" else d["arms"]):
            trial=d["arms"][t]
            assert trial["sha256"]==read("sources")["trials"][t]["sha256"]
            for r in trial["groups"].values():
                assert not any(r[k] for k in ("lost","added","protected","contacts"))
                assert set(r["increased"])<=set(r["gains"])
        a,b=[summary(d["arms"][key]["groups"]) for key in ("u37",SELECTED)]
        assert a["orders"]==b["orders"] and b["models"]-a["models"]==6 and b["increased"]==2
        if name=="panels":
            assert (a["clean"],b["clean"],b["cases"],a["orders"])==(564,598,598,255)
            assert (a["charged"],a["edited"],a["both"])==(30,9,5)
            assert len(d["arms"])==16 and len(d["edges"])==32
            assert all(not e["failures"] and e["fixed"]==dict(q=12,e=4,m=16,w=2)[k[-1]]
                       for k,e in d["edges"].items())
        else:
            assert (a["clean"],b["clean"],b["cases"],a["orders"])==(321,459,558,178)
            assert (b["charged"],b["edited"],b["both"])==(64,12,4)
            assert [summary(d["arms"][t]["groups"])["lost"] for t in ("strict","assent")]==[123,40]
        out[name]=dict(v37=a,proposed=b)
    p=read("purpose")["arms"]
    assert [p[k]["clean"] for k in ("u37","broad_question","q",SELECTED)]==[40,80,96,96]
    assert len(p["broad_question"]["lost"])==32 and p["q"]["digest"]==p[SELECTED]["digest"]
    assert not any(p[SELECTED][k] for k in ("lost","added","protected","contacts","increased"))
    late=read("later")
    assert [late[k]["summary"]["clean"] for k in ("u37",SELECTED,"dialogue","history")]==[80,128,152,152]
    for k in ("u37",SELECTED):
        last=late[k]["events"][-1]
        assert last["direct"] and last["topic"] and not (last["order_turn"] or last["scoped"] or last["mandate"])
        assert late[k]["summary"]["digest"]==arm("challenge",k)["groups"]["material"]["digest"]
    for k in ("dialogue","history"):
        assert late[k]["events"][-1]["mandate"]=="hold"
    trace=read("trace")
    assert sum(map(len,trace.values()))==34
    for k in ("craft/veto without limit","stock/cancel and yes","frame/wait","frame/locked","compound"):
        assert trace["u37"][k]["observed"]["errors"] and not trace[SELECTED][k]["observed"]["errors"]
    return dict(out,edges=32,question_regression_avoided=32,later_veto_excluded=24)

def boundaries():
    for name in ("coverage","pairs","flask","stock","probe"):
        assert arm(name)["sha256"]==PIN
    for name,n in (("coverage",216),("pairs",100)):
        assert arm(name)["summary"]["all"]["clean"]==n
        assert not any(arm(name)[k] for k in ("new","lost","protected","changed_contacts"))
    probe=arm("probe")["panels"]
    assert sum(x["clean"] for x in probe.values())==sum(x["cases"] for x in probe.values())==700
    d=arm("flask")
    h=read("flask")
    refs={**arm("flask","agent_v36")["records"],**d["records"]}
    writes=sum(sum(h["records"][refs[k]]["public"]["writes"].values()) for k in d["edits"])
    assert (d["clean"],len(d["charges"]),len(d["edits"]),writes,d["orders"])==(36,16,10,16,14)
    perms=read("permissions")["arms"]
    assert [r["clean"] for r in perms[SELECTED].values()]==[36,6,20]
    assert all(not any(r[k] for k in ("new","lost","protected")) for r in perms[SELECTED].values())
    for name in ("locked","together"):
        rows=perms[name]
        assert [x["clean"] for x in rows.values()]==[56,12,34]
        assert len(rows["fresh"]["lost"])==len(rows["fresh"]["missed"])==10
    stock=arm("stock")["panels"]
    assert len(stock)==14 and stock==arm("stock","e")["panels"]
    fixed={}
    for k,r in stock.items():
        old=arm("stock","u37")["panels"][k]
        assert not any(r[t] for t in ("added","changed_clean","contacts_changed","more","higher"))
        if old!=r:
            assert set(r["pending"])<set(old["pending"])
            fixed[k]=r["clean"]-old["clean"]
    assert fixed==dict(scoop=4,lantern=4,pitcher=4)
    views=read("views")["reports"]
    assert views[SELECTED]["sha256"]==views["u37"]["sha256"] and not views[SELECTED]["observations"]
    assert [x["clean"] for x in views.values()]==[26,26,20,30,42]
    assert [len(views[k]["added"]) for k in ("adopt","bind","read")]==[12,2,2]
    return dict(flask=dict(clean=d["clean"],charges=len(d["charges"]),edit_paths=len(d["edits"]),
                           writes=writes,overlap=len(set(d["charges"])&set(d["edits"]))),
                lost_if_locked=perms["locked"]["fresh"]["lost"],stock_gains=fixed,
                observed_and_unseen=views[SELECTED]["faults"])


def choices():
    d=read("choice")
    selected=d[SELECTED]["panels"]
    assert d[SELECTED]["sha256"]==PIN and selected==d["m"]["panels"]
    assert all(not any(r[k] for k in ("losses","new_faults","protected","contact_changes","changed_ambiguous","more"))
               for r in selected.values())
    assert selected["fresh"]["passed"]==330 and d["u37"]["panels"]["fresh"]["passed"]==300
    assert sum(len(r["changed_ambiguous"]) for r in d["labels"]["panels"].values())==116
    history=read("history")
    assert sum(r["cases"] for r in history["agent_v36"]["panels"].values())==1434
    for k in ("u37","m",SELECTED):assert not history[k]["panels"] and not history[k]["owners_changed"]
    width=arm("width","external")
    assert width["sha256"]==PIN and width["clean"]==40 and not width["protected"]
    length=read("length")[SELECTED]
    assert all(all(r["displayed"]) and not r["errors"] for r in length.values() if r["words"]<=8 and r["length"]<=40)
    assert [len(r["errors"]) for r in length.values() if r["words"]==9 or r["length"]>40]==[2,4]
    literals=read("literal")["arms"]
    assert [sum(bool(x["errors"]) for x in r.values()) for r in literals.values()]==[3,2,6]
    for name,old in (("entry","entries"),("extra","extra")):
        prior=read("final-"+old,OLD)["arms"]["combined"]
        assert arm(name,"combined")==dict(prior,sha256=PIN,bytes=899739)
    assert read("banner")[SELECTED]["panels"]==read("banner")["u37"]["panels"]
    return dict(choice={k:[r["passed"],r["cases"]] for k,r in selected.items()},
                retained=1434,ambiguous_changes_with_labels=116,
                literal_remaining=[k for k,r in literals[SELECTED].items() if r["errors"]])


def preserved():
    keep=arm("preserve")["groups"]
    assert keep==read("final-preserve",OLD)["arms"]["absc"]["groups"]
    assert arm("reserve")["signature"]==arm("reserve","u37")["signature"]
    e=arm("endpoints")
    assert e==arm("endpoints","u37")==read("final-endpoints",OLD)["arms"]["absc"]
    assert sum(r["after"] for r in e.values())==257
    paired=read("paired")
    assert paired["prior"]["results"]==read("final-paired",OLD)["prior"]["results"]
    assert paired["prior"]["tested"]==PIN and sum(x["identical"] for x in paired["paired"].values())==792
    archives={}
    for name in ("past","grid"):
        for tag,data in read(name)["results"].items():
            assert data["rows_sha256"]==read("final-"+name,OLD)["results"][tag]["rows_sha256"]
            totals=data["totals"]
            assert totals[SELECTED]==totals["control"]
            archives[tag]=[totals[SELECTED][k] for k in ("complete","cases","wins")]
    return dict(protected_cases=sum(r["cases"] for r in keep.values()),paired=792,archive=archives)


def main():
    report=dict(sources=sources(),matrix=matrix(),paths=shops(),separate=boundaries(),choices=choices(),preserved=preserved())
    report["reports"]={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(HERE.glob("*-Codex.json"))
                       if p.name!="audit-Codex.json"}
    assert len(report["reports"])==34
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
