"""Audit the recorded plan without raw provider data. Run with assertions enabled."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import ast,json,runpy,sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
S=runpy.run_path(str(HERE/"sources-Codex.py"))
PIN=S["PIN"]
read=lambda k:json.loads((HERE/(k+"-Codex.json")).read_bytes())
digest=lambda obj:sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()


def methods(path):
    tree=ast.parse(path.read_bytes())
    scope={}
    for cls in tree.body:
        if not isinstance(cls,ast.ClassDef):continue
        for fn in cls.body:
            name=(cls.name,fn.name) if isinstance(fn,ast.FunctionDef) else None
            if name in {("Interview","note_reply"),("Interview","offer_choices")}:
                assert name not in scope
                scope[name]=ast.dump(fn)
                fn.body=[]
    return ast.dump(tree),scope


def sources():
    inputs=read("sources")
    pins=inputs["trials"]
    with TemporaryDirectory() as work:
        root=Path(work)/"trial"
        assert inputs==S["generate"](root)
        tree,scope=methods(root/"base.py")
        for arm,wanted in (("a",{"note_reply"}),("c",{"offer_choices"}),("ac",{"note_reply","offer_choices"})):
            changed,observed=methods(root/(arm+".py"))
            assert changed==tree and observed.keys()==scope.keys()
            assert {k[1] for k,v in observed.items() if v!=scope[k]}==wanted
    assert len(pins)==8 and pins["base"]["sha256"]==PIN
    assert pins["ac"]["bytes"]==896335 and pins["ac"]["room"]==3664
    if "--current" in sys.argv:
        assert all(sha256((FORK/p).read_bytes()).hexdigest()==PIN for p in ("agent.py","dist/agent.py"))
    for stem in ("history","matrix","pools","grid"):
        d=read(stem)
        if stem!="matrix":assert d.get("control",d.get("sha256"))==PIN
    return pins


def history():
    data=read("history")
    rows=data["episodes"]
    pools=read("pools")["episodes"]
    assert len(rows)==len(pools)==74 and len({(r["cell"],r["task"]) for r in rows})==74
    assert all((r["cell"],r["task"],r["correct"])==(p["cell"],p["task"],p["credit"]) for r,p in zip(rows,pools))
    assert Counter((r["ending"],r["correct"]) for r in rows)=={
        ("ordered",True):46,("declined",True):5,("ordered",False):11,("declined",False):12}
    assert [sum(r[k] for r in rows) for k in ("steps","calls","contacts","holds","readd")]==[2569,1392,204,69,4]
    assert sum(r["attempts"]>1 for r in rows)==22 and sum(r["attempts"]>1 and r["correct"] for r in rows)==17
    assert sum(r["readd"]>0 for r in rows)==3
    assert Counter(q["line"] for r in rows for q in r["decisions"] if q["method"]=="purchase_hold" and q["reason"]!="clear")=={13776:23,13799:13}
    assert sorted(sum(q["verdict"] is False for q in p["reviews"]) for p in pools)[-2:]==[1,12]
    for r,p in zip(rows,pools):
        if r["outcome"]=="declined after budget down":
            assert "eligible" not in p["pools"][-1]["first"]
        if r["ending"]=="ordered" and not r["correct"]:
            last=[q for q in r["decisions"] if q["method"]=="purchase_hold"][-1]
            assert last["line"]==13810 and last["reason"]=="clear"
        if r["outcome"]=="stock / not_the_best_option":
            q=p["reviews"][-1]
            assert q["objective"]=="cheapest" and q["verdict"] and q["proposals"]==0
    multi=[r for r in rows if r["n"]>1]
    assert (len(multi),sum(r["correct"] for r in multi),sum(r["items"] for r in multi),sum(r["n"] for r in multi))==(14,5,37,72)
    assert Counter(p for r in multi for p in r["positions"])=={"correct":37,"declined":24,"needs_not_found":8,"request_not_met":3}
    return data["totals"]["outcomes"]


def safety(pins):
    evidence=read("authority-check")["arms"]
    for k in pins:
        r=evidence["trial" if k=="a" else k]
        assert r["sha256"]==pins[k]["sha256"]
        for g,n,old,new in (("fresh",68,30,60),("whole",12,8,12),("prior",64,46,48)):
            ref=evidence["trial" if k!="base" and "a" in k else "base"][g]
            assert r[g]==ref and ref["cases"]==n and ref["passed"]==(new if k!="base" and "a" in k else old)
            assert not any(ref[a] for a in ("losses","more","new_charges","changed_wins","lost_edits"))
    assert len(evidence["unsafe"]["fresh"]["losses"])==10 and len(evidence["imposed"]["fresh"]["losses"])==4
    b=read("authority-boundary")["arms"]
    for name,want in (("base",(12,196,356)),("ac",(28,252,404))):
        r=b[name]
        assert (r["passed"],sum(t["steps"] for t in r["rows"].values()),sum(t["attempts"] for t in r["rows"].values()))==want
    assert b["ac"]["rows"]==b["trial"]["rows"]==b["acb"]["rows"]
    assert all(b["ac"]["rows"][i]==v for i,v in b["base"]["rows"].items() if v["correct"])
    assert [sum(v["correct"] and not b[k]["rows"][i]["correct"] for i,v in b["base"]["rows"].items())
            for k in ("early","first")]==[2,1]
    amounts=read("authority-amount")["arms"]
    assert [amounts[k]["passed"] for k in ("base","a","r","l","arl")]==[26,28,34,26,42]
    assert len(amounts["sticky"]["losses"])==2
    joint=read("joint")["arms"]
    assert all(joint[k]==joint["base"] for k in pins)
    assert (joint["ac"]["cases"],joint["ac"]["correct"],len(joint["ac"]["unauthorized"]))==(48,28,20)
    assert len(joint["sticky"]["lost"])==8
    prop=read("property")["arms"]
    for n,goal in (("base/exact",(36,0)),("ac/exact",(52,0)),("ac/any",(56,4))):
        assert (prop[n]["passed"],len(prop[n]["lost"]))==goal
    assert all(prop[k+"/original"]["rows"][i]==ref for k in ("base","a","c","ac")
               for i,ref in joint[k]["rows"].items())
    assert len(prop["ac/exact"]["unsafe"])==12


def selection(pins):
    h=read("choice-history")["totals"]
    assert [h[k]["counts"]["step_spellings"] for k in ("base","trial")]==[1195,74]
    assert h["trial"]["sha256"]==pins["c"]["sha256"] and h["trial"]["complete"]==74
    checks=read("choice-check")["arms"]
    assert all(checks["trial"][k]==v for k,v in checks["base"].items() if k not in ("sha256","bytes"))
    assert len(checks["unsafe"]["fresh_failed"])==18 and len(checks["guarded"]["alias_exposures"])==10
    basket=read("basket-check")
    assert not basket["passes"] and len(basket["changes"])==10 and len(basket["protected_changes"])==2
    assert basket["arms"]["visible"]["sha256"]==pins["b"]["sha256"]
    left,right=[basket["arms"][k]["original"] for k in ("base","exchange")]
    assert sum(not v["charge"] and bool(right[k]["charge"]) for k,v in left.items())==7
    assert sum(bool(v["charge"]) and not right[k]["charge"] for k,v in left.items())==3
    assert (left["wrong-choice"]["charge"],right["wrong-choice"]["charge"])==(1200,1380)
    recovery=read("recovery")["arms"]
    for v in ("base","ac"):
        for mode,loss in (("base",0),("two",8),("all",24)):
            for extra in (0,1):
                arm=recovery[f"{v}/{mode}/{extra}"]
                assert arm["cases"]==112 and len(arm["gained"])==extra and len(arm["lost"])==loss+extra
                assert arm["rows"]==recovery[f"base/{mode}/{extra}"]["rows"]


def regression(pins):
    grid=read("grid")
    totals=grid["results"]["v29"]["totals"]
    assert set(totals)=={"control"}|set(pins)-{"base"}
    assert all(row==totals["control"] for row in totals.values())
    assert [totals["control"][k] for k in ("complete","wins","changed")]==[74,51,0]
    past=read("past")["results"]
    assert all(v["totals"]["ac"]==v["totals"]["control"] and not any(x["changes"] for x in v["exceptions"]) for v in past.values())
    assert [sum(r["totals"]["ac"][k] for r in past.values()) for k in ("cases","complete","wins","repeated_wins","changed")]==[296,288,201,68,0]
    matrix=read("matrix")
    base=matrix["arms"]["base"]["groups"]
    assert matrix["v29_reproduced"] and len(base)==49 and sum(v["cases"] for v in base.values())==4156
    cmp,end,res=[read(stem)["arms"] for stem in ("compare","endpoints","reserve")]
    for k,p in pins.items():
        row=matrix["arms"][k]
        assert row["sha256"]==p["sha256"] and row["groups"]==base and not any(row["flags"].values())
        if k!="base":assert grid["trials"][k]==p["sha256"]
        assert all(g==cmp["base"][n] for n,g in cmp[k].items()) and end[k]==end["base"]
        assert res[k]["orders"]==50 and res[k]["cases"]==192 and res[k]["signature"]==res["base"]["signature"]
    ret=read("retention")["arms"]
    assert sum(r["cases"] for r in ret["ac"].values())==404
    assert all(r==ret["base"][k] for k,r in ret["ac"].items() if k!="cancellation")
    assert len(ret["ac"]["cancellation"]["changed"])==2 and len(ret["ac"]["pairs"]["failed"])==6
    assert end["ac"]["targeted"]["after"]==112
    paired=read("paired")
    assert paired["working"]==PIN and sum(r["identical"] for r in paired["paired"].values())==792
    gates,build=read("gates"),read("build-check")
    assert build["artifact_sha256"]==pins["ac"]["sha256"]==gates["sha256"]==paired["prior"]["tested"]
    assert build["ok"] and build["similarity_ok"] and not gates["static_findings"] and gates["independent_equal"]
    assert (gates["current_passed"],gates["duties"],gates["holds"])==(49,67,56)
    r=gates["recovery"]
    assert r["cases"]==672 and r["orders"]==156 and not any(r[k] for k in
        ("invalid_or_unfinished","changed_call_traces","new_orders","lost_orders","switched_orders"))
    return totals["ac"]


if __name__=="__main__":
    assert __debug__
    pins=sources()
    outcomes=history()
    safety(pins)
    selection(pins)
    replay=regression(pins)
    records={p.stem:digest(json.loads(p.read_bytes())) for p in sorted(HERE.glob("*-Codex.json")) if p.name!="audit-Codex.json"}
    print(json.dumps(dict(control=PIN,trial=pins["ac"],outcomes=outcomes,replay=replay,
        evidence=records,scope="A and C only for a later isolated build. No deployment clearance."),indent=1))
