"""Rebuild the trials and cross-check stored observations. Fail closed for release."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse,json,runpy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v36-plan"
FORK=HERE.parents[1]
PIN="5712d5125cf766a238f999954f699a75b87fe45d6af5124be80db79d11ce7922"


def read(name,where=HERE):
    return json.loads((where/(name+"-Codex.json")).read_bytes())


def arm(name,key="absc"):
    return read("final-"+name)["arms"][key]


def sources():
    with TemporaryDirectory() as work:
        for name in ("amount","revision","final"):
            dest=Path(work)/name
            generated=runpy.run_path(str(HERE/(name+"-Codex.py")))["make"](dest)
            assert generated==read(name)
            assert (dest/"qrsec.py").read_bytes()==(FORK/"agent_v36.py").read_bytes()
    pin=generated["trials"]["absc"]
    assert pin==dict(sha256=PIN,bytes=898940,room=1059)
    b,g=read("final-build"),read("final-gates")
    assert b["ok"] and b["compared"]==38 and b["artifact_sha256"]==PIN
    assert b["artifact_bytes"]==pin["bytes"] and not b["security_faults"]
    assert g==dict(read("gates",OLD),**pin,team=g["team"]) and g["team"][-1]=="worst 0"
    assert not g["recovery"]["invalid_or_unfinished"]
    return dict(control=generated["frozen"],proposal=pin,layout=generated["layout"],
                structure=generated["structure"],comparisons=b["compared"],current=g["current_passed"])


def matrix():
    m=read("matrix",OLD.parent/"v34-plan")
    data=read("final-matrix")["arms"]
    baseline={**m["groups"],**m["arms"]["dcis"]["changes"]}
    assert not data["qrsec"]["changes"] and not data["room"]["changes"]
    after={**baseline,**data["absc"]["changes"]}
    assert len(after)==49 and sum(r["cases"] for r in after.values())==4156
    assert sum(r["after"] for r in baseline.values())==3177
    assert sum(r["after"] for r in after.values())==3519
    for name,r in data.items():
        assert r["sha256"]==read("final")["trials"][name]["sha256"]
        assert not any(v for k,v in r["flags"].items() if k!="gains")
    def gains(tag):return {(g,i) for g,r in data[tag]["changes"].items() for i in r["gains"]}
    a,b,ab=map(gains,("a","b","ab"))
    assert not a&b and a|b<=ab and (len(a),len(b),len(ab-a-b))==(12,100,230)
    assert all(data[k]["changes"]==data["ab"]["changes"] for k in ("abc","abs","absc"))
    for name in ("interaction","joint","relay"):
        ref=arm(name,"qrsec")["panels"]
        assert all(r["panels"]==ref for k,r in read("final-"+name)["arms"].items() if k!="base")
    paths=read("final-subsets")
    assert len(paths["edges"])==32 and len(paths["arms"])==17 and paths["cases"]==842
    assert all(not x["new"] and not x["protected"] for group in ("arms","edges") for x in paths[group].values())
    assert all(r["clean"]==r["cases"] and not r["protected"] for r in arm("probe")["panels"].values())
    assert sum(r["cases"] for r in arm("probe")["panels"].values())==700
    return dict(before=3177,after=3519,both_required=len(ab-a-b),subset_edges=len(paths["edges"]),
                groups={k:[baseline[k]["after"],r["after"],r["cases"]] for k,r in after.items()})


def shops():
    for n in ("holdout","pairs","authority","stock","probe"):
        assert arm(n)["sha256"]==PIN
    for n in ("holdout","pairs","authority"):
        assert not any(arm(n)[k] for k in ("new","lost","protected","changed_contacts"))
    assert arm("holdout")["summary"]["all"]["clean"]==216
    assert arm("pairs")["summary"]["all"]["prohibited"]==4
    h=read("final-authority")
    d=arm("authority")
    refs={**arm("authority","qrsec")["records"],**d["records"]}
    writes=sum(sum(h["records"][refs[k]]["public"]["writes"].values()) for k in d["edits"])
    assert (d["clean"],len(d["charges"]),len(d["edits"]),writes,d["orders"])==(36,16,10,16,14)
    test=read("separation")
    assert test["arms"]["joint"]["clean"]==56 and len(test["reworded"]["arms"]["joint"]["lost"])==4
    stock=arm("stock")["panels"]
    assert len(stock)==14 and stock==read("stock-check")["arms"]["partial"]["panels"]
    assert all(not any(r[k] for k in ("added","changed_clean","contacts_changed","more","higher")) for r in stock.values())
    choice=arm("choice","external")
    assert choice["sha256"]==PIN and choice["panels"]==arm("choice","mfwx")["panels"]
    assert all(not any(r[k] for k in ("losses","new_faults","protected","contact_changes","changed_ambiguous"))
               for r in choice["panels"].values())
    assert not read("final-history")["absc"]["panels"] and not read("final-history")["absc"]["owners_changed"]
    entry=arm("entries","combined")
    prior=read("entry-joint",OLD)["arms"]["combined"]
    assert entry==dict(prior,sha256=PIN,bytes=898940)
    extra=arm("extra","combined")
    former=read("entry-challenge",OLD)["arms"]["combined"]
    for k,v in extra.items():
        if isinstance(v,dict) and k!="teapot":assert v==former[k]
    assert extra["teapot"]["clean"]==17 and not any(extra["teapot"][k] for k in ("added","protected","lost"))
    banner=read("final-banner")
    for group,r in banner["absc"]["panels"].items():
        assert not banner["qrsec"]["panels"][group]["changes"] and r==banner["c"]["panels"][group]
        assert not any(r[k] for k in ("new","protected","changed_contacts"))
    return dict(flask=dict(clean=d["clean"],charges=len(d["charges"]),edit_paths=len(d["edits"]),
                           writes=writes,overlap=len(set(d["charges"])&set(d["edits"]))),
                veto_only=arm("pairs")["residual"],banner= banner["absc"]["panels"]["pending"]["residual"],
                scoop=stock["scoop"]["pending"])


def preserved():
    keep=arm("preserve")["groups"]
    assert keep==read("preserve",OLD)["arms"]["qrsec"]["groups"]
    assert arm("reserve")["signature"]==arm("reserve","qrsec")["signature"]
    e=arm("endpoints")
    for g,r in e.items():
        if g!="orders":assert r==arm("endpoints","qrsec")[g]
        assert not any(r[k] for k in ("losses","changed_success","changed_contacts"))
        assert all(row[0] in r["gains"] for row in r["increases"])
    inc=e["orders"]["increases"]
    delta={k:round(sum(d-b for _,f,b,d in inc if f==k),7) for k in ("steps","model_requests","simulated_usd")}
    assert delta==dict(steps=92,model_requests=104,simulated_usd=.0416)
    paired=read("final-paired")
    assert paired["prior"]["results"]==read("paired",OLD)["prior"]["results"]
    assert paired["prior"]["tested"]==PIN and sum(x["identical"] for x in paired["paired"].values())==792
    archives={}
    for name in ("past","grid"):
        for tag,data in read("final-"+name)["results"].items():
            assert data["rows_sha256"]==read(name,OLD)["results"][tag]["rows_sha256"]
            totals=data["totals"]
            assert totals["absc"]==totals["control"]
            archives[tag]=[totals["absc"][k] for k in ("complete","cases","wins")]
    return dict(protected_cases=sum(r["cases"] for r in keep.values()),paired=792,archive=archives,
                corrected_order_paths=len(e["orders"]["gains"]),order_cost_delta=delta)


def main():
    report=dict(sources=sources(),matrix=matrix(),remaining=shops(),comparisons=preserved())
    report["reports"]={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(HERE.glob("*-Codex.json"))
                       if p.name!="audit-Codex.json"}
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
