"""Verify the frozen decision, the installed v61 or its archive, and the independent store."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,subprocess,argparse,ast
HERE=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v61-plan"
REV="790ed16ab25ba9083c74a1e0ee77e82e498bd417"
PIN="8d19aa93a3545414b6234173d8b2e3dc4f239e732ea9f0749ef489e5ac237a55"
H=lambda x:sha256(x).hexdigest()
read=lambda k,base=HERE:json.loads((base/(k+"-Codex.json")).read_bytes())
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
REPORTS="sources bakery ceramics boundaries stores bills reserve schedule trace final matrix controls preserve replay recorded keep legacy retention".split()


def source(frozen):
    paths=(P,F/"update-plan-agent-v61-Codex-2026-12-19.md",F/"agent_v60.py",F/"agent_v60.json")
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*paths).decode().splitlines()}
    assert len(files)==40 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    plan=runpy.run_path(str(P/"audit-Codex.py"))
    orig=(F/"agent_v60.py").read_text()
    chosen=plan["T"]["build"](orig,"wce").encode()
    assert len(chosen)==899439 and H(chosen)==PIN
    assert git("show",REV+":"+str(F/"agent.py"))==git("show",REV+":"+str(F/"dist/agent.py"))==orig.encode()
    if frozen:
        assert chosen==(F/"agent_v61.py").read_bytes()
    else:assert chosen==(F/"agent.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    def signatures(body):
        tree=ast.parse(body)
        return [(n.name,ast.dump(n.args)) for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
    old=signatures(orig)
    new=signatures(chosen)
    assert len(old)==1280 and len(new)==1281 and [x for x in new if x[0]!="inactive_notice"]==old
    if "--working" in sys.argv:raise SystemExit("Use --frozen for archive verification")
    info=plan["source"]()
    assert info==read("audit",P)["source"]
    return dict(pinned=len(files),plan=REV,selected=info["selected"],preserved=len(old),methods=info["changes"])


def independent():
    rows=read("yarn")
    base=rows["u60"]["changes"]
    lib=runpy.run_path(str(HERE/"yarn-Codex.py"))
    assert set(base)=={"/".join(map(str,k)) for k in lib["cases"]()}
    assert len(base)==440 and set(rows)=={"u60","wce"}
    for arm,record in rows.items():
        fresh=lib["B"]["compare"](base,base|record["changes"])
        if arm=="u60":fresh["changes"]=base
        assert fresh["digest"]==record["digest"] and fresh["by"]==record["by"] and fresh["changes"]==record["changes"]
        assert {k:sorted(v) for k,v in fresh["flags"].items()}=={k:sorted(v) for k,v in record["flags"].items()}
    trial=rows["wce"]
    assert not ({"loss","protected","new","extra","false_reason"} & set(trial["flags"]))
    assert len(trial["changes"])==44 and len(trial["flags"]["contacts"])==4
    for v in rows.values():
        t=v["by"]["total"]
        assert (t["correct"],t["charge"],t["valid"],t["miss"],t["notice"])==(304,8,46,98,60)
    assert (trial["by"]["total"]["requests"],trial["by"]["total"]["steps"])==(7064,3672)
    for key,now in trial["changes"].items():
        old=base[key]
        assert now["cart"]==old["cart"] and now["events"]==old["events"]
        assert not now["bills"] and now["actions"][-1][0]=="refuse"
        assert key.split("/")[-1] in ("stop","veto")
        assert now["reason"]==("Skipped" if "enum" in key else "No order placed.")
        assert now["messages"]==old["messages"][:len(now["messages"])]
        assert now["actions"][:-1]==old["actions"][:len(now["actions"])-1]
        if key in trial["flags"]["contacts"]:
            assert "prefilled" in key and len(old["messages"])==2 and len(now["messages"])==1
            assert all(x["kind"]=="grant" and x["ready"] and x["delivered"] for x in old["messages"])
    return {k:v["by"]["total"] for k,v in rows.items()}


def builder(report):
    assert report["artifact"]=="forks/fork_2/dist/agent.py" and report["ok"] and report["similarity_ok"]
    assert report["artifact_bytes"]==report["source_bytes"]==899439 and report["artifact_sha256"]==PIN
    assert report["compared"]>=91 and report["agent_main"] and report["size_ok"]
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))


def evidence(work):
    if work:
        for name in REPORTS:assert read(name,P)==json.loads((work/(name+".json")).read_bytes()),name
        assert H((work/"arms/wce.py").read_bytes())==PIN
        assert (work/"team.txt").read_bytes() in [(HERE/k).read_bytes() for k in ("team-Codex.txt","freeze-team-Codex.txt") if (HERE/k).exists()]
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
    meta=json.loads((F/"agent_v61.json").read_bytes())
    gate=json.loads((F/"dist/gate-v61.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=899439,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==61 and meta["version_file"]==str(F/"agent_v61.py")
    assert meta["build"].startswith("U62.") and meta["status"]=="not submitted"
    assert meta["paid_evaluations"]==meta["submissions"]==[]
    assert meta["gates"]["report"]==str(F/"dist/gate-v61.json")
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
