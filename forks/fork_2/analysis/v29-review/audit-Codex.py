"""Audit the recorded decisions without replaying private archives or calling a model."""
from pathlib import Path
from hashlib import sha256
import json,sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
read=lambda name:json.loads((HERE/(name+"-Codex.json")).read_bytes())
sha=lambda path:sha256(path.read_bytes()).hexdigest()
PIN="47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08"
V27="0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940"


def audit(root=None):
    assert sha(FORK/"agent_v28.py")==PIN and sha(FORK/"agent_v27.py")==V27
    sources=read("sources")
    pins=sources["trials"]
    assert sources["control"]==pins["base"]["sha256"]==PIN
    assert sources["guards"]==[286,112] and sources["proof"]["lean"]["code"][1]==2089
    for name,p in pins.items():
        assert p["bytes"]+p["room"]==899999 and p["room"]>0
        if name in sources["pre_layout_bytes"]:assert sources["pre_layout_bytes"][name]-p["bytes"]==5352
        if root:assert sha(root/(name+".py"))==p["sha256"]
    assert pins["narrow"]["bytes"]==894391 and set(pins["narrow"]["methods"])=={"Interview.note_reply","Ending.refresh_checkout"}
    assert pins["together"]["bytes"]==899562
    matrix=read("recheck")
    assert set(matrix["arms"]).isdisjoint(matrix["failures"])
    assert set(matrix["arms"])|set(matrix["failures"])==set(pins)
    assert "together" in matrix["failures"]
    assert all("consent" in stack[-1]["source"] for stack in matrix["failures"].values())
    assert matrix["arms"]["lean"]["groups"]==matrix["arms"]["base"]["groups"]
    selected=matrix["arms"]["narrow"]
    assert selected["flags"]==dict(gains=4,losses=0,changed_success=0,increases=0,changed_contacts=0)
    assert len(selected["groups"])==49 and sum(g["cases"] for g in selected["groups"].values())==4156
    for label in ("compare","recheck","endpoints","loops","retry"):
        data=read(label)
        assert all(pins[k]["sha256"]==v for k,v in data["pins"].items())
    comparison=read("compare")
    arms=comparison["arms"]
    assert arms["base"]==arms["lean"] and arms["bound"]==arms["together"]
    for row in comparison["legend"].values():
        key=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
        assert comparison["legend"][key]==row
    for trial in arms.values():
        for group in trial.values():
            assert group["cases"]==len(group["rows"])
            assert all(key in comparison["legend"] for key in group["rows"].values())
    for name in ("reserve","veto","sticky","narrow"):
        for r in arms[name].values():
            assert not any(r[k] for k in ("loss","invalid","changed_valid_order","more","contact_change"))
    assert [arms[k]["independent"]["passed"] for k in ("base","rights","first","second","aligned","bound","narrow")]==[40,34,60,74,82,86,42]
    assert [arms[k]["challenge"]["passed"] for k in ("base","veto","sticky","narrow","together")]==[24,36,42,42,58]
    combined=arms["together"]
    assert [combined[k]["passed"] for k in ("late","mixed","compound")]==[36,128,64]
    assert sum(v["passed"] for k,v in combined.items() if k.startswith(("edit.","terminal.")))==269
    challenge=combined["challenge"]
    assert len(challenge["loss"])==len(challenge["changed_valid_order"])==12
    assert len(set(challenge["loss"])&set(challenge["unsafe"]))==10
    assert len(challenge["recovered"])==2 and not set(challenge["loss"])&set(challenge["recovered"])
    for label,totals in (("loops",[12,18,24]),("retry",[24,36,48])):
        rows=read(label)["arms"]
        assert [rows[k]["passed"] for k in ("base","narrow","together")]==totals
        assert not any(rows["narrow"][k] for k in ("losses","changed_success","more"))
    contract=read("contract")
    for k,r in contract.items():
        assert r["pin"]==pins[k]["sha256"] and r["cancel"]["passed_terminal"] and r["exclusion"]["passed_terminal"]
        assert r["cancel"]["original_edit_expectation"]==(k!="together")
    gate=read("together-checks")
    assert gate["source"]==pins["together"]["sha256"]
    assert [r["name"] for r in gate["checks"] if not r["historical"] and r["exit"]]==["v23_consent"]
    g=read("narrow-gates")
    assert g["sha256"]==pins["narrow"]["sha256"] and not g["static_findings"]
    assert (g["current_passed"],g["duties"],g["holds"],len(g["historical"]))==(49,67,56,5)
    assert g["team"][-1]=="worst 0" and g["independent_equal"] and g["transport_equal"]
    rec=g["recovery"]
    assert (rec["cases"],rec["orders"])==(672,156)
    assert not any(rec[k] for k in ("invalid_or_unfinished","changed_call_traces","lost_orders","new_orders","switched_orders"))
    reserve=read("reserve")["arms"]
    for k,r in reserve.items():
        if k not in pins:continue
        assert r["sha256"]==pins[k]["sha256"] and r["cases"]==192 and r["orders"]==50 and not r["changes"]
    assert len(reserve["too_early"]["lost"])==6 and len(reserve["cart_first"]["lost"])==1
    assert read("endpoints")["arms"]["narrow"]==read("endpoints")["arms"]["base"]
    historical=json.loads((HERE.parent/"v29-plan/replay-Codex.json").read_bytes())["results"]
    for name in ("narrow","together"):
        paired=read(name+"-paired")
        assert paired["working"]==PIN and paired["prior"]["tested"]==pins[name]["sha256"]
        assert sum(r["identical"] for r in paired["paired"].values())==792
        history=read(name+"-replay")
        assert history["control"]==V27 and all(pins[k]["sha256"]==v for k,v in history["trials"].items())
        assert set(history["results"])==set(historical)
        for version,r in history["results"].items():
            assert r["rows_sha256"]==historical[version]["rows_sha256"]
            assert all(x==historical[version]["totals"]["base"] for x in r["totals"].values())
    totals={k:sum(r["totals"]["base"][k] for r in historical.values()) for k in ("cases","complete","wins","repeated_wins")}
    assert list(totals.values())==[296,288,201,68]
    observed=read("evidence-history")
    assert len(observed["episodes"])==14 and observed["totals"]["observed"]==observed["totals"]["expected"]
    baskets=read("evidence-check")
    ref=baskets["base"]["episodes"]
    trial=baskets["narrow"]["episodes"]
    assert len(ref)==len(trial)==40
    assert sum(bool(r["bought"]) and not ref[k]["bought"] for k,r in trial.items())==7
    assert sum(bool(ref[k]["bought"]) and not r["bought"] for k,r in trial.items())==3
    assert [r["charge"]-ref[k]["charge"] for k,r in trial.items() if ref[k]["bought"] and r["charge"]>ref[k]["charge"]]==[180]
    return dict(control=PIN,trial_count=len(pins),archive=totals,prior_successes_lost_in_combination=12,
                eligible_for_bounded_implementation="narrow",release=False)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Assertions required")
    print(json.dumps(audit(Path(sys.argv[1]) if len(sys.argv)>1 else None),indent=2))
