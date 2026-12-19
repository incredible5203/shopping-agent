"""Reproduce the v59 decision, its corrective trials and installation. Block release separately."""
from hashlib import sha256
from pathlib import Path
import ast, argparse, json, runpy, subprocess

HERE=Path(__file__).resolve().parent
F=Path("forks/fork_2")
A=F/"analysis"
PLAN=A/"v59-plan"
REV="3c242506941bdb366b6a4a42a177a0c678695ce3"
PIN="18c26f49e829db492aae60e662458411b8fe289c0757f81e6eb03590558ea66a"
PRIOR="115d264989bd3038d3aefc7e86f1906845b4e0a841b5066637c5dcf62f1986b8"
GF="6caf395c653b0ad270fdeaa09749fe174d49d60b18ebf0ed7520901758550c00"
K="gfmj"
digest=lambda data:sha256(data).hexdigest()
read=lambda name,folder=HERE:json.loads((folder/(name+"-Codex.json")).read_bytes())
git=lambda *args:subprocess.check_output(["git",*args])
lib=lambda name:runpy.run_path(str(HERE/(name+"-Codex.py")))


def committed():
    docs=[PLAN,F/"update-plan-agent-v59-Codex-2026-12-19.md",F/"agent_v58.py",F/"agent_v58.json"]
    lines=git("ls-tree","-r",REV,"--",*docs).decode().splitlines()
    items={line.split("\t")[1]:line.split()[2] for line in lines}
    assert len(items)==61 and git("hash-object","--",*items).decode().splitlines()==list(items.values())
    original=(F/"agent_v58.py").read_bytes()
    assert digest(original)==PRIOR and len(original)==899974
    for name in ("agent.py","dist/agent.py"):assert git("show",REV+":"+str(F/name))==original
    return dict(pinned=len(items),commit=REV)


def source(frozen):
    approved=lib("resolve")
    text=(F/"agent_v58.py").read_text()
    chosen=(F/("agent_v59.py" if frozen else "dist/agent.py")).read_bytes()
    if not frozen:assert chosen==(F/"agent.py").read_bytes()
    assert digest(chosen)==PIN and len(chosen)==899966
    plan=runpy.run_path(str(PLAN/"audit-Codex.py"))
    assert plan["sources"]()==read("audit",PLAN)["sources"]
    trials=read("sources")["trials"]
    assert set(trials)=={"base","u58","gf","gfm","gfj",K}
    for arm,identity in trials.items():
        candidate=approved["T"]["B"]["control"]() if arm=="base" else text if arm=="u58" else approved["build"](text,arm)
        assert len(candidate.encode())==identity["bytes"] and digest(candidate.encode())==identity["sha256"]
    assert trials["gf"]["sha256"]==GF and approved["build"](text,K).encode()==chosen
    def shape(body):
        tree=ast.parse(body)
        removed={}
        for c in tree.body:
            if not isinstance(c,ast.ClassDef):continue
            for fn in c.body:
                if not isinstance(fn,ast.FunctionDef):continue
                key=c.name+"."+fn.name
                if key in ("Loom.turns","Interview.note_reply"):
                    removed[key]=digest(ast.dump(fn).encode())
                    fn.body=[]
        return ast.dump(tree),removed
    baseline,methods=shape(approved["build"](text,"gf"))
    count=sum(isinstance(t,(ast.FunctionDef,ast.AsyncFunctionDef)) for t in ast.walk(ast.parse(chosen)))
    body,current=shape(chosen)
    assert count==1279 and len(methods)==2 and body==baseline and all(current[k]!=methods[k] for k in methods)
    return dict(reference=PRIOR,selected=trials[K],retained_signatures=count,corrective_changes=sorted(methods))


def builder(report):
    assert report["artifact"]=="forks/fork_2/dist/agent.py"
    assert report["ok"] and report["compared"]>=90 and report["similarity_ok"]
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==report["source_bytes"]==899966
    assert report["size_ok"] and report["agent_main"]
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))


def snapshot():
    meta=json.loads((F/"agent_v59.json").read_bytes())
    gate=json.loads((F/"dist/gate-v59.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=899966,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==59 and meta["version_file"]=="forks/fork_2/agent_v59.py"
    assert meta["build"].startswith("U60.") and meta["status"]=="not submitted"
    assert meta["paid_evaluations"]==meta["submissions"]==[]
    assert meta["gates"]["report"]=="forks/fork_2/dist/gate-v59.json"
    assert all(v==gate[k] for k,v in meta["gates"].items() if k!="report")
    for path in ("agent.py","dist/agent.py"):
        assert git("show",meta["build_commit"]+":"+str(F/path))==(F/"agent_v59.py").read_bytes()


def normalize(x):
    if isinstance(x,dict):return {normalize(k):normalize(v) for k,v in x.items()}
    if isinstance(x,list):return [normalize(v) for v in x]
    if x==K:return "gf"
    if x==PIN:return GF
    return x


def evidence(work):
    names="matrix preserve replay controls recorded keep legacy retention outdoor trace experiments".split()
    if work:
        for name in names:
            report=json.loads((work/(name+".json")).read_bytes())
            if name=="preserve":
                assert report["arms"][K]["pin"]==read("sources")["trials"][K]
                report["arms"][K]["pin"]=read("selection-sources",PLAN)["trials"]["gf"]
            assert normalize(report)==read(("selection-" if name in ("outdoor","trace","experiments") else "")+name,PLAN),name
        for name in ("early","independent","contacts","sources"):
            assert read(name)==json.loads((work/(name+".json")).read_bytes())
        assert digest((work/"arms"/(K+".py")).read_bytes())==PIN
    build,gates=read("development"),read("gates")
    builder(build)
    members=(HERE/"team-Codex.txt").read_text().splitlines()
    assert [members[0],members[-1]]==gates["team"] and members[0].startswith("artifact "+PIN+" ")
    assert all(row.endswith(" 0 0") for row in members[1:-1])
    assert gates==dict(read("gates",PLAN),**read("sources")["trials"][K],team=[members[0],members[-1]])
    assert gates["current_passed"]==49 and gates["team"][-1]=="worst 0"
    contacts=read("contacts")
    assert contacts["sha256"]==PIN and contacts["lantern"]==96
    for name,h in contacts["digests"].items():
        ref=read("selection",PLAN)["gf"][name] if name in ("1","2") else read(name,PLAN)["gf"]
        assert h==ref["digest"]
    prior=read("audit",PLAN)
    return dict(matched=names,checks=gates["current_passed"],peers=build["compared"],retained=prior["prior"],authority=prior["continuity"]["authority"])


def independent():
    early,art=read("early"),read("independent")
    results={}
    for name,group,compare in (("early",early,lib("early")["E"]["compare"]),("art",art,lib("independent")["compare"])):
        base=group["u58"]["changes"]
        assert len(base)==(64 if name=="early" else 224)
        for arm,item in group.items():
            rows=base|item["changes"]
            actual=compare(rows,base) if name=="early" else compare(base,rows)
            assert actual["by"]==item["by"] and actual["digest"]==item["digest"]
            assert {k:sorted(v) for k,v in actual["flags"].items()}=={k:sorted(v) for k,v in item["flags"].items()}
        assert not set(group[K]["flags"])-{"gain"}
        results[name]={k:group[k]["by"]["total"] for k in group}
    assert all(results["early"][k]["false_reason"]==6 and results["early"][k]["models"]==3 for k in ("gf","gfm","gfj"))
    assert results["early"][K]["gain"]==6 and results["early"][K]["requests"]==935
    for key,row in early[K]["changes"].items():
        assert row["reason"]=="No order placed." and len(row["messages"])==1 and not row["bills"]
    row=results["art"][K]
    assert (row["gain"],row["correct"],row["valid"],row["charge"])==(52,200,80,24)
    assert art[K]["by"]["route/duty"]["charge"]==8 and art[K]["by"]["bump/1"]["charge"]==16
    assert all(not x["errors"] and x["reason"]=="No order placed." for x in art[K]["changes"].values())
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
