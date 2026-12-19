"""Verify the frozen decision, the installed v62 or its archive, and the independent store."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,subprocess,argparse,ast
HERE=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v62-plan"
REV="345770e45f5de0a9c0aa8a4fe0f57112241ce106"
PIN="61467000c52916e7d24db6be00dfe5eb35723c427725cfb91b50d1966c94365c"
H=lambda x:sha256(x).hexdigest()
read=lambda k,base=HERE:json.loads((base/(k+"-Codex.json")).read_bytes())
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
REPORTS="sources sewing plain strict previous boundaries retry trace matrix controls preserve replay recorded keep legacy retention".split()


def source(frozen):
    paths=(P,F/"update-plan-agent-v62-Codex-2026-12-19.md",F/"agent_v61.py",F/"agent_v61.json")
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*paths).decode().splitlines()}
    assert len(files)==35 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    plan=runpy.run_path(str(P/"audit-Codex.py"))
    orig=(F/"agent_v61.py").read_text()
    chosen=plan["T"]["build"](orig,"am").encode()
    assert len(chosen)==899489 and H(chosen)==PIN
    assert git("show",REV+":"+str(F/"agent.py"))==git("show",REV+":"+str(F/"dist/agent.py"))==orig.encode()
    if frozen:
        assert chosen==(F/"agent_v62.py").read_bytes()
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
    return dict(pinned=len(files),plan=REV,selected=info["selected"],preserved=len(old),methods=info["changes"])


def hardware(name):
    rows=read(name)
    base=rows["u61"]["changes"]
    lib=runpy.run_path(str(HERE/(name+"-Codex.py")))
    shop=lib if name=="hardware" else lib["Y"]
    assert set(base)=={"/".join(map(str,k)) for k in lib["cases"]()}
    assert (len(base),set(rows))==((296,{"u61","a","m","am"}) if name=="hardware" else (54,{"u61","am"}))
    for arm,record in rows.items():
        fresh=shop["B"]["compare"](base,base|record["changes"])
        if arm=="u61":fresh["changes"]=base
        assert fresh["digest"]==record["digest"] and fresh["by"]==record["by"] and fresh["changes"]==record["changes"]
        assert {k:sorted(v) for k,v in fresh["flags"].items()}=={k:sorted(v) for k,v in record["flags"].items()}
    if "m" in rows:assert not rows["m"]["changes"]
    trial=rows["am"]
    assert not ({"loss","protected","new","extra","false_reason"} & set(trial["flags"]))
    totals=trial["by"]["total"]
    expected=(220,64,26,48,16,4601,3499,3238,140) if name=="hardware" else (39,9,3,18,4,854,595,589,6)
    current=base|trial["changes"]
    assert tuple(totals[k] for k in ("correct","valid","charge","gain","miss","requests","steps"))+(
        sum(len(r["packets"]) for r in current.values()),sum(max(r["packets"])>1 for r in current.values()))==expected
    for key,now in current.items():
        assert sum(now["packets"])==len(now["actions"]) and min(now["packets"])>=1
        assert len(now["packets"])<=len(base[key]["packets"])
        if "charge" in now["errors"]:
            assert key.split("/")[2] in ("late","new_revision","unreported") and "notice" in now["errors"]
    for key,now in trial["changes"].items():
        old=base[key]
        assert now["cart"]==old["cart"] and now["events"]==old["events"]
        assert not now["bills"] and now["actions"][-1][0]=="refuse"
        assert key.split("/")[-1] in ("stop","veto")
        if "/different/" in key:
            assert {k for k in old if old[k]!=now[k]}=={"models"} and len(now["models"])<len(old["models"])
            assert not old["attempts"] and not old["bills"] and not old["errors"]
            continue
        assert now["reason"]==("Skipped" if "enum" in key else "No order placed.")
        assert now["messages"]==old["messages"][:len(now["messages"])]
        assert now["actions"][:-1]==old["actions"][:len(now["actions"])-1]
        assert now["messages"][-2]["kind"]=="notice" and now["messages"][-2]["delivered"]
        assert now["messages"][-1]["kind"]=="grant" and now["messages"][-1]["ready"]
        assert not now["attempts"] and old["attempts"] and len(now["models"])<=len(old["models"])
    assert all(len(r["events"])<=1 or "/new_revision/" in k for k,r in base.items())
    assert all(not r["events"] or "/refused/" in k or r["events"][0][0]>=1 for k,r in base.items())
    return {k:v["by"]["total"] for k,v in rows.items()}


def independent():
    traces=read("path")
    assert len(traces)==34
    for name in ("hardware","horizons"):
        rows=read(name)
        for key,events in traces.items():
            arm,k=key.split("/",1)
            if k not in rows["u61"]["changes"]:continue
            row=(rows["u61"]["changes"]|rows[arm]["changes"])[k]
            assert events and max(e["step"] for e in events)<=len(row["actions"])
    assert any(e["method"]=="after_total" and e.get("out") is True for e in traces["am/3/22/both/stop"])
    assert not any(e["method"]=="after_total" and e.get("out") is True for e in traces["u61/3/22/both/stop"])
    return {name:hardware(name) for name in ("hardware","horizons")}


def builder(report):
    assert report["artifact"]=="forks/fork_2/dist/agent.py" and report["ok"] and report["similarity_ok"]
    assert report["artifact_bytes"]==report["source_bytes"]==899489 and report["artifact_sha256"]==PIN
    assert report["compared"]>=91 and report["agent_main"] and report["size_ok"]
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))


def evidence(work):
    if work:
        for name in REPORTS:assert read(name,P)==json.loads((work/(name+".json")).read_bytes()),name
        assert H((work/"arms/am.py").read_bytes())==PIN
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
    meta=json.loads((F/"agent_v62.json").read_bytes())
    gate=json.loads((F/"dist/gate-v62.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=899489,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==62 and meta["version_file"]==str(F/"agent_v62.py")
    assert meta["build"].startswith("U63.") and meta["status"]=="not submitted"
    assert meta["paid_evaluations"]==meta["submissions"]==[]
    assert meta["gates"]["report"]==str(F/"dist/gate-v62.json")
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
