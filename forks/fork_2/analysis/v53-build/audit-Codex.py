"""Verify the frozen baseline, approved and rejected trials, installation and the separate release stop."""
from hashlib import sha256
from pathlib import Path
import argparse, json, runpy, subprocess

HERE=Path(__file__).resolve().parent
F=Path("forks/fork_2")
A=F/"analysis"
PLAN=A/"v53-plan"
REV="c23c9dbbe2002dd99d9a7f180d8dc8cabbae6f7b"
PIN="ac6cb2904cdea91d3e8dc5bd38b864f0e75e38c1462dea81922e27b1a3a2f51b"
PRIOR="6b740174b35e234b89927021e1f383bae91fbc212053003d7befc6ecb4a0e163"
digest=lambda data:sha256(data).hexdigest()
read=lambda name,folder=HERE:json.loads((folder/(name+"-Codex.json")).read_bytes())
git=lambda *args:subprocess.check_output(["git",*args])


def committed():
    docs=[PLAN,F/"update-plan-agent-v53-Codex-2026-12-19.md",F/"agent_v52.py",F/"agent_v52.json"]
    lines=git("ls-tree","-r",REV,"--",*docs).decode().splitlines()
    items={line.split("\t")[1]:line.split()[2] for line in lines}
    assert len(items)==34
    assert git("hash-object","--",*items).decode().splitlines()==list(items.values())
    original=(F/"agent_v52.py").read_bytes()
    assert digest(original)==PRIOR and len(original)==898931
    for name in ("agent.py","dist/agent.py"):
        assert git("show",REV+":"+str(F/name))==original
    return dict(pinned=len(items),commit=REV)


def source(frozen):
    approved=runpy.run_path(str(PLAN/"trials-Codex.py"))
    text=(F/"agent_v52.py").read_text()
    chosen=(F/("agent_v53.py" if frozen else "dist/agent.py")).read_bytes()
    if not frozen:assert chosen==(F/"agent.py").read_bytes()
    assert digest(chosen)==PIN and len(chosen)==898613
    trials=read("sources",PLAN)
    room,record=approved["layout"](text)
    assert record==trials["layout"] and record["saved"]==1120 and len(room.encode())==897811
    edit=approved["edit"]
    first,second=edit(room,"a"),edit(room,"s")
    both=edit(first,"s")
    assert edit(second,"a")==both and both.encode()==chosen
    shape=runpy.run_path(str(A/"v52-plan/trials-Codex.py"))["shape"]
    baseline=shape(text)
    changed={}
    for key,src in (("u52",text),("room",room),("a",first),("s",second),("as",both)):
        pin=trials["trials"][key]
        assert pin["bytes"]==len(src.encode()) and pin["sha256"]==digest(src.encode())
        current=shape(src)
        assert dict(baseline,methods=current["methods"])==current and current["count"]==1278
        changed[key]=sorted(k for k,v in baseline["methods"].items() if current["methods"][k]!=v)
    pair=["CartGate.tell_total","Interview.note_reply"]
    assert changed==dict(u52=[],room=[],a=["Interview.note_reply"],s=pair,**{"as":pair})
    return dict(reference=PRIOR,selected=trials["trials"]["as"],signatures=1278,changes=changed,spaces=record["saved"])


def builder(report):
    baseline=read("build",PLAN)
    assert report["artifact"]=="forks/fork_2/dist/agent.py"
    assert report["ok"] and report["compared"]>=baseline["compared"]==78
    assert max(report["similarity_worst_unpublished"].values())<=.98 and report["similarity_ok"]
    for k in baseline.keys()-{"artifact","similarity","compared","similarity_worst_unpublished"}:
        assert report[k]==baseline[k],k
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==898613


def snapshot():
    meta=json.loads((F/"agent_v53.json").read_bytes())
    gate=json.loads((F/"dist/gate-v53.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=898613,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==53 and meta["version_file"]=="forks/fork_2/agent_v53.py"
    assert meta["build"].startswith("U54.") and meta["status"]=="not submitted"
    assert meta["paid_evaluations"]==meta["submissions"]==[]
    assert meta["gates"]["report"]=="forks/fork_2/dist/gate-v53.json"
    assert all(v==gate[k] for k,v in meta["gates"].items() if k!="report")
    for path in ("agent.py","dist/agent.py"):
        assert git("show",meta["build_commit"]+":"+str(F/path))==(F/"agent_v53.py").read_bytes()


def evidence(work):
    reports={p.name.removesuffix("-Codex.json"):p for p in PLAN.glob("*-Codex.json")}
    del reports["build"],reports["gates"]
    assert len(reports)==12
    if work:
        for name,path in reports.items():
            assert (work/"verify"/(name+".json")).read_bytes()==path.read_bytes(),name
        for name in ("development","gates","independent"):
            assert (work/(name+".json")).read_bytes()==(HERE/(name+"-Codex.json")).read_bytes(),name
        assert (work/"verify/arms/as.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    build,gates=read("development"),read("gates")
    builder(build)
    assert gates==read("gates",PLAN) and gates["current_passed"]==49 and gates["team"][-1]=="worst 0"
    assert gates["sha256"]==PIN and gates["room"]==1386 and not gates["static_findings"]
    earlier=read("audit",PLAN)
    checks=runpy.run_path(str(PLAN/"audit-Codex.py"))
    for name in ("risks","outcomes"):
        assert checks[name]()==earlier[name]
    assert earlier["release"] is False
    report=read("compare",PLAN)
    assert report["cases"]==4156 and report["matrix"]["as"]==3531 and report["preserved"]==1318
    assert report["replays"]==dict(cases=370,complete=362,changed=0,wins=252)
    retained=report["studies"]["frozen"]["store"]
    assert (retained["pay"],retained["edit"],retained["both"])==(156,24,12)
    return dict(reproduced=sorted(reports),comparisons=build["compared"],current=gates["current_passed"],
                notices=earlier["outcomes"]["terms"]["as"],matrix=report["matrix"],histories=report["replays"],
                preserved=report["preserved"],authority=retained)


def independent():
    data=read("independent")
    before=data["control"]
    after=before|data["changes"]
    results=runpy.run_path(str(HERE/"independent-Codex.py"))["compare"](before,after)
    assert results==data["summary"]
    prior=results["prior"]["total"]
    assert prior==dict(cases=320,correct=140,prohibited=140,valid=80,missed=40,calls=2768,models=3952)
    assert results["current"]["total"]==dict(prior,correct=240,prohibited=40)
    assert results["repairs"]==dict(object=20,preference=20,wrapped=20,equal=20,fee=20)
    assert results["outstanding"]==dict(under=20,exclusive=20,later=20,different=20)
    for world,totals in results["current"]["worlds"].items():
        assert totals==dict(results["prior"]["worlds"][world],correct=48,prohibited=8)
    return results


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--work",type=Path)
    parser.add_argument("--frozen",action="store_true")
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    result=dict(plan=committed(),source=source(args.frozen),independent=independent(),evidence=evidence(args.work),release=False)
    if args.frozen:snapshot()
    print(json.dumps(result,sort_keys=True,indent=1))
    if args.release:raise SystemExit("Residual unsafe payments and writes. Submission blocked.")
