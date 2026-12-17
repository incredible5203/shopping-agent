"""Audit the recorded offline comparisons and optionally pin all temporary source variants."""
from hashlib import sha256
from pathlib import Path
import json,sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
read=lambda k:json.loads((HERE/(k+"-Codex.json")).read_bytes())
sha=lambda f:sha256(f.read_bytes()).hexdigest()
V28="47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08"
V27="0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940"


def main(work=None):
    assert sha(FORK/"agent_v28.py")==V28 and sha(FORK/"agent_v27.py")==V27
    pins={}
    for folder,label in (("verified","sources"),("reduced","budget"),("final","selection"),("compound","compound")):
        for name,meta in read(label)["trials"].items():
            assert meta["room"]==899999-meta["bytes"]
            assert pins.setdefault(name,meta["sha256"])==meta["sha256"]
            if work:
                source=work/folder/(name+".py")
                assert sha(source)==pins[name] and source.stat().st_size==meta["bytes"]
    assert pins["base"]==V28
    layout=read("budget")
    assert layout["guards"]==286 and layout["saved"]==3956 and layout["changed_guard_detected"]
    assert layout["proof"]["lean"]["equivalence"]["code"][1]==2089
    assert {k for k,r in read("selection")["basket_check"].items() if r["exit"]}=={"basket","all"}
    raw=read("matrix")
    assert len(raw["arms"])==18 and not any(raw["interactions"].values())
    for matrix in (raw,read("final-matrix")):
        base=matrix["arms"]["base"]["groups"]
        assert len(base)==49 and sum(r["cases"] for r in base.values())==4156
        for name,r in matrix["arms"].items():
            assert pins[name]==r["sha256"]
            assert not any(v for k,v in r["flags"].items() if k!="gains")
            if name in ("t","lean"):
                assert r["groups"]==base
    assert {k:raw["arms"][k]["flags"]["gains"] for k in ("e","p","c","t","epct")}==dict(e=99,p=563,c=0,t=0,epct=662)
    for label in ("endpoints","solo-endpoints","compound-endpoints"):
        data=read(label)
        for k,r in data["arms"].items():
            assert pins[k]==data["pins"][k] and r["targeted"]["after"]==112
            assert not any(g["losses"] or g["changed_success"] for g in r.values())
            if k in ("lean","t"):assert r==data["arms"]["base"]
    mixed=read("compound-endpoints")["arms"]
    assert [mixed[k]["mixed"]["after"] for k in ("base","amount","amountI","amountD","amountID","fullID")]==[48,104,120,112,128,128]
    extra=read("compound-check")
    assert extra["amountID"]["correct"]==extra["fullID"]["correct"]==52
    assert extra["amountID"]["cases"]==64 and not extra["amountID"]["lost"]
    losses=read("survival")
    assert all(v["sha256"]==pins[k] for k,v in losses.items())
    assert all(losses[k]["match"]=="base" for k in ("t","lean","p","u"))
    for name in ("rights","amount","limited","full","amountID","fullID"):
        row=losses[name]
        assert row["match"]=="rights" and [len(row[k]) for k in ("gained","lost","wrong")]==[8,20,10]
    assert read("coverage-history")["summary"]["exact"]==dict(base=14,solo=14,combined=14)
    for label in ("reserve-check","t-reserve","final-reserve"):
        arms=read(label)["arms"]
        assert len(arms["too_early"]["lost"])==6 and len(arms["cart_first"]["lost"])==1
        for k,r in arms.items():
            if k in ("too_early","cart_first"):continue
            assert r["sha256"]==pins[k] and r["signature"]==arms["base"]["signature"]
            assert r["cases"]==192 and r["orders"]==50 and not r["changes"]
            count=lambda f:sum(v.get(f,0) for v in r["counts"].values())
            assert count("purchase_hold")==360 and count("refresh_checkout")==380
            assert count("single_target")== (468 if k in ("base","lean") else 286)
    for k in ("et","ept","full","rights","t"):
        g=read(k+"-gates")
        assert g["sha256"]==pins[k] and g["room"]>=0 and not g["static_findings"]
        assert g["current_passed"]==49 and g["duties"]==67 and g["holds"]==56
        assert g["independent_equal"] and g["transport_equal"] and g["team"][-1]=="worst 0"
        assert g["historical"]==read("et-gates")["historical"] and len(g["historical"])==5
        rec=g["recovery"]
        assert rec["cases"]==672 and rec["orders"]==156 and not rec["changed_call_traces"]
        assert not any(rec[j] for j in ("lost_orders","new_orders","switched_orders","invalid_or_unfinished"))
    for name in ("basket","all","rights","full","t"):
        p=read(name+"-paired")
        assert p["working"]==V28 and p["prior"]["control"]==V27
        assert p["prior"]["tested"]==pins[name]
        assert all(g["identical"]==396 for g in p["paired"].values()) and len(p["paired"])==2
    reference=read("replay")["results"]
    for key in ("replay","t-replay","v27-final","v26-final","v25-final","v24-final"):
        data=read(key)
        assert data["control"]==V27 and all(pins[k]==v for k,v in data["trials"].items())
        assert set(data["results"])==({key[:3]} if key.endswith("final") else set(reference))
        for version,r in data["results"].items():
            assert r["rows_sha256"]==reference[version]["rows_sha256"]
            assert set(r["totals"])=={"control",*data["trials"]}
            assert all(v==reference[version]["totals"]["control"] for v in r["totals"].values())
    totals={k:sum(r["totals"]["base"][k] for r in reference.values())
            for k in ("cases","complete","wins","repeated_wins","requests","actions")}
    assert list(totals.values())==[296,288,201,68,5427,10194]
    return dict(control=V28,offline_histories=totals,disposable_variants=len(pins),
                eligible_for_isolated_implementation=["t"],blocked_edit_losses=20,
                unresolved_compound_checks=12,release=False)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Enable assertions")
    print(json.dumps(main(Path(sys.argv[1]) if len(sys.argv)>1 else None),indent=2))
