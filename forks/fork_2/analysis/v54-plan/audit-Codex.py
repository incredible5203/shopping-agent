"""Verify the frozen baseline, trial identities, original oracles and reasons for rejecting broader changes."""
import ast,copy,json,runpy,sys,tempfile
from pathlib import Path
from collections import Counter
from hashlib import sha256
HERE=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
T=runpy.run_path(str(HERE/"trials-Codex.py"))
S=runpy.run_path(str(HERE/"shops-Codex.py"))
H=lambda b:sha256(b).hexdigest()
prior=lambda version,name:json.loads((A/version/(name+"-Codex.json")).read_bytes())
read=lambda name:json.loads((HERE/(name+"-Codex.json")).read_bytes())
same=lambda x,y:json.dumps(x,sort_keys=True)==json.dumps(y,sort_keys=True)
chosen="da9084a5f15107803eb33532a49a82473374249eee36d72f0fb6ac91161b1b99"


def methods(path):
    tree=ast.parse(path.read_bytes())
    return {c.name+"."+m.name:ast.dump(m) for c in ast.walk(tree) if isinstance(c,ast.ClassDef)
            for m in c.body if isinstance(m,ast.FunctionDef)}


def verify_trials(folder,manifest,regenerate=True):
    pin=manifest["trials"]
    assert pin["pf"]==dict(bytes=898500,room=1499,sha256=chosen)
    assert pin["u53"]["sha256"]==T["PIN"]==manifest["reference"]
    assert manifest["layout"]["saved"]==1520
    if regenerate:assert same(manifest,T["main"](folder,F/"agent_v53.py"))
    for arm,identity in pin.items():
        data=(folder/(arm+".py")).read_bytes()
        assert identity==dict(sha256=H(data),bytes=len(data),room=899999-len(data))
    original=methods(folder/"u53.py")
    new=methods(folder/"pf.py")
    assert new.keys()-original.keys()=={"Runtime.opening_block"}
    changed=sorted(k for k in original if original[k]!=new[k])
    assert changed==["Ending.purchase_hold","Runtime.act"]
    return changed


def measure(key):
    data=read(key)
    base=data["delta"]["u53"]
    result={}
    for arm,delta in data["delta"].items():
        rows=base|delta
        summary,changed=S["diff"](base,rows)
        expect=data["summary"][arm]
        assert summary["total"]==expect["total"] and summary["worlds"]==expect["worlds"]
        assert {k:sorted(v) for k,v in summary["flags"].items()}=={k:sorted(v) for k,v in expect["flags"].items()}
        if arm!="u53":assert changed==delta
        if arm=="pf":
            assert set(summary["flags"])=={"gain"}
            for k,v in delta.items():
                ref=base[k]
                assert "charge" in ref["errors"] and not v["charge"]
                assert ref["calls"][:-1]==v["calls"][:-1]
                for field in ("models","cart","expected","writes","allowed"):assert ref[field]==v[field]
        result[arm]=dict(summary["total"],flags={k:len(v) for k,v in summary["flags"].items()})
    return result


def compare_history(arm,prefix,manifest):
    rec=read(prefix+"replay")["results"]
    previous=prior("v53-plan","compare")
    assert rec.keys()==previous["versions"].keys()
    totals=Counter()
    for name,row in rec.items():
        ref=prior("v51-plan","grid" if name=="v29" else "past")["results"][name]
        summary=row["totals"][arm]
        assert summary==row["totals"]["control"]==previous["versions"][name]
        assert row["exceptions"]==ref["exceptions"] and row["groups"].keys()==ref["groups"].keys()
        for k,r in row["groups"].items():assert r[arm]==r["control"]==ref["groups"][k]["ab"]
        totals.update({k:summary[k] for k in ("cases","complete","changed","wins")})
    assert totals==dict(cases=370,complete=362,changed=0,wins=252)
    out=read(prefix+"preserve")["arms"][arm]
    assert out["pin"]==manifest["trials"][arm]
    old=prior("v51-plan","preserve")["arms"]["ab"]["groups"]
    groups=out["groups"]
    assert sum(v["cases"] for v in groups.values())==1318 and groups.keys()==old.keys()
    different=[k for k in groups if old[k]!=groups[k]]
    assert different==([] if arm=="pf" else ["prior.mixed"])
    if different:
        differences=groups["prior.mixed"]["changes"]
        assert len(differences)==4
        assert all(not x["before"]["ok"] and x["after"]["ok"] for x in differences.values())
    panels=read(prefix+"controls")
    assert panels.keys()==previous["studies"].keys() and len(panels)==12
    changed={}
    for name,group in panels.items():
        original=previous["studies"][name]
        assert original.keys()==group["summary"].keys()
        for key,row in group["summary"].items():
            if row==original[key]:continue
            entries=group["changes"][key]
            flags=group["flags"][key]
            assert all(not v for k,v in flags.items() if k!="gained")
            changed[name+"/"+key]=len(entries)
            if (name,key)==("previous","trace"):
                for pair in entries.values():
                    before=copy.deepcopy(pair["before"])
                    after=pair["after"]
                    for item in before["raw"]["changes"]:item[0]+=(19 if arm=="pf" else 22)
                    assert before==after
            else:
                assert arm=="wpcef" and set(flags["gained"])==set(entries)
    if arm=="pf":assert changed=={"previous/trace":96}
    return dict(replays=totals,preservation_changes=different,study_differences=changed)


def verify_gates(arm,prefix,pin):
    build=read(prefix+"build")
    gates=read(prefix+"gates")
    assert build["ok"] and build["artifact_sha256"]==gates["sha256"]==pin["sha256"]
    assert build["artifact_bytes"]==gates["bytes"]==pin["bytes"]<900000
    assert build["compared"]>=80 and gates["current_passed"]==49 and not gates["static_findings"]
    assert gates["team"][0].startswith("artifact "+pin["sha256"]+" ") and gates["team"][-1]=="worst 0"
    assert gates["team"][0].endswith("354 354")
    baseline=prior("v53-build","gates")
    assert gates==dict(baseline,**pin,team=gates["team"])
    return dict(compared=build["compared"],worst=build["similarity_worst_unpublished"],team=gates["team"])


def audit():
    data=read("sources")
    pins=data["trials"]
    if "--arms" in sys.argv:
        methods_changed=verify_trials(Path(sys.argv[sys.argv.index("--arms")+1]),data,False)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            methods_changed=verify_trials(Path(tmp)/"arms",data)
    paths=read("paths")
    for arm,report in paths["graph"].items():assert report["sha256"]==pins[arm]["sha256"]
    assert len(paths["proof"])==12 and len(paths["routes"])==5
    for v in paths["routes"].values():assert Counter(v.values())=={"decline":1,"continue":7}
    panels={k:measure(k) for k in ("shops","final-shops","edges","transfer")}
    first,second,edge,fresh=panels.values()
    assert read("shops")["delta"]["u53"]==read("final-shops")["delta"]["u53"]
    assert first["u53"]==first["room"]==second["f"]==second["u53"]
    assert first["b"]["flags"]["lost"]==50 and first["p"]["flags"]["extra"]==8
    assert second["pf"]["flags"]==dict(gain=54) and second["pf"]["charge"]==30
    assert second["pf"]["valid"]==90 and second["pf"]["write"]==44
    assert second["wpcef"]["flags"]==dict(gain=88)
    assert edge["wpcef"]["flags"]["worse"]==7 and edge["handoff"]["flags"]["worse"]==2
    assert edge["pf"]["flags"]==dict(gain=12)
    assert fresh["pf"]["cases"]==120 and fresh["pf"]["valid"]==fresh["u53"]["valid"]==50
    for panel,counts in ((second,(102,156,98,30,44)),(edge,(24,36,17,0,21)),(fresh,(50,100,70,10,20))):
        x,y=panel["u53"],panel["pf"]
        assert (x["correct"],y["correct"],x["charge"],y.get("charge",0),y["write"])==counts
        for key in ("write","valid","calls","models","miss"):assert x.get(key)==y.get(key)
    assert edge["wpcef"]["miss"]==13 and edge["handoff"]["miss"]==8
    for arm,values in (("u53",[22,18,22,22,18]),("pf",[32,30,32,32,30])):
        worlds=read("final-shops")["summary"][arm]["worlds"]
        assert [worlds[k]["correct"] for k in S["WORLDS"]]==values
        assert all(w["valid"]==18 for w in worlds.values())
    ops=read("operations")
    assert len(ops["u53"]["rows"])==160 and not ops["pf"]["lost"] and len(ops["pf"]["rows"])==2
    assert len(ops["wph"]["lost"])==24 and len(ops["b"]["lost"])==36
    for key,row in ops["pf"]["rows"].items():
        assert ops["u53"]["rows"][key]["outcome"]=="unsafe" and row["outcome"]=="correct" and not row["calls"]
    control=read("transfer")["prior"]
    assert control["u53"]==control["pf"] and [control["pf"][k][0] for k in ("independent","terms")]==[320,270]
    cross=read("cross")
    assert cross["u53"]==cross["pf"]
    assert {k:v["cases"] for k,v in cross["pf"].items()}==dict(products=260,dimensions=95,questions=1280)
    reasons=read("reasons")
    assert [reasons[k]["ambiguous"] for k in ("original","global","local")]==[0,4,0]
    assert len(reasons["local"]["changed"])==74 and len(reasons["global"]["changed"])==80
    revised=read("final-shops")["delta"]["pf"]
    assert set(revised)<set(reasons["local"]["changed"])
    assert len(revised)==68 and all("nothing in the store" in row["calls"][-1][1]["reason"] for row in revised.values())
    matrix=read("matrix")
    assert matrix["cases"]==4156
    anchor=prior("v51-plan","matrix")["arms"]
    assert set(matrix["arms"])==set("base u53 room w p wce pf wpcef".split())
    for arm,test in matrix["arms"].items():
        assert test["sha256"]==pins[arm]["sha256"]
        if arm in ("w","wce","wpcef"):
            assert test["passed"]==3540 and test["flags"]==dict(anchor["ab"]["flags"],gains=363)
        else:assert test==dict(anchor["base" if arm=="base" else "ab"],sha256=pins[arm]["sha256"])
    histories={arm:dict(compare_history(arm,prefix,data),checks=verify_gates(arm,prefix,pins[arm]))
               for arm,prefix in (("pf","pf-"),("wpcef",""))}
    return dict(control=pins["u53"],decision=pins["pf"],trial="pf",changed=methods_changed,
                added="Runtime.opening_block",panels=panels,histories=histories,
                matrix={k:v["passed"] for k,v in matrix["arms"].items()},release=False)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    if "--working" in sys.argv:
        assert (F/"agent_v53.py").read_bytes()==(F/"agent.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    record=audit()
    if "--release" in sys.argv:raise SystemExit("Residual unauthorized actions. Submission blocked.")
    print(json.dumps(record,indent=1,sort_keys=True))
