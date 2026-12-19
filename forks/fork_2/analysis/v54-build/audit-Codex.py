"""Verify the frozen baseline, approved and rejected trials, installation and the separate release stop."""
from hashlib import sha256
from pathlib import Path
import ast, argparse, json, runpy, subprocess

HERE=Path(__file__).resolve().parent
F=Path("forks/fork_2")
A=F/"analysis"
PLAN=A/"v54-plan"
REV="628eb5fd6dc97ab22a46465f715a7dd560b9d491"
PIN="da9084a5f15107803eb33532a49a82473374249eee36d72f0fb6ac91161b1b99"
PRIOR="ac6cb2904cdea91d3e8dc5bd38b864f0e75e38c1462dea81922e27b1a3a2f51b"
digest=lambda data:sha256(data).hexdigest()
read=lambda name,folder=HERE:json.loads((folder/(name+"-Codex.json")).read_bytes())
git=lambda *args:subprocess.check_output(["git",*args])


def committed():
    docs=[PLAN,F/"update-plan-agent-v54-Codex-2026-12-19.md",F/"agent_v53.py",F/"agent_v53.json"]
    lines=git("ls-tree","-r",REV,"--",*docs).decode().splitlines()
    items={line.split("\t")[1]:line.split()[2] for line in lines}
    assert len(items)==42
    assert git("hash-object","--",*items).decode().splitlines()==list(items.values())
    original=(F/"agent_v53.py").read_bytes()
    assert digest(original)==PRIOR and len(original)==898613
    for name in ("agent.py","dist/agent.py"):
        assert git("show",REV+":"+str(F/name))==original
    return dict(pinned=len(items),commit=REV)


def source(frozen):
    approved=runpy.run_path(str(PLAN/"trials-Codex.py"))
    text=(F/"agent_v53.py").read_text()
    chosen=(F/("agent_v54.py" if frozen else "dist/agent.py")).read_bytes()
    if not frozen:assert chosen==(F/"agent.py").read_bytes()
    assert digest(chosen)==PIN and len(chosen)==898500
    trials=read("sources",PLAN)
    room,record=approved["layout"](text)
    assert record==trials["layout"] and record["saved"]==1520 and len(room.encode())==897093
    def shape(body):
        tree=ast.parse(body)
        removed={}
        for c in tree.body:
            if not isinstance(c,ast.ClassDef):continue
            for fn in c.body[:]:
                if not isinstance(fn,ast.FunctionDef):continue
                key=c.name+"."+fn.name
                if key=="Runtime.opening_block":
                    removed[key]=digest(ast.dump(fn).encode())
                    c.body.remove(fn)
                elif key in ("Runtime.act","Ending.purchase_hold"):
                    removed[key]=digest(ast.dump(fn).encode())
                    fn.body=[]
        return ast.dump(tree),removed
    baseline,methods=shape(text)
    count=sum(isinstance(t,(ast.FunctionDef,ast.AsyncFunctionDef)) for t in ast.walk(ast.parse(text)))
    assert count==1278
    changed={}
    helper=set()
    for arm in ("room","p","f","pf"):
        code=room if arm=="room" else approved["generate"](room,arm)
        identity=trials["trials"][arm]
        assert len(code.encode())==identity["bytes"] and digest(code.encode())==identity["sha256"]
        if arm=="pf":assert code.encode()==chosen
        body,current=shape(code)
        assert body==baseline
        if arm!="room":helper.add(current.pop("Runtime.opening_block"))
        changed[arm]=sorted(k for k in methods if methods[k]!=current[k])
    assert len(helper)==1 and changed==dict(room=[],p=["Ending.purchase_hold"],f=["Runtime.act"],
                                          pf=["Ending.purchase_hold","Runtime.act"])
    return dict(reference=PRIOR,selected=trials["trials"]["pf"],retained_signatures=count,
                changes=changed,helper=helper.pop(),spaces=record["saved"])


def builder(report):
    baseline=read("pf-build",PLAN)
    assert report["artifact"]=="forks/fork_2/dist/agent.py"
    assert report["ok"] and report["compared"]>=baseline["compared"]==80
    assert max(report["similarity_worst_unpublished"].values())<=.98 and report["similarity_ok"]
    for k in baseline.keys()-{"artifact","similarity","compared","similarity_worst_unpublished"}:
        assert report[k]==baseline[k],k
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==898500


def snapshot():
    meta=json.loads((F/"agent_v54.json").read_bytes())
    gate=json.loads((F/"dist/gate-v54.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=898500,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==54 and meta["version_file"]=="forks/fork_2/agent_v54.py"
    assert meta["build"].startswith("U55.") and meta["status"]=="not submitted"
    assert meta["paid_evaluations"]==meta["submissions"]==[]
    assert meta["gates"]["report"]=="forks/fork_2/dist/gate-v54.json"
    assert all(v==gate[k] for k,v in meta["gates"].items() if k!="report")
    for path in ("agent.py","dist/agent.py"):
        assert git("show",meta["build_commit"]+":"+str(F/path))==(F/"agent_v54.py").read_bytes()


def evidence(work):
    reports={p.name.removesuffix("-Codex.json"):p for p in PLAN.glob("*-Codex.json")}
    for name in ("build","pf-build","gates","pf-gates"):del reports[name]
    assert len(reports)==17
    if work:
        for name,path in reports.items():
            assert (work/"verify"/(name+".json")).read_bytes()==path.read_bytes(),name
        for name in ("development","gates","independent","boundaries"):
            assert (work/(name+".json")).read_bytes()==(HERE/(name+"-Codex.json")).read_bytes(),name
        assert (work/"verify/arms/pf.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    build,gates=read("development"),read("gates")
    builder(build)
    assert gates==read("pf-gates",PLAN) and gates["current_passed"]==49 and gates["team"][-1]=="worst 0"
    members=(HERE/"team-Codex.txt").read_text().splitlines()
    assert [members[0],members[-1]]==gates["team"] and members[0].startswith("artifact "+PIN+" ")
    assert all(row.endswith(" 0 0") for row in members[1:-1])
    if work:assert (work/"verify/team.txt").read_bytes()==(HERE/"team-Codex.txt").read_bytes()
    assert gates["sha256"]==PIN and gates["room"]==1499 and not gates["static_findings"]
    earlier=read("audit",PLAN)
    assert earlier["release"] is False and earlier["decision"]["sha256"]==PIN
    assert earlier["matrix"]["pf"]==3531 and read("matrix",PLAN)["cases"]==4156
    report=earlier["histories"]["pf"]
    assert report["replays"]==dict(cases=370,complete=362,changed=0,wins=252)
    kept=sum(x["cases"] for x in read("pf-preserve",PLAN)["arms"]["pf"]["groups"].values())
    assert kept==1318 and not report["preservation_changes"]
    retained=read("pf-controls",PLAN)["frozen"]["summary"]["store"]
    assert (retained["pay"],retained["edit"],retained["both"])==(156,24,12)
    return dict(reproduced=sorted(reports),comparisons=build["compared"],current=gates["current_passed"],
                results={key:earlier["panels"][key]["pf"] for key in ("final-shops","edges","transfer")},
                matrix=earlier["matrix"],histories=report["replays"],preserved=kept,authority=retained)


def independent():
    data=read("independent")
    before=data["control"]
    after=before|data["changes"]
    results=runpy.run_path(str(HERE/"independent-Codex.py"))["compare"](before,after)
    assert results==data["summary"]
    base=dict(cases=240,calls=1536,models=2280,valid=90,cart=20,write=20,charge=150,correct=90)
    assert results["before"]["total"]==base
    assert results["after"]["total"]==dict(base,correct=160,charge=70)
    assert results["prevented"]==dict(mine=20,default=20,gift=20,separate=20)
    for world,row in results["after"]["worlds"].items():
        assert row==dict(results["before"]["worlds"][world],correct=32,charge=14)
    boundaries=read("boundaries")
    assert boundaries["counts"]==dict(context=dict(missed=1,ok=20,prohibited=2),invoices=dict(missed=3,ok=78),
                                      revisions=dict(missed=6,ok=72,prohibited=6))
    assert len(boundaries["proof"])==9 and sum(boundaries["proof"].values())==1
    assert boundaries["rows"]["shared"]==dict(pay="purchase",decline="decline",missing="unknown",unknown="unknown")
    return dict(garden=results,additional=boundaries["counts"])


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
