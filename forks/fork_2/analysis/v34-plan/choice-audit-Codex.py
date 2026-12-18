"""Verify the stored local choice comparisons, adverse controls and causal swaps."""
from hashlib import sha256
from pathlib import Path
import json
import runpy

HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE / "choice-Codex.py"))
P = runpy.run_path(str(HERE / "capacity-Codex.py"))
READ = lambda path:json.loads(path.read_bytes())
PACK = lambda row:sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]


def verify():
    shop = READ(HERE/"choice-store-Codex.json")
    trace = READ(HERE/"choice-trace-Codex.json")
    old = READ(HERE.parent/"v33-build/choice-Codex.json")
    checked = READ(HERE.parent/"v33-build/choice-clarified-Codex.json")
    raw = C["source"]()
    room = P["compact"](raw)
    h,r = C["hue"](room),C["replacement"](room)
    both = C["replacement"](h)
    assert C["hue"](r)==both
    assert len(h)-len(room)==301 and len(r)-len(room)==398
    variants = dict(v33=raw,room=room,hue=h,revise=r,selected=both,label=C["trial"](room),
                    both=C["replacement"](C["trial"](room)),unguarded=C["wide"](room),
                    sticky=C["sticky"](room),no_history=C["replacement"](room,False))
    def pin(code,arm):
        assert len(code.encode()) == arm["bytes"] < 900000
        assert sha256(code.encode()).hexdigest()==arm["sha256"]
    for record in (shop,trace):
        assert all(PACK(row)==k for k,row in record["records"].items())
    for key,value in variants.items():
        pin(value,shop["arms"][key])
    for key,value in dict(v33=raw,hue=h,revise=r,both=both,seller=P["store"](room),all_three=P["store"](both)).items():
        pin(value,trace["arms"][key])
    reports = {key:arm["panels"] for key,arm in shop["arms"].items()}
    assert set(variants)==set(reports)
    base = reports["v33"]
    assert sum(g["cases"] for g in base.values())==854
    assert sum(g["ambiguous"] for g in base.values())==128
    for family in ("entry","pair","clarified"):
        for key,digest in base[family]["rows"].items():
            before = checked["arms"]["v33"]["rows"][key] if family=="clarified" else old["records"][old["arms"]["v33"][family]["rows"][key]]
            row = shop["records"][digest]
            assert row["public"]==before["public"] and row["states"]==before["states"]
            if family=="clarified":
                assert before["allowed"] is True and row["allowed"] is None
            else:
                assert row["allowed"]==before["allowed"]
    for arm,gains in (("room",0),("hue",78),("revise",42),("selected",144)):
        groups = reports[arm]
        assert sum(len(g["gains"]) for g in groups.values())==gains
        for group,row in groups.items():
            assert not any(row[k] for k in ("losses","added_unsafe","protected","contact_changes","changed_ambiguous"))
            assert row["orders"]==base[group]["orders"] and row["contacts"]==base[group]["contacts"]
            assert set(row["more"]) <= set(row["gains"])
            assert not row["more"] or group=="entry" and len(row["more"])==4
            if arm=="room":
                assert row["observations"]==base[group]["observations"]
    assert len(reports["label"]["surface"]["changed_ambiguous"])==36
    assert len(reports["no_history"]["history"]["losses"])==8
    assert sum(len(g["losses"]) for g in reports["sticky"].values())==118
    assert sum(len(g["changed_ambiguous"]) for g in reports["unguarded"].values())==70
    selected = reports["selected"]
    assert selected["surface"]["passed"]==144 and selected["fresh"]["passed"]==90
    assert len(base["surface"]["edits"])==24 and not selected["surface"]["edits"]
    assert len(selected["fresh"]["edits"])==len(base["fresh"]["edits"])==6
    assert selected["entry"]["totals"]==dict(models=838,steps=465,cost=.2514)
    for key in selected["entry"]["more"]:
        before,after = (shop["records"][panel["entry"]["rows"][key]] for panel in (base,selected))
        assert before["models"]+1 == after["models"] and before["steps"] == after["steps"]
    rows = trace["arms"]
    def fetch(arm,group,key):
        return trace["records"][rows[arm][group][key]]
    for arm,correct in (("v33",10),("hue",16),("revise",10),("both",18),("seller",10),("all_three",24)):
        data = rows[arm]
        assert not data["losses"] and not data["protected"] and len(data["rows"])==28
        assert len(data["failed"])==28-correct and len(data["entry"])==14
        for key in data["entry"]:
            old,new = (fetch(a,"entry",key) for a in ("v33",arm))
            assert all(old[k]==new[k] for k in old if k!="states")
    assert len(rows["v33"]["interventions"])==12
    for key in rows["v33"]["interventions"]:
        repaired,actual = fetch("v33","interventions",key),fetch("all_three","rows",key)
        assert not fetch("v33","rows",key)["correct"] and repaired["correct"]
        assert all(actual[k]==repaired[k] for k in actual if k!="states")
    for route in ("direct","finish"):
        x = fetch("all_three","rows","store then valid/"+route)
        assert x["states"]["refusal"]["term"]==[1652,False]
        assert x["states"]["final"]["term"]==[2300,False] and x["paid"]==1653
    for value in ("strict","inclusive"):
        row = fetch("both","entry","single/"+value)
        assert row["states"][0]["term"]==[1651,value=="strict"] and not row["paid"]
        assert row["messages"]==["May I place the order?"]
        assert fetch("both","entry","single/direct "+value)["paid"]==(0 if value=="strict" else 1651)
    joint = runpy.run_path(str(HERE/"sources-Codex.py"))
    code = room
    for op in joint["FINAL"]:
        code = joint["OPS"][op](code)
    latest = READ(HERE/"choice-final-Codex.json")
    extra = READ(HERE/"choice-trace-final-Codex.json")
    for record in (latest,extra):
        pin(code,record["arms"][joint["FINAL"]])
        assert all(PACK(row)==k for k,row in record["records"].items())
    assert latest["arms"]["v33"]==shop["arms"]["v33"] and latest["inputs"]==shop["inputs"]
    assert latest["arms"][joint["FINAL"]]["panels"]==selected
    assert all(latest["records"][k]==shop["records"][k] for k in latest["records"])
    assert extra["records"]==trace["records"]
    assert all(extra["arms"][key]==item for key,item in rows.items())
    assert all(extra["arms"][joint["FINAL"]][key]==value for key,value in rows["all_three"].items()
               if key not in ("sha256","bytes"))
    print("Verified 10 store variants, 854 graded and 128 ungraded paths per variant, 12 causal swaps, 6 entry/stock arms and the joint source.")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    verify()
