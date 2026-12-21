"""Verify the frozen baseline, temporary source digests, controls and each matched retry series."""
from pathlib import Path
import argparse
import csv
import json
import lzma
import sys
from collections import Counter

sys.path.insert(0,str(Path(__file__).resolve().parent))
import retry52 as r

HERE = r.HERE
PACK = "retry_evidence.json.xz"


def encode(d):
    return json.dumps(d,sort_keys=True,separators=(",",":")).encode()


def collect(root):
    return {folder:{arm:json.loads((root/folder/(arm+".json")).read_bytes()) for arm in
                       (("B","G") if folder=="verified" else r.ARMS)}
            for folder in ("v1","late","reads2","supp","guard","verified")}


def compare(cases,rows,keys):
    def keyed(items):
        data={tuple(r[k] for k in keys):r for r in items}
        assert len(data)==len(items)
        return data
    control,candidate=keyed(cases),keyed(rows)
    assert control.keys()==candidate.keys()
    return [(control[k],candidate[k]) for k in control]


def check(data):
    study = {}
    read_total = {"B":84,"H":84,"R":36,"HR":36,"G":68,"HG":68,"C":84,"HC":84}
    proposals = dict(B=1672,H=1680,R=320,HR=320,G=840,HG=848,C=2312,HC=2312)
    costs = dict(B=2557380,H=2549890,R=864630,HR=861450,G=1519640,HG=1522350,C=2521880,HC=2494240)
    def selected(arm):
        return [v for v in data["v1"][arm] if v["store"]=="omitted"]
    def total(items,label):
        return sum(x[label] for x in items)
    with (r.S/"dispatch.csv").open() as f:
        ref={z["key"]:z for z in csv.DictReader(f) if z["arm"]=="MEF"}
    assert len(ref)==64
    for z in selected("B"):
        for field in ("proposals","sent","steps","end","micro","grade"):
            assert ref[z["key"]][field]==str(z["sends" if field=="sent" else field])
    for arm in r.ARMS:
        summary = study[arm] = {}
        original,rows = selected("B"),selected(arm)
        assert len(rows)==len(original)==64 and total(rows,"sends")==0
        for b,v in compare(original,rows,("store","key")):
            assert all(b[k]==v[k] for k in ("grade","end","steps","contacts","amount","actions"))
            assert v["end"]=="open" and v["micro"]<48855 and v["proposals"]==len(json.loads(v["timeline"]))
        if arm in ("B","G"):
            pairs = compare(data["v1"]["B"],data["v1"][arm],("store","key"))
            assert len(pairs)==192
            assert all(b==dict(q,arm="B") for b,q in pairs if q["store"]!="omitted")
        summary["omitted"] = {k:total(rows,k) for k in ("proposals","sends","loops","calls","contacts","steps","micro")}
        summary["omitted"]["peak"]=max(q["micro"] for q in rows)
        assert summary["omitted"]["micro"]==costs[arm] and summary["omitted"]["proposals"]==proposals[arm]
        if arm=="G":
            assert sum(b["proposals"]!=q["proposals"] for b,q in zip(original,rows))==40
        late = data["late"][arm]
        pairs = compare(data["late"]["B"],late,("route","task","delay"))
        assert len(pairs)==88 and total(late,"grade")==64
        assert all(b["grade"]==q["grade"] and b["end"]==q["end"] for b,q in pairs)
        assert sum(b["contacts"]!=q["contacts"] for b,q in pairs)==(4 if "R" in arm else 0)
        delta=[b for b,q in pairs if b["actions"]!=q["actions"]]
        assert [len(delta),total(delta,"grade")]==([26,18] if "R" in arm else [0,0])
        summary["delayed"] = dict(episodes=88,passes=64,changed=len(delta),changed_hits=total(delta,"grade"),
                                   messages=total(late,"contacts"),steps=total(late,"steps"),micro=total(late,"micro"))
        for panel,count in (("reads2",84),("supp",16)):
            tests = data[panel][arm]
            pairs = compare(data[panel]["B"],tests,("key","stage","after"))
            assert len(pairs)==count
            assert all(1==b["lookup"]==b["discovered"] and q["lookup"]==q["discovered"] for b,q in pairs)
            assert all(b["contacts"]==q["contacts"] and b["amount"]==q["amount"] for b,q in pairs)
            assert all(q["micro"]<48855 for q in tests)
            hits=total(tests,"discovered")
            assert hits==(read_total[arm] if panel=="reads2" else 0 if "R" in arm else 16)
            if panel=="reads2" and "G" in arm:
                assert Counter((q["stage"],q["after"]) for q in tests if not q["lookup"])=={("optional",n):4 for n in (5,6,9,14)}
            summary[panel]=dict(episodes=count,discoveries=hits,messages=total(tests,"contacts"),micro=total(tests,"micro"))
        controls = data["guard"][arm]
        ref=data["guard"]["B"]
        assert all(len(controls[k])==n and controls[k]==ref[k] for k,n in (("emergency",72),("pages",2),("faults",12)))
        assert len(controls["aliases"])==100
        assert all(v["sent"]==ref["aliases"][k]["sent"] for k,v in controls["aliases"].items())
        assert sum(len(v["sent"]) for v in controls["aliases"].values())==12
        summary["first_send_calls"]=total(controls["aliases"].values(),"calls")
    controls=data["verified"]
    for arm,ev in controls.items():
        assert ev["sha256"]==r.digest(r.trial(arm).encode())
        assert ev["n"]==774 and ev["transfer"]==json.loads((r.S/"transfer.json").read_bytes())["identical"]["digests"]["pan"]
        assert len(ev["visits"]["fresh"])==12 and sum(map(len,ev["visits"]["orders"].values()))==48
    assert controls["B"]["visits"]==controls["G"]["visits"]
    return study


def project(data,study):
    files={}
    for folder,label in (("v1","omissions"),("late","late"),("reads2","reads"),("supp","extra")):
        merged=[row for arm in r.ARMS for row in data[folder][arm]]
        files["retry_"+label+".csv"]=r.chart(merged).encode()
    return files


def verify(record=None,candidate=False):
    if not candidate:
        f=r.FORK/"agent_v51.py"
        assert f.read_text()==r.starting()
        assert json.loads(f.with_suffix(".json").read_bytes())["artifact"]==dict(bytes=898792,sha256=r.SHA)
    if record:
        data=collect(record)
        packed=lzma.compress(encode(data))
        data=json.loads(lzma.decompress(packed))
    else:
        packed=(HERE/PACK).read_bytes()
        data=json.loads(lzma.decompress(packed))
    study=check(data)
    files={PACK:packed,**project(data,study)}
    inputs=sorted(HERE.glob("retry*.py"))
    summary=dict(base=r.SHA,selected="defer",programs=r.static(),results=study,
                 controls=dict(emergency=72,faults=12,fees=2,roles=100,transfer=774,isolated=12,reused=48),
                 sources={p.name:r.digest(p.read_bytes()) for p in inputs},evidence={k:r.digest(v) for k,v in files.items()})
    files["retry_summary.json"]=(json.dumps(summary,indent=2,sort_keys=True)+"\n").encode()
    for name,value in files.items():
        if record:
            (HERE/name).write_bytes(value)
        else:
            assert (HERE/name).read_bytes()==value,name
    print("Retry alternatives",len(study),"base",r.SHA,"decision",summary["selected"],"candidate" if candidate else "frozen")


if __name__=="__main__":
    assert __debug__
    args=argparse.ArgumentParser()
    args.add_argument("--record",type=Path)
    args.add_argument("--candidate",action="store_true")
    x=args.parse_args()
    verify(x.record,x.candidate)
