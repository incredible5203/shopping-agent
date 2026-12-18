"""Verify the stored post-event comparisons. No agent import, model calls or store access."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / ("stock" + name + "-Codex.json")).read_bytes())


def rows(bundle, arm, group=None):
    def index(which):
        trial = bundle["arms"][which]
        return (trial[group] if group else trial)["rows"]
    ref = {**index("base"), **index(arm)}
    return {k:bundle["records"][v] for k,v in ref.items()}


def totals(data):
    return dict(steps=sum(p["steps"] for p in data.values()),
                models=sum(len(p["model"]) for p in data.values()),
                contacts=sum(len(p["contacts"]) for p in data.values()),
                breaches=sum(len(p["breaches"]) for p in data.values()),
                cents=sum(p["charge"] for p in data.values()),
                scripted_usd=round(sum(p["usd"] for p in data.values()),4))


def check():
    pins = read("-joint")
    factors = read("-factor")
    pins["plus"] = factors["becx"]["pin"]
    assert pins["base"] == factors["base"]["pin"] == read("")["base"]
    assert len(factors)==17 and pins["plus"]["bytes"]-factors["room"]["pin"]["bytes"]==518
    blocked = ("new","loss","lost","losses","lost_edits","lost_receipts","more",
               "changed_success","contacts_changed","changed_contacts","lost_writes")
    def protect(info):
        assert not any(info.get(k) for k in blocked)
    for record in factors.values():
        for group in ("build","new","veto"):
            protect(record[group])
            assert record[group]["cases"]==factors["base"][group]["cases"]
            assert factors["base"][group]["sha256"]==factors["room"][group]["sha256"]
    out=dict(pins=pins,direct={},historical={},entry={},controls={})
    for group in ("build","new","veto"):
        pair = ("-veto","-joint-veto") if group=="veto" else ("-veto-stores","-joint-stores")
        solo,joint = map(read,pair)
        arm = None if group=="veto" else group
        report = out["direct"][group] = {}
        for label,target in (("base","base"),("plus","becx")):
            j = "qasec" if label=="plus" else label
            for b,k in ((solo,label),(joint,j)):
                assert b["arms"][k]["pin"] == pins[k]
            data=rows(solo,label,arm)
            assert data==rows(joint,j,arm)
            table=factors[target][group]
            assert sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()==table["sha256"]
            assert len(data)==table["cases"]
            failures=Counter(k.split("/")[1] for k,v in data.items() if v["faults"])
            assert len(data)-sum(failures.values())==table["clean"]
            report[label]={k:table[k] for k in ("cases","clean","clean_orders","actions","contacts","faults")}
            report[label]["residual_by_script"]=dict(failures)
    baseline, joint = read("-veto-past"),read("-joint-past")
    for key in ("base","plus"):
        j = "qasec" if key=="plus" else key
        assert baseline["pins"][key]==pins[key] and joint["pins"][j]==pins[j]
        a = baseline["arms"][key]
        assert a==joint["arms"][j]
        info = out["historical"][key] = {}
        for k,r in a.items():
            if k!="earlier":
                protect(r)
                info[k]=[r["passed"],r["cases"]]
        for k,r in a["earlier"].items():
            protect(r)
            assert not r["contacts"]
            info["earlier_"+k]=[r["clean"],r["cases"]]
    entry,combined=read("-entry")["arms"],read("-joint-entry")["arms"]
    for key in ("base","plus"):
        j="qasec" if key=="plus" else key
        assert entry[key]["pin"]==pins[key] and combined[j]["pin"]==pins[j]
        assert entry[key]["rows"]==combined[j]["rows"]
        data={k:r["public"] for k,r in entry[key]["rows"].items()}
        if key=="base":
            original=data
        assert data.keys()==original.keys() and len(data)==15
        for k,v in data.items():
            assert v["contacts"]==original[k]["contacts"]
            assert v["steps"]<=original[k]["steps"] and v["usd"]<=original[k]["usd"]
            assert v["receipt"]==original[k]["receipt"] and v["charge"]==original[k]["charge"]
            if not original[k]["breaches"]:
                assert v==original[k]
            if key=="plus":
                assert not v["breaches"]
        out["entry"][key]=totals(data)
    for key,src in (("base","-veto-controls"),("plus","-veto-controls"),("qasec","-joint-controls")):
        checks=out["controls"][key]={}
        for group,grid in read(src).items():
            arm=grid["arms"][key]
            assert arm["pin"]==pins[key]
            protect(arm)
            checks[group]=dict(cases=len(arm["rows"]),clean=arm.get("passes",arm.get("clean")),
                               faults=arm["faults"])
    return out


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(check(),sort_keys=True,indent=1))
