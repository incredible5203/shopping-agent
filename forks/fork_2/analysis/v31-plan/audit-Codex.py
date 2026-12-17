"""Verify the frozen baseline, reconstruct the trials and check the recorded offline decisions."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import ast,json,runpy,sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"sources-Codex.py"))
PIN,FORK=S["PIN"],S["FORK"]
read=lambda k:json.loads((HERE/(k+"-Codex.json")).read_bytes())
DPT="95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30"


def syntax(path):
    tree=ast.parse(path.read_bytes())
    allowed={"Interview":{"note_reply","offer_choices"},"Request":{"record_spending","same_instruction"}}
    methods={}
    for cls in tree.body:
        if not isinstance(cls,ast.ClassDef) or cls.name not in allowed:continue
        for fn in cls.body.copy():
            if isinstance(fn,ast.FunctionDef) and fn.name in allowed[cls.name]:
                assert fn.name not in methods
                methods[fn.name]=ast.dump(fn)
                if fn.name=="same_instruction":cls.body.remove(fn)
                else:fn.body=[]
    return ast.dump(tree),methods


def sources():
    stamp=json.loads((FORK/"agent_v30.json").read_bytes())
    gate=json.loads((FORK/"dist/gate-v30.json").read_bytes())
    assert stamp["version"]==30 and stamp["build_commit"].startswith("2f6aaac8b")
    assert gate["ok"] and stamp["artifact"]["sha256"]==gate["artifact_sha256"]==PIN
    if "--current" in sys.argv:
        for path in ("agent.py","dist/agent.py"):
            assert sha256((FORK/path).read_bytes()).hexdigest()==PIN
    manifest=read("sources")
    pins=manifest["trials"]
    with TemporaryDirectory() as work:
        root=Path(work)/"trials"
        assert manifest==S["generate"](root)
        tree,base=syntax(root/"base.py")
        for arm in ("d","p","t","dp","dt","pt","dpt"):
            other,methods=syntax(root/(arm+".py"))
            assert tree==other and base.keys()<=methods.keys()
            want=set()
            if "d" in arm:want.add("note_reply")
            if "p" in arm:want.add("offer_choices")
            if "t" in arm:want.update(("note_reply","record_spending","same_instruction"))
            assert {k for k,v in methods.items() if v!=base.get(k)}==want
    assert len(pins)==16 and pins["dpt"]==dict(bytes=897625,sha256=DPT,room=2374)
    return pins


def receipts(pins):
    evidence=read("denial")
    arms=evidence["arms"]
    for k,n in (("base",52),("d",92),("pt",54),("dpt",94)):
        r=arms[k]
        assert r["pin"]==pins[k]["sha256"] and r["cases"]==106 and r["passed"]==n
        assert not r["losses"] and not r["changed_success"] and not r["charged_more"]
        assert all(evidence["legend"][r["rows"][i]]["charged"]>0 for i in r["missed"])
    assert [len(arms[k]["losses"]) for k in ("broad","direct","forced")]==[6,2,2]
    selected=arms["dpt"]
    assert len(selected["more"])==6 and len(selected["contacts"])==4
    for route in ("direct","finish"):
        for k,m in (("base","d"),("d","base")):
            assert evidence["swaps"][k][route]==arms[m]["rows"]["turns/deny/"+route]
    for q in ("Any final instructions?","May I place your order?"):
        ids=selected["rows"]
        def entry(n):return evidence["legend"][ids["entry/"+q+"/"+n]]
        for k,c in (("fresh","control"),("spare","control spare"),("later grant","control later")):
            assert entry(k)==entry(c)
        assert [len(entry(k)["contacts"]) for k in ("fresh","spare","new grant","later grant")]==[1,1,2,2]
    for file,group,n,b,a in (("property-stores","extra",152,64,116),("property-entry","entry",24,12,24)):
        record=read(file)
        data=record["arms"]
        assert data["dpt"]["sha256"]==DPT
        g=data["dpt"]["groups"][group]
        assert g==data["trial"]["groups"][group]
        assert (g["cases"],data["base"]["groups"][group]["passed"],g["passed"])==(n,b,a)
        assert not g["losses"] and not g["changed_wins"] and not g["contacts"]
        if group=="extra":
            for label,count in (("base",84),("dpt",32)):
                rows=[record["legend"][key] for key in data[label]["groups"][group]["rows"].values()]
                assert sum(not row["correct"] and row["charged"]>0 for row in rows)==count
    amounts=read("terms-check")
    terms=amounts["arms"]
    for label,count in (("base",106),("rl",20)):
        rows=[amounts["legend"][key] for key in terms[label]["fresh"]["rows"].values()]
        assert sum(not row["ok"] and row["charged"]>0 for row in rows)==count
    assert terms["rl"]["pin"]==pins["t"]["sha256"]
    for k,n,b,a in (("fresh",288,182,268),("original",46,28,44)):
        g=terms["rl"][k]
        assert (g["cases"],terms["base"][k]["passed"],g["passed"])==(n,b,a)
        assert not any(g[j] for j in ("losses","new_charge","more","altered_success"))
    loops=read("terms-loops")["arms"]
    for k,b,a in (("recovery",9,15),("late",10,14)):
        r=loops["rl"][k]
        assert (loops["base"][k]["passed"],r["passed"])==(b,a)
        assert not r["lost"] and not r["changed_success"]
    joint=read("terms-joint")
    assert joint["sha256"]==DPT and joint["against"]==pins["t"]["sha256"]
    assert all(not v["differences"] for v in joint["panels"].values())
    cross=read("interaction")["arms"]
    assert cross.keys()==pins.keys()
    for arm,groups in cross.items():
        for k,r in groups.items():
            assert not any(r[j] for j in ("losses","changed_success","more","contacts","charged_more"))
    checks={"joint":(64,32,58),"combined":(28,8,16),"receipts":(144,120,128),
            "amounts":(46,28,44),"authority":(68,60,60)}
    retained=0
    for k,g in cross["dpt"].items():
        if k in checks:assert (g["cases"],cross["base"][k]["passed"],g["passed"])==checks[k]
        else:
            assert g==cross["base"][k]
            retained+=g["cases"]
    assert retained==404
    return dict(first_refusal=[106,52,94],independent_choice=[152,64,116],
                independent_terms=[288,182,268],**checks,unchanged_retention=retained)


def exclusions():
    owner=read("owner")
    for k,a,b,c in (("base",32,0,0),("head",32,8,8),("overlap",28,8,12)):
        r=owner["stores"][k]
        assert (r["passed"],len(r["gains"]),len(r["losses"]))==(a,b,c)
        assert r["old_pass"]==44 and not r["old_changed"]
        assert sum(v["correct"] for v in r["responsive"].values())==(4 if k=="base" else 0)
    assert len(owner["history"])==9
    for arm in ("head","overlap"):
        assert [(r["cell"],r["arms"][arm]["matched"],r["arms"][arm]["prefix"])
                for r in owner["history"] if not r["arms"][arm]["exact"]]==[("KE6",3,61)]
    r=read("recovery-check")
    assert len(r["rows"])==164 and r["pins"]["dpt"]==DPT and r["stats"]["dpt"]["changed"]==0
    assert r["stats"]["dpt"]["unresolved"]==8 and r["stats"]["trial"]==r["stats"]["dptr"]
    assert r["stats"]["trial"]["added"]=={"wrong size":4,"permission":12,"edit":4}
    c=read("coverage")
    assert len(c["tasks"])==14 and all(o["limit"]==3 for o in c["tasks"])
    assert c["groups"]["full"]["would_block"]==5
    assert [c["positions"][key+" / uncontacted"] for key in ("hit","miss","decline")]==[16,6,20]
    return dict(owner_losses=8,stock_added=r["stats"]["trial"]["added"],routed=c["positions"])


def regression(pins):
    grid=read("grid")
    totals=grid["results"]["v29"]["totals"]
    assert set(totals)=={"control"}|set(pins)-{"base"}
    assert all(v==totals["control"] for v in totals.values())
    assert [totals["control"][k] for k in ("complete","wins","changed","contacts","requests","actions")]==[74,51,0,204,1392,2569]
    past=read("past")["results"]
    for v in past.values():
        assert v["totals"]["dpt"]==v["totals"]["control"]==v["totals"]["pt"]
        assert not any(x["changes"] or x["win"] for x in v["exceptions"])
    assert [sum(r["totals"]["dpt"][k] for r in past.values()) for k in ("cases","complete","wins","repeated_wins","changed")]==[296,288,201,68,0]
    matrix=read("matrix")
    base=matrix["arms"]["base"]["groups"]
    assert matrix["v29_reproduced"] and matrix["v30_reproduced"] and len(base)==49
    assert [sum(g[k] for g in matrix["arms"]["dpt"]["groups"].values()) for k in ("cases","before","after")]==[4156,3121,3135]
    cmp,end,res=[read(stem)["arms"] for stem in ("compare","endpoints","reserve")]
    common=cmp["dpt"].keys()
    assert cmp["base"].keys()-common=={"mixed","compound"}
    assert sum(cmp["base"][k]["cases"] for k in common)==469
    assert [sum(cmp[arm][k]["passed"] for k in common) for arm in ("base","dpt")]==[250,252]
    for k,p in pins.items():
        row=matrix["arms"][k]
        assert row["sha256"]==p["sha256"] and row["flags"]==dict(gains=14*int("d" in k),losses=0,
                    changed_success=0,increases=0,changed_contacts=0)
        if k!="base":assert grid["trials"][k]==p["sha256"]
        assert end[k]==end["base"]
        assert sum(len(v["gain"]) for v in cmp[k].values())==2*int("d" in k)
        assert all(not any(v[j] for j in ("loss","changed_valid_order","more","contact_change","invalid"))
                   for v in cmp[k].values())
        assert res[k]["orders"]==50 and res[k]["cases"]==192 and res[k]["signature"]==res["base"]["signature"]
    assert end["dpt"]["targeted"]["after"]==112
    paired=read("paired")
    assert paired["working"]==PIN and sum(r["identical"] for r in paired["paired"].values())==792
    gates,build=read("gates"),read("build-check")
    assert build["artifact_sha256"]==DPT==gates["sha256"]==paired["prior"]["tested"]
    assert build["ok"] and build["similarity_ok"] and not gates["static_findings"] and gates["independent_equal"]
    assert (gates["current_passed"],gates["duties"],gates["holds"])==(49,67,56)
    assert gates["historical"]==read("../v30-plan/gates")["historical"] and gates["transport_equal"]
    r=gates["recovery"]
    assert r["cases"]==672 and r["orders"]==156 and not any(r[k] for k in
        ("invalid_or_unfinished","changed_call_traces","new_orders","lost_orders","switched_orders"))
    return totals["dpt"]


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    pins=sources()
    outcomes=runpy.run_path(str(HERE.parent/"v30-plan/audit-Codex.py"))["history"]()
    panels=receipts(pins)
    rejects=exclusions()
    replay=regression(pins)
    records={p.stem:sha256(p.read_bytes()).hexdigest() for p in sorted(HERE.glob("*-Codex.json")) if p.name!="audit-Codex.json"}
    print(json.dumps(dict(control=PIN,trial=pins["dpt"],outcomes=outcomes,replay=replay,
        panels_cases_before_after=panels,excluded=rejects,records=records,
        scope="D, P and T for a future build only. Release blocked."),indent=1))
