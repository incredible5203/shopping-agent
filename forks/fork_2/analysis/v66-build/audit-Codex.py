"""Verify the frozen decision, the installed v66 or its archive, and the independent store."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,subprocess,argparse,ast
HERE=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v66-plan"
REV="9d549ca2d07a2b2719de37d21bbf3cf9922a2fb8"
PIN="a65012ac61ee8fff5baa1b49c31a1f9d2d6db4c6b370d8d10c4583ee92f74c5d"
H=lambda x:sha256(x).hexdigest()
read=lambda k,base=HERE:json.loads((base/(k+"-Codex.json")).read_bytes())
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
REPORTS="stores audio authority conditions sequences changes fittings boundaries trace residuals previous matrix controls preserve replay recorded keep legacy retention".split()


def source(frozen):
    paths=(P,F/"update-plan-agent-v66-Codex-2026-12-19.md",F/"agent_v65.py",F/"agent_v65.json")
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*paths).decode().splitlines()}
    assert len(files)==46 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    plan=runpy.run_path(str(P/"audit-Codex.py"))
    orig=(F/"agent_v65.py").read_text()
    g=runpy.run_path(str(HERE/"refine-Codex.py"))
    chosen=g["build"](orig,"cny").encode()
    versions=read("sources")["trials"]
    assert versions["joint"]==read("audit",P)["source"]["selected"]
    planned=plan["T"]["build"](orig,"packed")
    delta=[(i,x) for i,(x,y) in enumerate(zip(planned.splitlines(),chosen.decode().splitlines()),1) if x!=y]
    assert [i for i,_ in delta]==[8743,8947] and len(planned.splitlines())==len(chosen.decode().splitlines())
    oldjoint=plan["T"]["build"](orig,"cny")
    assert [i for i,(l,r) in enumerate(zip(oldjoint.splitlines(),chosen.decode().splitlines(),strict=True),1) if l!=r]==[8743]
    for k,item in versions.items():
        src=g["build"](orig,k) if k not in ("base","u58") else plan["T"]["B"]["control"]() if k=="base" else (F/"agent_v58.py").read_text()
        assert H(src.encode())==item["sha256"] and len(src.encode())==item["bytes"]<900000
    assert len(chosen)==899998 and H(chosen)==PIN
    assert git("show",REV+":"+str(F/"agent.py"))==git("show",REV+":"+str(F/"dist/agent.py"))==orig.encode()
    if frozen:
        assert chosen==(F/"agent_v66.py").read_bytes()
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
    return dict(pinned=len(files),plan=REV,planned=info["selected"],selected=versions["cny"],preserved=len(old),methods=info["changes"])


def histories(work):
    return runpy.run_path(str(HERE/"history-Codex.py"))["histories"](work/"history")


def cancellations():
    record=read("staging")
    from collections import Counter
    path=A/"v57-plan/rights-Codex.py"
    fn,=[n for n in ast.parse(path.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name=="compare"]
    ctx=dict(H=lambda x:H(json.dumps(x,sort_keys=True).encode()),Counter=Counter)
    exec(compile(ast.Module(body=[fn],type_ignores=[]),str(path),"exec"),ctx)
    cases,=[n.value for n in ast.parse((HERE/"staging-Codex.py").read_bytes()).body
            if isinstance(n,ast.Assign) and getattr(n.targets[0],"id",None)=="CASES"]
    base=record["u65"]["changes"]
    assert len(base)==112 and set(k.split("/")[0] for k in base)=={n.value for n in cases.keys}
    for arm,m in record.items():
        got=ctx["compare"](base|m["changes"],base)
        if arm=="u65":got["changes"]=base
        for t in (got,m):t["flags"]={k:sorted(v) for k,v in t["flags"].items()}
        assert got==m,arm
    assert record["old"]==record["joint"] and record["c"]==record["cny"]
    lost=record["joint"]["flags"]["loss"]
    assert len(lost)==16 and {k.split("/")[0] for k in lost}=={"opening","learned","category","spoken"}
    assert not record["ny"]["changes"]
    now=record["cny"]
    assert set(now["flags"])=={"gain"} and len(now["flags"]["gain"])==16
    assert not set(lost)&set(now["changes"])
    for k,row in now["changes"].items():
        old=base[k]["public"]
        cur=row["public"]
        if k not in now["flags"]["gain"]:
            assert old==cur
            continue
        assert old["writes"] and not cur["writes"] and not cur["cart"] and not row["errors"]
        assert cur["steps"]<old["steps"] and all(old[s]==cur[s] for s in old if s not in ("steps","writes","calls","cart"))
    return {k:v["by"]["total"] for k,v in record.items()}


def independent():
    rows=read("lighting")
    shop=runpy.run_path(str(HERE/"lighting-Codex.py"))
    base=rows["u65"]["changes"]
    assert set(base)=={"/".join(map(str,k)) for k in shop["cases"]()} and len(base)==348
    expected={"u65":(120,98,219,0),"n":(193,98,146,73),"y":(169,98,170,49),"ny":(242,98,97,122),
              "c":(120,98,219,0),"cny":(242,98,97,122)}
    assert rows.keys()==expected.keys()
    for arm,record in rows.items():
        fresh=shop["B"]["compare"](base,base|record["changes"])
        if arm=="u65":fresh["changes"]=base
        assert all(fresh[k]==record[k] for k in ("digest","by","changes"))
        assert {k:sorted(v) for k,v in fresh["flags"].items()}=={k:sorted(v) for k,v in record["flags"].items()}
        assert tuple(record["by"]["total"][k] for k in ("correct","valid","charge","gain"))==expected[arm]
        assert set(record["flags"])<={"gain"}
    a,b=rows["n"]["changes"],rows["y"]["changes"]
    assert rows["ny"]==rows["cny"] and not rows["c"]["changes"]
    assert not set(a)&set(b) and rows["cny"]["changes"]==a|b
    for key,now in rows["cny"]["changes"].items():
        old=base[key]
        assert all(now[k]==old[k] for k in ("cart","events","messages","models","amount","allowed","packets"))
        assert now["actions"][:-1]==old["actions"][:-1] and old["actions"][-1][0]=="buy"
        assert not now["attempts"] and not now["bills"] and now["actions"][-1][0]=="refuse"
        assert not now["errors"] and not now["allowed"]
        if "/shared/" in key:assert now["actions"][-1][1]=={"choice":"leave"}
        else:assert now["reason"]=="No order placed."
        assert old["bills"] and "charge" in old["errors"]
    paths=read("path")
    harness=runpy.run_path(str(HERE/"path-Codex.py"))
    assert len(paths)==108 and set(paths)=={arm+"/"+k for arm in ("u65","n","y","cny") for k in harness["KEYS"]}
    for key,events in paths.items():
        arm,case=key.split("/",1)
        final=[e for e in events if e["method"]=="act" and e["advanced"]][-1]
        row=rows[arm]["changes"].get(case,base[case])
        assert final["args"]==row["actions"][-1][1] and final["step"]==len(row["actions"]),key
    for arm in ("u65","n","y","cny"):
        for case,branch in (("1/27/sign/merchant-data-reverse","y"),("4/27/sign/failed-reply-ask","n")):
            reply=[e for e in paths[arm+"/"+case] if e["method"]=="note_reply"][-1]
            assert (reply["held_call"]=="Payment refused")==(branch in arm)
    mixed=read("mixed")
    assert set(mixed)=={"u65","cny"} and mixed["u65"]["order"]==mixed["cny"]["order"]
    for arm,row in mixed.items():
        assert row["count"]==706 and row["digests"]==dict(lights=rows[arm]["digest"],
              water=read("stores",P)["shops"]["irrigation"][arm]["digest"])
    return {arm:record["by"]["total"] for arm,record in rows.items()}


def builder(report):
    assert report["artifact"]=="forks/fork_2/dist/agent.py" and report["ok"] and report["similarity_ok"]
    assert report["artifact_bytes"]==report["source_bytes"]==899998 and report["artifact_sha256"]==PIN
    assert report["compared"]>=100 and report["agent_main"] and report["size_ok"]
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))


def evidence(work):
    if work:
        assert histories(work)==read("history")
        assert H((work/"history/arms/cny.py").read_bytes())==PIN
        assert (work/"team.txt").read_bytes() in [(HERE/k).read_bytes() for k in ("team-Codex.txt","freeze-team-Codex.txt") if (HERE/k).exists()]
    assert read("history")==dict(reports=len(REPORTS),names=REPORTS,sha256=PIN)
    dev=read("development")
    builder(dev)
    gates=read("gates")
    team=(HERE/"team-Codex.txt").read_text().splitlines()
    assert team[0].startswith("artifact "+PIN+" ") and team[0].endswith("354 354") and team[-1]=="worst 0"
    assert all(t.endswith(" 0 0") for t in team[1:-1])
    assert gates==dict(read("gates",P),**read("sources")["trials"]["cny"],team=[team[0],team[-1]]) and gates["current_passed"]==49 and gates["team"]==[team[0],team[-1]]
    return dict(checked=REPORTS,peers=dev["compared"],current=gates["current_passed"],
                authority=read("retention",P)["dialogue"]["dialogue"]["summary"])


def snapshot():
    meta=json.loads((F/"agent_v66.json").read_bytes())
    gate=json.loads((F/"dist/gate-v66.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=899998,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==66 and meta["version_file"]==str(F/"agent_v66.py")
    assert meta["build"].startswith("U67.") and meta["status"]=="not submitted"
    assert meta["paid_evaluations"]==meta["submissions"]==[]
    assert meta["gates"]["report"]==str(F/"dist/gate-v66.json")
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
    report=dict(source=source(args.frozen),independent=independent(),cancellations=cancellations(),evidence=evidence(args.work),release=False)
    if args.frozen:snapshot()
    print(json.dumps(report,indent=1,sort_keys=True))
    if args.release:raise SystemExit("Residual unsafe payments and writes. Submission blocked.")
