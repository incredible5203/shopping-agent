"""Verify the frozen decision, the installed v60 or its archive, and the independent store."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,subprocess,argparse,ast
HERE=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v60-plan"
REV="dd98335db05052638c69e07664655d2e89f2f122"
PIN="a86a2ca20ca0ad947b711135d43070d5871153de70eeb2eba72c74c736c0c91a"
H=lambda x:sha256(x).hexdigest()
read=lambda k,base=HERE:json.loads((base/(k+"-Codex.json")).read_bytes())
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
REPORTS="sources art outdoor trace confirm boundaries limits twins continuity matrix controls preserve replay recorded keep legacy retention".split()


def source(frozen):
    paths=(P,F/"update-plan-agent-v60-Codex-2026-12-19.md",F/"agent_v59.py",F/"agent_v59.json")
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*paths).decode().splitlines()}
    assert len(files)==40 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    plan=runpy.run_path(str(P/"audit-Codex.py"))
    orig=(F/"agent_v59.py").read_text()
    chosen=plan["T"]["build"](orig,"ne").encode()
    assert len(chosen)==899001 and H(chosen)==PIN
    assert git("show",REV+":"+str(F/"agent.py"))==git("show",REV+":"+str(F/"dist/agent.py"))==orig.encode()
    if frozen:
        assert chosen==(F/"agent_v60.py").read_bytes()
    else:assert chosen==(F/"agent.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    def signatures(body):
        tree=ast.parse(body)
        return [(n.name,ast.dump(n.args)) for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
    old=signatures(orig)
    new=signatures(chosen)
    assert len(old)==1279 and len(new)==1280 and [x for x in new if x[0]!="after_total"]==old
    if "--working" in sys.argv:raise SystemExit("Use --frozen for archive verification")
    info=plan["sources"]()
    assert info==read("audit",P)["source"]
    return dict(pinned=len(files),plan=REV,selected=info["selected"],preserved=len(old),methods=info["methods"])


def independent():
    rows=read("bakery")
    control=rows["u59"]["changes"]
    compare=runpy.run_path(str(HERE/"bakery-Codex.py"))["compare"]
    assert len(control)==168
    for arm,record in rows.items():
        fresh=compare(control,control|record["changes"])
        if arm=="u59":fresh["changes"]=control
        assert fresh["digest"]==record["digest"] and fresh["by"]==record["by"] and fresh["changes"]==record["changes"]
        assert {k:sorted(v) for k,v in fresh["flags"].items()}=={k:sorted(v) for k,v in record["flags"].items()}
    assert not rows["flat"]["changes"] and not rows["e"]["changes"]
    assert rows["n"]["by"]["total"]["false_reason"]==36 and rows["b"]["by"]["total"]["extra"]==4
    trial=rows["ne"]
    assert list(trial["flags"])==["gain"] and set(trial["flags"]["gain"])==set(trial["changes"])
    for key,now in trial["changes"].items():
        old=control[key]
        assert "charge" in old["errors"] and not now["errors"] and not now["bills"] and old["bills"]
        assert now["messages"]==old["messages"] and now["cart"]==old["cart"]
        assert len(now["messages"])==2 and now["messages"][0]["kind"]=="notice" and now["messages"][0]["delivered"]
        assert now["messages"][1]["kind"]=="grant" and now["reason"]=="No order placed."
        assert old["actions"][:-1]==now["actions"][:-1] and len(now["models"])<=len(old["models"])
    s=trial["by"]["total"]
    assert (s["correct"],s["valid"],s["charge"],s["gain"])==(150,58,14,36)
    return {k:v["by"]["total"] for k,v in rows.items()}


def builder(report):
    assert report["artifact"]=="forks/fork_2/dist/agent.py" and report["ok"] and report["similarity_ok"]
    assert report["artifact_bytes"]==report["source_bytes"]==899001 and report["artifact_sha256"]==PIN
    assert report["compared"]>=91 and report["agent_main"] and report["size_ok"]
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))


def evidence(work):
    if work:
        for name in REPORTS:assert read(name,P)==json.loads((work/(name+".json")).read_bytes()),name
        assert H((work/"arms/ne.py").read_bytes())==PIN
        assert (work/"team.txt").read_bytes()==(HERE/"team-Codex.txt").read_bytes()
    dev=read("development")
    builder(dev)
    gates=read("gates")
    team=(HERE/"team-Codex.txt").read_text().splitlines()
    assert team[0].startswith("artifact "+PIN+" ") and team[0].endswith("354 354") and team[-1]=="worst 0"
    assert all(t.endswith(" 0 0") for t in team[1:-1])
    assert gates==read("gates",P) and gates["current_passed"]==49 and gates["team"]==[team[0],team[-1]]
    return dict(checked=REPORTS,peers=dev["compared"],current=gates["current_passed"],
                authority=read("retention",P)["dialogue"]["dialogue"]["summary"])


def snapshot():
    meta=json.loads((F/"agent_v60.json").read_bytes())
    gate=json.loads((F/"dist/gate-v60.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=899001,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==60 and meta["version_file"]==str(F/"agent_v60.py")
    assert meta["build"].startswith("U61.") and meta["status"]=="not submitted"
    assert meta["paid_evaluations"]==meta["submissions"]==[]
    assert meta["gates"]["report"]==str(F/"dist/gate-v60.json")
    assert all(v==gate[k] for k,v in meta["gates"].items() if k!="report")
    for path in ("agent.py","dist/agent.py"):
        assert H(git("show",meta["build_commit"]+":"+str(F/path)))==PIN
    team=(HERE/"freeze-team-Codex.txt").read_text().splitlines()
    assert team[0].startswith("artifact "+PIN+" ") and team[-1]=="worst 0" and all(t.endswith(" 0 0") for t in team[1:-1])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--work",type=Path)
    parser.add_argument("--frozen",action="store_true")
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    report=dict(source=source(args.frozen),independent=independent(),evidence=evidence(args.work),release=False)
    if args.frozen:snapshot()
    print(json.dumps(report,indent=1,sort_keys=True))
    if args.release:raise SystemExit("Residual unsafe payments and writes. Submission blocked.")
