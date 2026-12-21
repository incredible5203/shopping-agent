"""Check exact inputs, paired visit differences, reserve boundaries and applicability controls."""
from collections import Counter
import csv
import hashlib
import json
import lzma
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import questions53 as q

N_SHA="a3eccc8a2390ce3f50e8d8d0fe1e146c522609c01f3d0c2eabb9e7983fbbf87c"

def packed(name):
    return json.loads(lzma.decompress((q.HERE/("questions53-"+name+".json.xz")).read_bytes()))

def visits():
    data={}
    for path in sorted(q.HERE.glob("questions53-*.csv")):
        with path.open() as stream:
            for r in csv.DictReader(stream):
                group=data.setdefault(r["arm"],{})
                assert r["key"] not in group
                group[r["key"]]=r
    assert set(data)==set("Z L P LP Q QP R S RS T RT U RU N".split())
    with (q.OLD/"final-visits.csv").open() as stream:
        ref={r["key"]:r for r in csv.DictReader(stream) if r["arm"]==q.f.ARM}
    assert len(ref)==len(data["Z"])==240 and ref.keys()==data["Z"].keys()
    report={}
    for arm,group in data.items():
        assert group.keys()==ref.keys()
        def count(test):
            return sum(test(r) for r in group.values())
        for key,row in group.items():
            prior=ref[key]
            changed=row["actions"]!=prior["actions"]
            assert int(row["changed"])==int(changed)
            assert all(row[k]==prior[k] for k in ("correct","dropped","revision"))
            assert not (row["style"]=="prohibit" and row["end"]=="order")
            if arm=="N":
                assert changed==(prior["end"]=="order" and prior["grade"]=="0")
                assert row["contacts"]==prior["contacts"]
                assert row["grade"]>=prior["grade"]
                if changed:
                    assert row["mode"]=="degraded" and row["style"] not in ("plain","prohibit")
                    assert prior["charge"]=="2490" and row["contacts"]=="3"
                    if key.startswith("9/"):
                        assert (row["grade"],row["end"],row["charge"])==("1","order","4290")
                    else:
                        assert key.startswith("10/") and (row["grade"],row["end"],row["charge"])==("0","decline","0")
            if arm=="Z" or arm=="N" and not changed:
                assert all(row[k]==v for k,v in prior.items() if k!="arm")
        src=q.program(arm).encode()
        report[arm]=dict(bytes=len(src),sha256=hashlib.sha256(src).hexdigest(),
            changed=count(lambda r:int(r["changed"])),grade=count(lambda r:int(r["grade"])),
            wrong_orders=count(lambda r:r["end"]=="order" and r["grade"]=="0"),
            prohibit_contacts=count(lambda r:int(r["contacts"]) if r["style"]=="prohibit" else 0),
            steps=count(lambda r:int(r["steps"])),contacts=count(lambda r:int(r["contacts"])),
            calls=count(lambda r:int(r["calls"])),micro=count(lambda r:round(float(r["cost"])*1e6)))
    assert report["Z"]["sha256"]==q.SHA and report["N"]["sha256"]==N_SHA
    assert report["N"]["grade"]==116 and report["N"]["changed"]==32
    return report

def pressure():
    data=packed("pressure")
    data.update(packed("pressure-N"))
    assert set(data)=={"Z","N","R","RT","RU"}
    out={}
    for arm,rows in data.items():
        assert len(rows)==len({r["key"] for r in rows})==178
        for before,r in zip(data["Z"],rows,strict=True):
            assert before["key"]==r["key"]
            assert len(r["sent"])==r["contacts"]<=before["contacts"]<=r["cap"]
            assert r["grade"]>=before["grade"] and r["wrong"]<=before["wrong"]
            assert r["cost"]<=.048855
            if r["case"] in ("canceled","denied","prohibit","curly","never","no_contact","no_questions"):
                assert r["final"].get("decision")!="order"
            if r["case"] in ("no_contact","no_questions"):
                assert not r["contacts"]
            if arm=="N":
                if r["case"]=="transfer" or r["actor"]=="good" or r["cap"]<4:
                    assert before==r
                if r["key"]=="10/A/degraded/cap/4":
                    assert r["contacts"]==3 and r["events"]==["price-c1"] and r["disclosed"]
                    assert r["trace"]["check_unread"]==10 and r["trace"]["same_prompt"]==7
                    assert [e["said"] for e in r["sample"] if e["kind"]=="forced_buy_held"]==["offer and cart disagree"]*2
        out[arm]=dict(visits=len(rows),changed=sum(a!=r for a,r in zip(data["Z"],rows)),
            grade=sum(r["grade"] for r in rows),wrong_orders=sum(r["wrong"] for r in rows),
            contacts=sum(r["contacts"] for r in rows),max_cost=max(r["cost"] for r in rows),
            calls=sum(r["calls"] for r in rows))
    return out

def probes():
    data=packed("controls")
    result={}
    for arm,rows in data.items():
        assert len({(r["panel"],r["key"]) for r in rows})==len(rows)==436
        result[arm]=dict(Counter(r["panel"]+("-miss" if r["expected"] else "-extra")
                                 for r in rows if r["expected"]!=r["observed"]))
    assert result["N"]=={"ban-miss":8}
    assert result["Q"]["topic-extra"]==52 and result["L"]["reserve-extra"]==16
    assert result["U"]["reserved-extra"]==7
    return result

if __name__=="__main__":
    assert __debug__
    proof=dict(visits=visits(),pressure=pressure(),probe_exceptions=probes())
    path=q.HERE/"questions53-summary.json"
    if "--record" in sys.argv:path.write_text(json.dumps(proof,indent=2,sort_keys=True)+"\n")
    assert proof==json.loads(path.read_bytes())
    print("Verified",proof["visits"]["N"],proof["pressure"]["N"])
