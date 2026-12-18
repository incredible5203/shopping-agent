"""Verify the frozen baseline, reconstruct the plan and reject promotion on known safety faults."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json, runpy, sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v34-plan"
read=lambda name,folder=HERE:json.loads((folder/(name+"-Codex.json")).read_bytes())
load=lambda name:runpy.run_path(str(HERE/(name+"-Codex.py")))
FINAL="qasec"
PIN="23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e"


def shop_checks():
    relay=read("relay-final")["arms"][FINAL]
    assert relay["pin"]==PIN and relay["passed"]==320 and not relay["charges"]
    assert relay["holdout"]["passed"]==34 and relay["labels"]["passed"]==48
    assert not relay["lost"] and not relay["changed_wins"] and not relay["holdout"]["changed_wins"]
    assert not any(relay["labels"][k] for k in ("new","lost","protected"))
    assert len(read("relay")["arms"]["blanket"]["labels"]["lost"])==12
    limits=read("limits-final")["arms"][FINAL]
    assert limits["sha256"]==PIN
    assert [v["passed"] for v in limits["panels"].values()]==[24,16,38,36]
    for v in limits["panels"].values():
        assert not v["lost"] and not v["new"] and not v["protected"]
    alt=read("limits")["arms"]
    assert all(len(alt[n]["panels"]["limits"]["new"])==3 for n in ("bound","bind_ban","bind_grant"))
    assert len(alt["sticky"]["panels"]["releases"]["lost"])==10
    entry=read("entry-joint")["arms"]["combined"]
    assert entry["sha256"]==PIN
    for name,value in (("candle",40),("carafe",33),("skillet",86),("pressure",20)):
        v=entry[name]
        assert v["correct"]==value and not v["lost"] and not v["protected"]
    choice=read("choice-joint")["arms"][FINAL]
    assert choice["sha256"]==PIN
    for key,value in (("cases",1434),("passed",1270),("orders",654)):
        assert sum(r[key] for r in choice["panels"].values())==value
    owners=read("choice-owners-joint")["arms"][FINAL]
    assert owners["sha256"]==PIN and owners["passed"]==owners["size"]==104 and owners["orders"]==56
    stock=read("stock-audit")
    assert stock["pins"][FINAL]["sha256"]==PIN
    assert stock["controls"][FINAL]["language"]["clean"]==dict(limits=24,speech=28)
    assert stock["historical"]["plus"]["fresh"]==[206,270]
    assert read("stock-joint-entry")["arms"][FINAL]["pin"]["sha256"]==PIN
    return dict(remaining_label_routes=len(relay["labels"]["failed"]),remaining_journal_and_choice=1434-1270,
                amount_swaps=36-24,changed_cart=52-36,unresolved_releases=46-38)


def controls(pins):
    joint=read("joint")
    assert len(joint["arms"])==len(pins)==33
    for name,arm in joint["arms"].items():
        assert arm["pin"]==pins[name]
        for group,r in arm["panels"].items():
            control=joint["arms"]["base"]["panels"][group]
            refs={**control["records"],**r["records"]}
            rows={key:joint["records"][h] for key,h in refs.items()}
            assert sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()==r["sha256"]
            for key,row in rows.items():
                old=joint["records"][control["records"][key]]
                assert set(row["errors"])<=set(old["errors"])
                if not old["errors"]:assert row["public"]==old["public"]
            assert not r["protected"] and not r["lost"] and not r["new"]
    assert sum(v["cases"] for v in arm["panels"].values())==246
    mat=read("matrix")
    assert mat["cases"]==4156 and len(mat["arms"])==8
    for k,v in mat["arms"].items():
        assert v["sha256"]==pins[k]["sha256"] and not any(v["flags"].values()) and v["passed"]==3177
    prior=read("preserve")["arms"]
    assert prior["base"]["groups"]==prior[FINAL]["groups"]
    endpoints=read("endpoints")["arms"]
    assert endpoints["base"]==endpoints[FINAL]
    reserve=read("reserve")["arms"]
    assert reserve[FINAL]==dict(reserve["base"],sha256=PIN)
    gates=read("gates")
    assert gates==dict(read("gates",OLD),**pins[FINAL],team=gates["team"])
    assert gates["team"][-1]=="worst 0" and gates["team"][0].startswith("artifact "+PIN)
    b=read("build")
    assert b["ok"] and b["artifact_sha256"]==PIN and b["artifact_bytes"]==899314
    paired=read("paired")
    assert paired["working"]==pins["base"]["sha256"] and paired["prior"]["tested"]==PIN
    assert paired["prior"]["results"]==read("paired",OLD)["prior"]["results"]
    assert sum(x["identical"] for x in paired["paired"].values())==792
    out={}
    for name in ("grid","past"):
        report=read(name)
        assert report["control"]==pins["base"]["sha256"] and report["trials"][FINAL]==PIN
        for n,r in report["results"].items():
            previous=read(name,OLD)["results"][n]
            assert previous["rows_sha256"]==r["rows_sha256"] and previous["exceptions"]==r["exceptions"]
            assert all(x==previous["totals"]["control"] for x in r["totals"].values())
            out[n]=[r["totals"]["control"][k] for k in ("complete","cases","wins")]
    return out


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    with TemporaryDirectory() as work:
        root=Path(work)/"arms"
        pins=load("sources")["make"](HERE.parents[1]/"agent_v34.py",root)
        assert pins==read("sources") and pins["trials"][FINAL]["sha256"]==PIN
        # Compare the original serialization so integer line numbers remain unambiguous.
        mapped=load("structure")["inspect"](root,HERE/"sources-Codex.json")
        assert json.dumps(mapped,indent=1,sort_keys=True)+"\n"==(HERE/"structure-Codex.json").read_text()
    print(json.dumps(dict(control=pins["control"],proposed=pins["trials"][FINAL],remaining=shop_checks(),
                          replay=controls(pins["trials"]),release=False),indent=1))
    if "--release" in sys.argv:
        raise SystemExit("Release blocked by remaining authorization failures")
