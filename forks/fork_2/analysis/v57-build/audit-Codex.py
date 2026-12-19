"""Verify the frozen baseline, approved and rejected trials, installation and the separate release stop."""
from hashlib import sha256
from pathlib import Path
import ast, argparse, json, runpy, subprocess

HERE=Path(__file__).resolve().parent
F=Path("forks/fork_2")
A=F/"analysis"
PLAN=A/"v57-plan"
REV="a3623d1f61629e453389f6845c57424fb9d947c2"
PIN="efaf2523ffd99d63e86d7e71bd57e3efb8b9fb082bc657623e77ee98bcee78dd"
PRIOR="178b98e5dbb8b12b7feda5f7b3458332bb3622cc57f0d6a7cbca479ea2d129c3"
digest=lambda data:sha256(data).hexdigest()
read=lambda name,folder=HERE:json.loads((folder/(name+"-Codex.json")).read_bytes())
git=lambda *args:subprocess.check_output(["git",*args])


def committed():
    docs=[PLAN,F/"update-plan-agent-v57-Codex-2026-12-19.md",F/"agent_v56.py",F/"agent_v56.json"]
    lines=git("ls-tree","-r",REV,"--",*docs).decode().splitlines()
    items={line.split("\t")[1]:line.split()[2] for line in lines}
    assert len(items)==45
    assert git("hash-object","--",*items).decode().splitlines()==list(items.values())
    original=(F/"agent_v56.py").read_bytes()
    assert digest(original)==PRIOR and len(original)==899798
    for name in ("agent.py","dist/agent.py"):
        assert git("show",REV+":"+str(F/name))==original
    return dict(pinned=len(items),commit=REV)


def source(frozen):
    approved=runpy.run_path(str(PLAN/"trials-Codex.py"))
    text=(F/"agent_v56.py").read_text()
    chosen=(F/("agent_v57.py" if frozen else "dist/agent.py")).read_bytes()
    if not frozen:assert chosen==(F/"agent.py").read_bytes()
    assert digest(chosen)==PIN and len(chosen)==899897
    trials=read("sources",PLAN)
    def shape(body):
        tree=ast.parse(body)
        removed={}
        for c in tree.body:
            if not isinstance(c,ast.ClassDef):continue
            for fn in c.body:
                if not isinstance(fn,ast.FunctionDef):continue
                key=c.name+"."+fn.name
                if key=="Runtime.opening_block":
                    removed[key]=digest(ast.dump(fn).encode())
                    fn.body=[]
        return ast.dump(tree),removed
    baseline,methods=shape(text)
    count=sum(isinstance(t,(ast.FunctionDef,ast.AsyncFunctionDef)) for t in ast.walk(ast.parse(text)))
    assert count==1279 and len(methods)==1
    code=approved["build"](text,"kp")
    assert code.encode()==chosen
    body,current=shape(code)
    assert body==baseline and all(current[k]!=methods[k] for k in methods)
    assert len(trials["trials"])==19 and code==approved["build"](text,"pk")
    for arm,identity in trials["trials"].items():
        candidate=approved["B"]["control"]() if arm=="base" else text if arm=="u56" else approved["build"](text,arm)
        assert len(candidate.encode())==identity["bytes"] and digest(candidate.encode())==identity["sha256"]
    return dict(reference=PRIOR,selected=trials["trials"]["kp"],retained_signatures=count,changes=sorted(methods))


def builder(report):
    baseline=read("build",PLAN)
    assert report["artifact"]=="forks/fork_2/dist/agent.py"
    assert report["ok"] and report["compared"]>=baseline["compared"]==85
    assert max(report["similarity_worst_unpublished"].values())<=.98 and report["similarity_ok"]
    for k in baseline.keys()-{"artifact","similarity","compared","similarity_worst_unpublished"}:
        assert report[k]==baseline[k],k
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==899897


def snapshot():
    meta=json.loads((F/"agent_v57.json").read_bytes())
    gate=json.loads((F/"dist/gate-v57.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=899897,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==57 and meta["version_file"]=="forks/fork_2/agent_v57.py"
    assert meta["build"].startswith("U58.") and meta["status"]=="not submitted"
    assert meta["paid_evaluations"]==meta["submissions"]==[]
    assert meta["gates"]["report"]=="forks/fork_2/dist/gate-v57.json"
    assert all(v==gate[k] for k,v in meta["gates"].items() if k!="report")
    for path in ("agent.py","dist/agent.py"):
        assert git("show",meta["build_commit"]+":"+str(F/path))==(F/"agent_v57.py").read_bytes()


def evidence(work):
    reports={p.name.removesuffix("-Codex.json"):p for p in PLAN.glob("*-Codex.json")}
    for name in ("build","gates"):del reports[name]
    assert len(reports)==18
    if work:
        for name,path in reports.items():
            assert (work/"verify"/(name+".json")).read_bytes()==path.read_bytes(),name
        for name in ("development","gates","independent"):
            assert (work/(name+".json")).read_bytes()==(HERE/(name+"-Codex.json")).read_bytes(),name
        assert (work/"verify/arms/kp.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    build,gates=read("development"),read("gates")
    builder(build)
    assert gates==read("gates",PLAN) and gates["current_passed"]==49 and gates["team"][-1]=="worst 0"
    members=(HERE/"team-Codex.txt").read_text().splitlines()
    assert [members[0],members[-1]]==gates["team"] and members[0].startswith("artifact "+PIN+" ")
    assert all(row.endswith(" 0 0") for row in members[1:-1])
    if work:assert (work/"team.txt").read_bytes()==(work/"verify/team.txt").read_bytes()==(HERE/"team-Codex.txt").read_bytes()
    assert gates["sha256"]==PIN and gates["room"]==102 and not gates["static_findings"]
    earlier=read("audit",PLAN)
    assert earlier["source"]["identity"]["sha256"]==PIN
    assert earlier["retained"]["matrix"]==3531 and read("matrix",PLAN)["cases"]==4156
    report=earlier["retained"]
    assert report["archive"]==dict(cases=370,complete=362,changed=0,wins=252)
    kept=sum(x["cases"] for x in read("preserve",PLAN)["arms"]["kp"]["groups"].values())
    assert kept==report["preservation"]==1318
    retained=read("controls",PLAN)["frozen"]["summary"]["store"]
    assert (retained["pay"],retained["edit"],retained["both"])==(156,24,12)
    return dict(reproduced=sorted(reports),comparisons=build["compared"],current=gates["current_passed"],
                results={key:data["after"] for key,data in earlier["stores"].items()},
                retained=report,authority=retained)


def independent():
    data=read("independent")
    before=data["control"]
    after=before|data["changes"]
    results=runpy.run_path(str(HERE/"independent-Codex.py"))["compare"](before,after)
    assert results==data["summary"]
    assert dict(results["total"])=={'cases': 360, 'old': 166, 'correct': 280, 'gain': 114, 'valid': 130, 'loss': 0, 'charges_before': 130, 'writes_before': 100, 'store': 2384, 'models': 3632, 'old_store': 2612, 'old_models': 4004, 'write': 40, 'cart': 20, 'charge': 34, 'miss': 36}
    stage=data["procedure"]
    runpy.run_path(str(HERE/"independent-Codex.py"))["check_stages"](stage|data["prior_stages"],stage)
    assert len(stage)==64 and len(data["prior_stages"])==12
    for case,row in data["procedure"].items():
        assert row["contacts"]==len(row["messages"]) and row["contacts"]<=1 and not row["model"]
        if case.startswith(("price/","cancel/")):
            assert len(row["messages"])==1
    return dict(results=results,procedure=64)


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
