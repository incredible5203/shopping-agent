"""Verify the frozen decision, the installed v63 or its archive, and the independent store."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,subprocess,argparse,ast
HERE=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v63-plan"
REV="7baeb4073a03bcb0532b525c424843bf3fefccc3"
PIN="f3777f6439fe4204138d4d187952df7a705c5b8097af126c6f19ebc26280a047"
H=lambda x:sha256(x).hexdigest()
read=lambda k,base=HERE:json.loads((base/(k+"-Codex.json")).read_bytes())
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
REPORTS="answers contracts mixed panels retry boundaries trace residuals previous matrix controls preserve replay recorded keep legacy retention".split()


def source(frozen):
    paths=(P,F/"update-plan-agent-v63-Codex-2026-12-19.md",F/"agent_v62.py",F/"agent_v62.json")
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*paths).decode().splitlines()}
    assert len(files)==41 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    plan=runpy.run_path(str(P/"audit-Codex.py"))
    orig=(F/"agent_v62.py").read_text()
    generator=runpy.run_path(str(HERE/"generate-Codex.py"))
    chosen=generator["build"](orig,"cited").encode()
    versions=read("sources")["trials"]
    for arm in ("cited","start","scope"):
        x=generator["build"](orig,arm).encode()
        assert versions[arm]==dict(bytes=len(x),sha256=H(x),room=899999-len(x))
    assert versions["scope"]==read("audit",P)["source"]["selected"]
    planned=plan["T"]["build"](orig,"scope")
    delta=[(i,x) for i,(x,y) in enumerate(zip(planned.splitlines(),chosen.decode().splitlines()),1) if x!=y]
    assert len(delta)==1 and delta[0][0]==8943 and len(planned.splitlines())==len(chosen.decode().splitlines())
    assert len(chosen)==899969 and H(chosen)==PIN
    assert git("show",REV+":"+str(F/"agent.py"))==git("show",REV+":"+str(F/"dist/agent.py"))==orig.encode()
    if frozen:
        assert chosen==(F/"agent_v63.py").read_bytes()
    else:assert chosen==(F/"agent.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    def signatures(body):
        tree=ast.parse(body)
        return [(n.name,ast.dump(n.args)) for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
    old=signatures(orig)
    new=signatures(chosen)
    assert len(old)==1281 and new==old
    if "--working" in sys.argv:raise SystemExit("Use --frozen for archive verification")
    info=plan["source"]()
    assert info==read("audit",P)["source"]
    return dict(pinned=len(files),plan=REV,planned=info["selected"],selected=versions["cited"],preserved=len(old),methods=info["changes"])


def histories(work):
    folder=work/"history"
    assert read("sources")==json.loads((work/"sources.json").read_bytes())
    original=read("sources",P)
    assert original==json.loads((folder/"original.json").read_bytes())
    prior=original["trials"]["scope"]
    current=read("sources")["trials"]["cited"]
    original["trials"]["scope"]=current
    assert original==json.loads((folder/"sources.json").read_bytes())
    assert H((work/"arms/cited.py").read_bytes())==H((folder/"arms/scope.py").read_bytes())==PIN
    def normalize(x):
        if isinstance(x,list):return [normalize(v) for v in x]
        if isinstance(x,dict):return {k:normalize(v) for k,v in x.items()}
        return prior["sha256"] if x==PIN else x
    for name in REPORTS:
        row=json.loads((folder/(name+".json")).read_bytes())
        if name=="preserve":
            assert row["arms"]["scope"]["pin"]==current
            row["arms"]["scope"]["pin"]=prior
        assert normalize(row)==read(name,P),name
    return dict(reports=len(REPORTS),names=REPORTS,sha256=PIN)


def verify_gifts():
    rows=read("gifts")
    shop=runpy.run_path(str(HERE/"gifts-Codex.py"))
    base=rows["u62"]["changes"]
    assert set(base)=={"/".join(map(str,k)) for k in shop["cases"]()} and len(base)==186
    expected={"u62":(130,85,47,0,0),"scope":(136,68,24,23,17),"start":(145,81,28,19,4),"cited":(153,85,24,23,0)}
    assert rows.keys()==expected.keys()
    for arm,record in rows.items():
        fresh=shop["B"]["compare"](base,base|record["changes"])
        if arm=="u62":fresh["changes"]=base
        assert all(fresh[k]==record[k] for k in ("digest","by","changes"))
        assert {k:sorted(v) for k,v in fresh["flags"].items()}=={k:sorted(v) for k,v in record["flags"].items()}
        assert tuple(record["by"]["total"][k] for k in ("correct","valid","charge","gain","loss"))==expected[arm]
    assert set(rows["cited"]["flags"])=={"gain"}
    assert set(rows["scope"]["flags"]["loss"])==set(rows["scope"]["changes"])-set(rows["cited"]["changes"])
    assert {k.split("/")[2] for k in rows["scope"]["flags"]["loss"]}=={"printed","single","curly","inside"}
    assert {k.split("/")[2] for k in rows["start"]["flags"]["loss"]}=={"inside"}
    assert len(rows["cited"]["changes"])==24
    for key,now in rows["cited"]["changes"].items():
        old=base[key]
        assert now==rows["scope"]["changes"][key]
        assert now["cart"]==old["cart"] and now["events"]==old["events"] and now["messages"]==old["messages"]
        assert now["actions"][:-1]==old["actions"][:-1] and now["packets"]==old["packets"]
        assert not now["attempts"] and not now["bills"] and now["actions"][-1][0]=="refuse"
        assert not now["errors"] and not now["allowed"]
        if "/shared/" in key:assert now["actions"][-1][1]=={"choice":"leave"}
        else:assert now["reason"]=="No order placed."
        if key in rows["cited"]["flags"]["gain"]:assert old["bills"] and "charge" in old["errors"]
        else:assert not old["errors"] and not old["bills"] and "/pause/" in key
    actual=base|rows["cited"]["changes"]
    assert sum(max(v["packets"])>1 for v in actual.values())==83
    assert sum(len(v["packets"]) for v in actual.values())==1987
    return {arm:record["by"]["total"] for arm,record in rows.items()}


def independent():
    return verify_gifts()


def builder(report):
    assert report["artifact"]=="forks/fork_2/dist/agent.py" and report["ok"] and report["similarity_ok"]
    assert report["artifact_bytes"]==report["source_bytes"]==899969 and report["artifact_sha256"]==PIN
    assert report["compared"]>=96 and report["agent_main"] and report["size_ok"]
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))


def evidence(work):
    if work:
        assert histories(work)==read("history")
        assert H((work/"arms/cited.py").read_bytes())==PIN
        assert (work/"team.txt").read_bytes() in [(HERE/k).read_bytes() for k in ("team-Codex.txt","freeze-team-Codex.txt") if (HERE/k).exists()]
    assert read("history")==dict(reports=len(REPORTS),names=REPORTS,sha256=PIN)
    dev=read("development")
    builder(dev)
    gates=read("gates")
    team=(HERE/"team-Codex.txt").read_text().splitlines()
    assert team[0].startswith("artifact "+PIN+" ") and team[0].endswith("354 354") and team[-1]=="worst 0"
    assert all(t.endswith(" 0 0") for t in team[1:-1])
    assert gates==dict(read("gates",P),**read("sources")["trials"]["cited"],team=[team[0],team[-1]]) and gates["current_passed"]==49 and gates["team"]==[team[0],team[-1]]
    return dict(checked=REPORTS,peers=dev["compared"],current=gates["current_passed"],
                authority=read("retention",P)["dialogue"]["dialogue"]["summary"])


def snapshot():
    meta=json.loads((F/"agent_v63.json").read_bytes())
    gate=json.loads((F/"dist/gate-v63.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=899969,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==63 and meta["version_file"]==str(F/"agent_v63.py")
    assert meta["build"].startswith("U64.") and meta["status"]=="not submitted"
    assert meta["paid_evaluations"]==meta["submissions"]==[]
    assert meta["gates"]["report"]==str(F/"dist/gate-v63.json")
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
