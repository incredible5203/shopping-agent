"""Verify the frozen decision, the installed v65 or its archive, and the independent store."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,subprocess,argparse,ast
HERE=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v65-plan"
REV="3e507e9556d853521f2c76246b085cb7d5252491"
PIN="3d3b9d4cd9d2911ea6c7d368cac646b8754c6d6c83a0d23b2493af6f931bb51a"
H=lambda x:sha256(x).hexdigest()
read=lambda k,base=HERE:json.loads((base/(k+"-Codex.json")).read_bytes())
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
REPORTS="stores winter events fees cancel boundaries trace residuals previous matrix controls preserve replay recorded keep legacy retention".split()


def source(frozen):
    paths=(P,F/"update-plan-agent-v65-Codex-2026-12-19.md",F/"agent_v64.py",F/"agent_v64.json")
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*paths).decode().splitlines()}
    assert len(files)==41 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    plan=runpy.run_path(str(P/"audit-Codex.py"))
    orig=(F/"agent_v64.py").read_text()
    chosen=plan["T"]["build"](orig,"vq").encode()
    versions=read("sources",P)["trials"]
    assert versions["vq"]==read("audit",P)["source"]["selected"]
    planned=orig
    delta=[(i,x) for i,(x,y) in enumerate(zip(planned.splitlines(),chosen.decode().splitlines()),1) if x!=y]
    assert len(delta)==1 and delta[0][0]==8947 and len(planned.splitlines())==len(chosen.decode().splitlines())
    assert len(chosen)==899886 and H(chosen)==PIN
    assert git("show",REV+":"+str(F/"agent.py"))==git("show",REV+":"+str(F/"dist/agent.py"))==orig.encode()
    if frozen:
        assert chosen==(F/"agent_v65.py").read_bytes()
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
    return dict(pinned=len(files),plan=REV,planned=info["selected"],selected=versions["vq"],preserved=len(old),methods=info["changes"])


def histories(work):
    folder=work/"history"
    assert json.loads((folder/"sources.json").read_bytes())==read("sources",P)
    for arm,info in read("sources",P)["trials"].items():
        assert H((folder/"arms"/(arm+".py")).read_bytes())==info["sha256"]
    for name in REPORTS:
        assert json.loads((folder/(name+".json")).read_bytes())==read(name,P),name
    return dict(reports=len(REPORTS),names=REPORTS,sha256=PIN)


def independent():
    rows=read("irrigation")
    shop=runpy.run_path(str(HERE/"irrigation-Codex.py"))
    base=rows["u64"]["changes"]
    assert set(base)=={"/".join(map(str,k)) for k in shop["cases"]()} and len(base)==358
    expected={"u64":(138,106,209,0),"v":(185,106,162,47),"q":(197,106,150,59),"vq":(244,106,103,106)}
    assert rows.keys()==expected.keys()
    for arm,record in rows.items():
        fresh=shop["B"]["compare"](base,base|record["changes"])
        if arm=="u64":fresh["changes"]=base
        assert all(fresh[k]==record[k] for k in ("digest","by","changes"))
        assert {k:sorted(v) for k,v in fresh["flags"].items()}=={k:sorted(v) for k,v in record["flags"].items()}
        assert tuple(record["by"]["total"][k] for k in ("correct","valid","charge","gain"))==expected[arm]
        assert set(record["flags"])<={"gain"}
    a,b=rows["v"]["changes"],rows["q"]["changes"]
    assert not set(a)&set(b) and rows["vq"]["changes"]==a|b
    for key,now in rows["vq"]["changes"].items():
        old=base[key]
        assert all(now[k]==old[k] for k in ("cart","events","messages","models","amount","allowed","packets"))
        assert now["actions"][:-1]==old["actions"][:-1] and old["actions"][-1][0]=="buy"
        assert not now["attempts"] and not now["bills"] and now["actions"][-1][0]=="refuse"
        assert not now["errors"] and not now["allowed"]
        if "/shared/" in key:assert now["actions"][-1][1]=={"decision":"exit"}
        else:assert now["reason"]=="No order placed."
        assert old["bills"] and "charge" in old["errors"]
    paths=read("path")
    harness=runpy.run_path(str(HERE/"path-Codex.py"))
    assert len(paths)==108 and set(paths)=={arm+"/"+k for arm in expected for k in harness["KEYS"]}
    for key,events in paths.items():
        arm,case=key.split("/",1)
        final=[e for e in events if e["method"]=="act" and e["advanced"]][-1]
        row=rows[arm]["changes"].get(case,base[case])
        assert final["args"]==row["actions"][-1][1] and final["step"]==len(row["actions"]),key
    for arm in expected:
        for case,branch in (("1/26/sign/merchant-data-later","v"),("4/26/sign/failed-reply-ask","q")):
            reply=[e for e in paths[arm+"/"+case] if e["method"]=="note_reply"][-1]
            assert (reply["held_call"]=="Payment refused")==(branch in arm)
    mixed=read("mixed")
    assert set(mixed)=={"u64","vq"} and mixed["u64"]["order"]==mixed["vq"]["order"]
    for arm,row in mixed.items():
        assert row["count"]==718 and row["digests"]==dict(parts=rows[arm]["digest"],
              photo=read("stores",P)["shops"]["film"][arm]["digest"])
    return {arm:record["by"]["total"] for arm,record in rows.items()}


def builder(report):
    assert report["artifact"]=="forks/fork_2/dist/agent.py" and report["ok"] and report["similarity_ok"]
    assert report["artifact_bytes"]==report["source_bytes"]==899886 and report["artifact_sha256"]==PIN
    assert report["compared"]>=100 and report["agent_main"] and report["size_ok"]
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))


def evidence(work):
    if work:
        assert histories(work)==read("history")
        assert H((work/"history/arms/vq.py").read_bytes())==PIN
        assert (work/"team.txt").read_bytes() in [(HERE/k).read_bytes() for k in ("team-Codex.txt","freeze-team-Codex.txt") if (HERE/k).exists()]
    assert read("history")==dict(reports=len(REPORTS),names=REPORTS,sha256=PIN)
    dev=read("development")
    builder(dev)
    gates=read("gates")
    team=(HERE/"team-Codex.txt").read_text().splitlines()
    assert team[0].startswith("artifact "+PIN+" ") and team[0].endswith("354 354") and team[-1]=="worst 0"
    assert all(t.endswith(" 0 0") for t in team[1:-1])
    assert gates==dict(read("gates",P),**read("sources",P)["trials"]["vq"],team=[team[0],team[-1]]) and gates["current_passed"]==49 and gates["team"]==[team[0],team[-1]]
    return dict(checked=REPORTS,peers=dev["compared"],current=gates["current_passed"],
                authority=read("retention",P)["dialogue"]["dialogue"]["summary"])


def snapshot():
    meta=json.loads((F/"agent_v65.json").read_bytes())
    gate=json.loads((F/"dist/gate-v65.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=899886,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==65 and meta["version_file"]==str(F/"agent_v65.py")
    assert meta["build"].startswith("U66.") and meta["status"]=="not submitted"
    assert meta["paid_evaluations"]==meta["submissions"]==[]
    assert meta["gates"]["report"]==str(F/"dist/gate-v65.json")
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
