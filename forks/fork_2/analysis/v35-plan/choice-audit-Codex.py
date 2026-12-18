"""Verify the stored offer diagnostics and optional combined-source comparison."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import runpy

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/"choice-Codex.py"))
P=runpy.run_path(str(HERE.parent/"v34-plan/capacity-Codex.py"))
READ=lambda path:json.loads(path.read_bytes())


def check_rows(data):
    for ref,record in data["records"].items():
        assert ref==sha256(json.dumps(record,sort_keys=True).encode()).hexdigest()[:20]


def verify(control,panel=None,owners=None):
    raw=C["control"](control)
    spare=P["compact"](raw,5)
    source=C["apply"](spare)
    assert len(source.encode())==897851 and len(source)-len(spare)==295
    assert sha256(source.encode()).hexdigest()=="375b707236cc21867b60635bef83f503ec9771498df64fbcb0bcf97fe0a76d7b"
    x=READ(HERE/"choice-panel-Codex.json")
    y=READ(HERE/"choice-owners-Codex.json")
    a,b=x["arms"],y["arms"]
    for data in (x,y):
        check_rows(data)
        for key,text in (("v34",raw),("finish",source)):
            current=data["arms"][key]
            assert current["sha256"]==sha256(text.encode()).hexdigest() and current["bytes"]==len(text.encode())
    before,after=a["v34"]["panels"],a["finish"]["panels"]
    prior=READ(HERE.parent/"v34-plan/choice-final-Codex.json")["arms"]["dcis"]["panels"]
    for key,group in before.items():
        if key in prior:
            assert group["observations"]==prior[key]["observations"]
        assert group["observations"]==a["room"]["panels"][key]["observations"]
        result=after[key]
        assert not any(result[k] for k in ("losses","added_unsafe","protected","contact_changes","changed_ambiguous"))
        assert set(result["more"])<=set(result["gains"]) and result["orders"]==group["orders"]
        assert result["contacts"]==group["contacts"]
    assert before["journal"]["passed"]==204 and after["journal"]["passed"]==260
    assert before["new journal"]["passed"]<after["new journal"]["passed"]
    assert after["new entry"]["gains"]
    for name in ("shade","both","unfiltered","all_labels"):
        assert a[name]["panels"]["new entry"]["changed_ambiguous"]
    assert sum(len(g["losses"]) for g in a["sticky"]["panels"].values())>0
    assert len(y["intervention"])==44 and b["v34"]["passed"]==60 and b["finish"]["passed"]==104
    assert b["v34"]["orders"]==b["finish"]["orders"]==56
    assert not any(b["finish"][k] for k in ("losses","increases","contacts","changed","unsafe"))
    for k,ref in y["intervention"].items():
        actual=y["records"][b["finish"]["rows"][k]]
        assert y["records"][ref]["public"]==actual["public"] and actual["correct"]
    if panel:
        data=READ(panel)
        check_rows(data)
        for key,record in data["arms"].items():
            if key=="qasec":
                assert {k:record[k] for k in ("bytes","sha256")}==READ(HERE/"stock-joint-Codex.json")[key]
            assert record["panels"]==(before if key=="v34" else after)
    if owners:
        data=READ(owners)
        check_rows(data)
        for key,record in data["arms"].items():
            if key=="qasec":
                assert {k:record[k] for k in ("bytes","sha256")}==READ(HERE/"stock-joint-Codex.json")[key]
            assert record["rows"]==b[key if key in b else "finish"]["rows"]
    for name in ("v34","finish"):
        rows=a[name]["panels"].values()
        print(name,{k:sum(r[k] for r in rows) for k in ("cases","passed","orders","contacts","ambiguous")})


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--control",type=Path)
    parser.add_argument("--panel",type=Path)
    parser.add_argument("--owners",type=Path)
    args=parser.parse_args()
    verify(args.control,args.panel,args.owners)
