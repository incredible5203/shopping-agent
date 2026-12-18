"""Verify the v35 evidence, reconstruct all v36 trials and enforce the release block."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json, runpy, sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v35-plan"
read=lambda name,folder=HERE:json.loads((folder/(name+"-Codex.json")).read_bytes())
load=lambda name:runpy.run_path(str(HERE/(name+"-Codex.py")))
FINAL="qrsec"
PIN="7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2"


def interaction(pins):
    evidence=read("interaction")
    arms=evidence["arms"]
    assert arms.keys()==pins.keys()
    totals={}
    for name,arm in arms.items():
        assert arm["sha256"]==pins[name]["sha256"]
        total=cases=0
        for group,r in arm["panels"].items():
            control=arms["base"]["panels"][group]["changes"]
            rows={key:evidence["records"][h] for key,h in {**control,**r["changes"]}.items()}
            assert sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()==r["signature"]
            assert len(rows)==r["cases"] and not r["protected"] and not r["added"]
            for key,row in rows.items():
                old=evidence["records"][control[key]]
                assert set(row["errors"])<=set(old["errors"])
                if not old["errors"]:assert row["public"]==old["public"]
            clean=sum(not row["errors"] for row in rows.values())
            assert clean==r["clean"]
            cases+=len(rows)
            total+=clean
        assert cases==118
        totals[name]=total
    assert totals["base"]==totals["room"]==79 and totals[FINAL]==115
    losses={k:totals[FINAL]-totals[FINAL.replace(k,"")] for k in FINAL}
    assert losses==dict(q=4,r=6,s=14,e=4,c=8)
    return dict(cases=cases,clean=totals[FINAL],control=totals["base"],without_each_lost=losses)


def shop_checks():
    seller=read("seller-history")["arms"][FINAL]
    assert seller["pin"]==PIN and seller["passed"]==320 and not seller["charges"]
    assert seller["holdout"]["passed"]==34 and seller["labels"]["passed"]==60
    assert not seller["lost"] and not seller["changed_wins"] and not seller["holdout"]["changed_wins"]
    assert not any(seller["labels"][k] for k in ("new","lost","protected"))
    for name,field,expected,guards in (
        ("relay-joint","passed",dict(compass=240,labels=60,new=102),("added","lost","changed")),
        ("restart-joint","clean",dict(stock=240,fresh=32),("added","protected")),
        ("choice-joint","passed",dict(book=364,clock=272,vase=68),
         ("losses","new_faults","protected","more","contact_changes","changed_ambiguous")),
        ("entry-joint","clean",dict(candle=40,carafe=33,skillet=94,pressure=20,teapot=29,shared=15),
         ("added","protected","lost")),
        ("entry-challenge","clean",dict(teapot=16,skillet=10,shared=16,carafe=11),("added","protected","lost")),
    ):
        arm=read(name)["arms"]["combined" if name.startswith("entry") else FINAL]
        assert arm["sha256"]==PIN
        for k,v in expected.items():
            r=arm.get("panels",arm)[k]
            assert r[field]==v and not any(r[i] for i in guards), (name,k)
    choice=read("choice-joint")["arms"][FINAL]["panels"]
    legacy=read("choice-joint")["arms"][FINAL]["legacy"]
    assert legacy["owners"]["correct"]==104 and legacy["owners"]["receipts"]==56
    assert [sum(p[k] for p in legacy["panels"].values()) for k in ("cases","passed","orders")]==[1434,1270,654]
    for r in legacy["panels"].values():
        assert not any(r[k] for k in ("changed_ambiguous","added_unsafe","losses","contact_changes","more","protected"))
    assert sum(p["orders"] for p in choice.values())==366
    assert [sum(len(p[k]) for p in choice.values()) for k in ("prohibited","wrong_edits","ambiguous")]==[48,2,72]
    stock=read("stock-check")[FINAL]
    assert stock["pin"]==dict(bytes=899916,sha256=PIN)
    for k,v in stock.items():
        if k!="pin":
            assert not any(v[i] for i in ("lost","changed_success","new","contacts_changed")),k
    assert [stock[k]["clean"] for k in ("trivet","bowl","releases")]==[240,180,40]
    ledger=read("ledger")["arms"]
    assert ledger[FINAL]["pin"]==PIN and len(ledger["ledger"]["added"])==2
    seq=read("sequence")
    assert seq["joint_source"]==PIN and seq["control"]==read("sources")["control"]
    rows=seq["panels"]
    for k,r in rows["combined"].items():
        assert not r["rows"] and r["clean"]==rows["v35"][k]["clean"]
    assert rows["combined"]["sequence"]["charges"]==160
    assert rows["separate"]["sequence"]["clean"]==240 and len(rows["separate"]["approval"]["lost"])==4
    for mode in ("v35","combined","separate","purpose","ordinary"):
        for panel,item in rows[mode].items():
            old=rows["v35"][panel]["rows"]
            merged={k:seq["records"][h] for k,h in {**old,**item["rows"]}.items()}
            assert len(merged)==item["cases"]
            assert sum(r["ok"] for r in merged.values())==item["clean"]
            assert sum(not r["ok"] and r["paid"] for r in merged.values())==item["charges"]
            if mode in ("purpose","ordinary"):
                assert not item["lost"] and not item["protected"]
                for k,r in merged.items():
                    base=seq["records"][old[k]]
                    if base["ok"]: assert all(r[j]==base[j] for j in base if j!="detail")
    assert [rows["ordinary"][k]["clean"] for k in ("approval","fresh","adverse","sequence","purpose")]==[80,124,28,240,64]
    return dict(remaining_relay=6,remaining_bowl=4,remaining_entry=27,remaining_challenge=28,
                choice_charges=48,choice_edits=2,legacy_nonpasses=979,legacy_sequence_charges=160)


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
    assert [sum(v["passed"] for v in joint["arms"][k]["panels"].values()) for k in ("base",FINAL)]==[222,224]
    mat=read("matrix")
    assert mat["cases"]==4156 and len(mat["arms"])==8
    assert not read("matrix",OLD)["arms"]["qasec"]["changes"]
    prior_matrix=read("matrix",HERE.parent/"v34-plan")
    groups={**prior_matrix["groups"],**prior_matrix["arms"]["dcis"]["changes"]}
    assert len(groups)==49 and sum(g["cases"] for g in groups.values())==4156
    assert sum(g["after"] for g in groups.values())==3177
    for k,v in mat["arms"].items():
        assert not v["changes"]
        assert v["sha256"]==pins[k]["sha256"] and not any(v["flags"].values()) and v["passed"]==3177
    prior=read("preserve")["arms"]
    assert prior["base"]["groups"]==prior[FINAL]["groups"]
    assert sum(v["cases"] for v in prior[FINAL]["groups"].values())==1318
    endpoints=read("endpoints")["arms"]
    assert endpoints["base"]==endpoints[FINAL]
    assert [sum(r[k] for r in endpoints[FINAL].values()) for k in ("after","cases")]==[245,372]
    reserve=read("reserve")["arms"]
    assert reserve[FINAL]==dict(reserve["base"],sha256=PIN)
    assert reserve[FINAL]["cases"]==192 and reserve[FINAL]["orders"]==50
    gates=read("gates")
    assert gates==dict(read("gates",OLD),**pins[FINAL],team=gates["team"])
    assert gates["team"][-1]=="worst 0" and gates["team"][0].startswith("artifact "+PIN)
    b=read("build")
    assert b["ok"] and b["artifact_sha256"]==PIN and b["artifact_bytes"]==899916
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
        load("baseline")["control"]("--working" in sys.argv)
        pins=load("sources")["make"](root)
        assert pins==read("sources") and pins["trials"][FINAL]["sha256"]==PIN
        # Compare the original serialization so integer line numbers remain unambiguous.
        mapped=load("structure")["inspect"](root,HERE/"sources-Codex.json")
        assert json.dumps(mapped,indent=1,sort_keys=True)+"\n"==(HERE/"structure-Codex.json").read_text()
    print(json.dumps(dict(control=pins["control"],proposed=pins["trials"][FINAL],remaining=shop_checks(),
                          diagnostic_only=dict(amount=472,of=516,question_pairs=64,remaining_charges=44),
                          interaction=interaction(pins["trials"]),
                          replay=controls(pins["trials"]),release=False),indent=1))
    if "--release" in sys.argv:
        raise SystemExit("Release blocked by remaining authorization failures")
