"""Verify the stored comparisons independently of the private transcript archives."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
OLD=HERE.parent/"v28-integration"
read=lambda name,folder=HERE:json.loads((folder/(name+"-Codex.json")).read_bytes())
original=read("source")
pinned=read("approval")["trials"]
refined=read("refine")
assert refined["control"]==pinned["sprh"]["sha256"]
pins={**pinned,**refined["trials"]}


def identity():
    assert original["reverse_equal"] and (original["declarations"],original["formatted_strings"])==(1243,441)
    assert len({v["sha256"] for v in pins.values()})==len(pins)==31
    assert all(pins[k]==v for k,v in original["trials"].items())
    assert all(v["room"]==899999-v["bytes"]>=0 for v in pins.values())
    assert pins["base"]["sha256"]=="47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08"
    assert original["frozen"]["sha256"]=="0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940"
    paths=[(FORK/"agent_v27.py",original["frozen"])]
    if "--working" in sys.argv:
        paths.extend((FORK/k,pins["base"]) for k in ("agent.py","dist/agent.py"))
    for s in sys.argv[1:]:
        if s!="--working":
            paths.extend((Path(s)/(k+".py"),v) for k,v in pins.items())
    for path,spec in paths:
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==spec["sha256"] and len(raw)==spec["bytes"],path
    for p in HERE.glob("*.py"):
        compile(p.read_bytes(),str(p),"exec")


def records():
    hist=read("history")
    rows=hist["episodes"]
    assert hist["tested"]==pins["base"]["sha256"] and hist["control"]==original["frozen"]["sha256"]
    assert len(rows)==len({(r["cell"],r["task"]) for r in rows})==74
    assert sum(r["correct"] for r in rows)==52
    baskets=[r for r in rows if r["positions"]>1]
    assert len(baskets)==14 and [sum(r[k] for r in baskets) for k in ("correct","credited","positions")]==[4,33,72]
    assert Counter(r["outcome"] for r in rows if not r["correct"])=={
        "partial basket":5,"after stock":4,"after budget down":4,"choice held":3,
        "replacement ranking":3,"missing positions":2,"single request mismatch":1}
    calls=Counter()
    for r in rows:
        calls.update(r["profile"])
        assert sum(t["count"] for t in r["choice_exits"])==r["choice"]
        for reason in ("review","refresh"):
            assert sum(t["method"]=="purchase_hold" and t["result"]==reason for t in r["decisions"])==r[reason]
    assert calls==hist["all"]["profile"]
    assert not any(calls[k] for k in ("original_restriction","conditional_price_observed","held_authority"))
    assert [sum(r[k] for r in rows) for k in ("choice","review","refresh","remaining")]==[60,16,11,9]
    assert sum(r["review"] for r in rows if r["correct"])==1
    for label in ("replay","final-replay","refined-replay"):
        a=read(label)
        assert a["control"]==hist["control"]
        assert all(pins[k]["sha256"]==v for k,v in a["trials"].items())
        totals=Counter()
        for version,t in a["results"].items():
            assert t["rows_sha256"]==read("replay",OLD)["results"][version]["rows_sha256"]
            assert all(v==t["totals"]["control"] for v in t["totals"].values())
            totals.update({k:v for k,v in t["totals"]["control"].items() if isinstance(v,int)})
            assert all(not e["changes"] and not e["win"] for e in t["exceptions"])
        assert [totals[k] for k in ("cases","complete","wins","repeated_wins","changed")]==[296,288,201,68,0]


def comparisons():
    a,b=read("full"),read("strict")
    for matrix,tag in ((a,"g"),(b,"h")):
        assert len(matrix["arms"])==16 and len(matrix["interactions"])==39
        assert all(pins[k]["sha256"]==v for k,v in matrix["pins"].items())
        for name,arm in matrix["arms"].items():
            counts=Counter(f for row in arm["groups"].values() for case in row["changes"].values() for f in case)
            assert counts==arm["flags"] and set(counts)<=set(("gain","other","changed_success"))
            assert counts["changed_success"]==counts["other"]==2*int(tag in name)
            if tag in name:
                assert arm["inspect"].keys()=={"prior.exposure_structured"}
                for pair in arm["inspect"]["prior.exposure_structured"].values():
                    before=pair["before"]
                    assert before["stub_failures"]==6 and pair["after"]==dict(before,stub_failures=0)
        assert all(not v["missing_gains"] and not v["joint_only"] for v in matrix["interactions"].values())
    shared=a["arms"].keys() & b["arms"].keys()
    assert len(shared)==8 and all(a["arms"][k]==b["arms"][k] for k in shared)
    groups=["independent","supplement","revision","conversation","late","cross","new_initial","extra_initial"]
    for name,expected in (("base",[1225,1145,705,1075820,4043,1653,24]),("sprh",[1225,1213,641,975394,4021,1631,0])):
        outcomes=b["arms"][name]["groups"]
        assert [sum(outcomes[k]["counts"][f] for k in groups) for f in
                ("cases","passed","purchases","charged","steps","edits","attempts")]==expected
    for k in ("independent","revision"):
        changed=b["interactions"][k]["changes"].values()
        assert sum(p["before"]["buy"] and not p["after"]["buy"] for p in changed)==12
    e=read("endpoint")
    assert e["detected"]==["cap","hold"] and e["broad"]==dict(cases=970,before=872,after=954)
    assert e["effects"]["base"]==e["effects"]["sprh"]
    assert [e["effects"]["base"][k] for k in ("independent_purchases","edit_paths","edit_unsafe_purchases",
                                              "adverse_forbidden_edits","adverse_unwanted_orders")]==[40,24,16,8,8]
    d=read("refine-check")
    for k,v in d["arms"].items():
        assert d["pins"][k]==pins[k]["sha256"]
        if k not in ("base","sprh"):assert set(v["flags"])=={"gain"}
    for k,v in d["endpoints"].items():
        assert all(not v[f] for f in ("losses","changed_success","increases","changed_contacts"))
        assert v["after"]==e["groups"][k]["after"]
    assert d["arms"]["itv"]["flags"]==dict(gain=90)
    for k in b["interactions"]:
        assert d["arms"]["itv"]["groups"][k]["digest"]==b["arms"]["sprh"]["groups"][k]["digest"]
    assert [d["arms"][k]["groups"]["adverse"]["counts"]["passed"] for k in ("base","sprh","itv")]==[24,28,44]


def causes():
    r=read("reply-state")
    assert r["cases"]==64 and len(r["changed"])==30 and r["two_way_match"] and r["unobserved_equal"]
    assert len(read("scope-study")["causes"])==28
    assert sum(len(v["needs_both"]) for v in read("price-check")["attribution"].values())==54
    d=read("sequence")
    assert len(d["joint_only"])==24 and d["arms"]["sprh"]["unauthorized"]==74
    s=read("sequence-state")
    assert s["control"]==d["arms"]["sprh"]["digest"]
    assert Counter(tuple(x) for x in s["minimal"].values())=={("i",):26,("t",):12,("v",):24,("it",):12}
    assert len(s["arms"]["ixv"]["losses"])==12
    f=read("refine-check")["arms"]
    assert [f[k]["groups"]["sequence"]["counts"]["passed"] for k in ("base","sprh","itv")]==[80,166,240]
    assert f["itv"]["sequence_digest"]==s["arms"]["itv"]["digest"]
    assert f["itv"]["groups"]["sequence"]["counts"]["purchases"]==68
    q=read("approval-boundary")["rows"]
    assert [q[k]["passed"] for k in ("native","open","blind")]==[64,80,56] and len(q["blind"]["losses"])==20
    g=read("gate-study")["records"]
    assert "compound.0" in g["g"]["omitted_scripted_reads"] and "compound.0" not in g["h"]["omitted_scripted_reads"]
    assert sum(p["row"]["edits"] for p in g["itv"]["cancellation"].values())==6
    trial=read("basket")["tests"]
    assert all(v==trial["base"] for v in trial.values())
    assert [(len(trial["base"][k]["gain"]),len(trial["base"][k]["loss"])) for k in
            ("choice","refresh","premature")]==[(5,4),(1,1),(0,8)]


def preservation():
    for key,name in (("gates","sprg"),("final-gates","sprh"),("refined-gates","itv")):
        a=read(key)
        for k in ("bytes","sha256","room"):assert a[k]==pins[name][k]
        assert a["team"][-1]=="worst 0" and a["current_passed"]==49 and not a["static_findings"]
        ref=read("combined-gates",OLD)
        assert all(a[k]==ref[k] for k in ref if k not in ("bytes","sha256","room","team"))
        assert len(a["historical"])==5 and a["recovery"]["lost_orders"]==a["recovery"]["changed_call_traces"]==0
    for key,name in (("paired","sprh"),("refined-paired","itv")):
        z=read(key)
        assert z["prior"]["results"]==read("paired",OLD)["prior"]["results"]
        assert z["working"]==pins["base"]["sha256"] and z["prior"]["tested"]==pins[name]["sha256"]
        assert [sum(v["identical"] for v in d["paired"].values()) for d in (z["prior"],z)]==[528,792]


if __name__=="__main__":
    if not __debug__:raise SystemExit("Assertions required")
    identity()
    records()
    comparisons()
    causes()
    preservation()
    print("Evidence consistent. Payment and cart authority remain unresolved. No release decision.")
