"""Verify the frozen decision, the installed v64 or its archive, and the independent store."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,subprocess,argparse,ast
HERE=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
P=A/"v64-plan"
REV="017670ec604dada48c82019a344865813117e301"
PIN="27e6285c0860c1533524479c543dc5e2125a305c93a1f60525fbcc9b6b00b2e0"
H=lambda x:sha256(x).hexdigest()
read=lambda k,base=HERE:json.loads((base/(k+"-Codex.json")).read_bytes())
git=lambda *args:subprocess.check_output(["git","--no-optional-locks",*args])
REPORTS="shops tea events cancellation boundaries trace residuals previous matrix controls preserve replay recorded keep legacy retention".split()


def source(frozen):
    paths=(P,F/"update-plan-agent-v64-Codex-2026-12-19.md",F/"agent_v63.py",F/"agent_v63.json")
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",REV,"--",*paths).decode().splitlines()}
    assert len(files)==40 and git("hash-object","--",*files).decode().splitlines()==list(files.values())
    plan=runpy.run_path(str(P/"audit-Codex.py"))
    orig=(F/"agent_v63.py").read_text()
    generator=runpy.run_path(str(HERE/"generate-Codex.py"))
    chosen=generator["build"](orig,"clause").encode()
    versions=read("sources")["trials"]
    for arm in ("clause","tail","ack64"):
        x=generator["build"](orig,arm).encode()
        assert versions[arm]==dict(bytes=len(x),sha256=H(x),room=899999-len(x))
    assert versions["ack64"]==read("audit",P)["source"]["selected"]
    planned=plan["T"]["build"](orig,"ack64")
    delta=[(i,x) for i,(x,y) in enumerate(zip(planned.splitlines(),chosen.decode().splitlines()),1) if x!=y]
    assert len(delta)==1 and delta[0][0]==8947 and len(planned.splitlines())==len(chosen.decode().splitlines())
    assert len(chosen)==899837 and H(chosen)==PIN
    assert git("show",REV+":"+str(F/"agent.py"))==git("show",REV+":"+str(F/"dist/agent.py"))==orig.encode()
    if frozen:
        assert chosen==(F/"agent_v64.py").read_bytes()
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
    return dict(pinned=len(files),plan=REV,planned=info["selected"],selected=versions["clause"],preserved=len(old),methods=info["changes"])


def histories(work):
    folder=work/"history"
    assert read("sources")==json.loads((work/"sources.json").read_bytes())
    original=read("sources",P)
    assert original==json.loads((folder/"original.json").read_bytes())
    assert read("layout",P)==json.loads((folder/"layout.json").read_bytes())
    prior=original["trials"]["ack64"]
    current=read("sources")["trials"]["clause"]
    original["trials"]["ack64"]=current
    assert original==json.loads((folder/"sources.json").read_bytes())
    assert H((work/"arms/clause.py").read_bytes())==H((folder/"arms/ack64.py").read_bytes())==PIN
    def normalize(x):
        if isinstance(x,list):return [normalize(v) for v in x]
        if isinstance(x,dict):return {k:normalize(v) for k,v in x.items()}
        return prior["sha256"] if x==PIN else x
    for name in REPORTS:
        row=json.loads((folder/(name+".json")).read_bytes())
        if name=="preserve":
            assert row["arms"]["ack64"]["pin"]==current
            row["arms"]["ack64"]["pin"]=prior
        assert normalize(row)==read(name,P),name
    return dict(reports=len(REPORTS),names=REPORTS,sha256=PIN)


def independent():
    rows=read("film")
    shop=runpy.run_path(str(HERE/"film-Codex.py"))
    base=rows["u63"]["changes"]
    assert set(base)=={"/".join(map(str,k)) for k in shop["cases"]()} and len(base)==360
    expected={"u63":(214,122,122,0,0),"packed":(214,122,122,0,0),"ack64":(260,110,64,58,12),
              "tail":(268,122,68,54,0),"clause":(272,122,64,58,0)}
    assert rows.keys()==expected.keys()
    for arm,record in rows.items():
        fresh=shop["B"]["compare"](base,base|record["changes"])
        if arm=="u63":fresh["changes"]=base
        assert all(fresh[k]==record[k] for k in ("digest","by","changes"))
        assert {k:sorted(v) for k,v in fresh["flags"].items()}=={k:sorted(v) for k,v in record["flags"].items()}
        assert tuple(record["by"]["total"][k] for k in ("correct","valid","charge","gain","loss"))==expected[arm]
    assert not rows["packed"]["changes"] and set(rows["clause"]["flags"])=={"gain"}
    assert {k.split("/")[2] for k in rows["ack64"]["flags"]["loss"]}=={"broken","curly","single"}
    assert set(rows["clause"]["flags"]["gain"])==set(rows["ack64"]["flags"]["gain"])
    assert {k.split("/")[2] for k in set(rows["clause"]["flags"]["gain"])-set(rows["tail"]["flags"]["gain"])}=={"later"}
    for key,now in rows["clause"]["changes"].items():
        old=base[key]
        assert now==rows["ack64"]["changes"][key]
        assert now["cart"]==old["cart"] and now["events"]==old["events"] and now["messages"]==old["messages"]
        assert now["actions"][:-1]==old["actions"][:-1] and now["packets"]==old["packets"]
        assert not now["attempts"] and not now["bills"] and now["actions"][-1][0]=="refuse"
        assert not now["errors"] and not now["allowed"]
        if "/shared/" in key:assert now["actions"][-1][1]=={"decision":"exit"}
        else:assert now["reason"]=="No order placed."
        assert old["bills"] and "charge" in old["errors"]
    paths=read("path")
    harness=runpy.run_path(str(HERE/"path-Codex.py"))
    assert len(paths)==108 and set(paths)=={arm+"/"+k for arm in ("u63","ack64","tail","clause") for k in harness["KEYS"]}
    for key,events in paths.items():
        arm,case=key.split("/",1)
        final=[e for e in events if e["method"]=="act" and e["advanced"]][-1]
        row=rows[arm]["changes"].get(case,base[case])
        assert final["args"]==row["actions"][-1][1] and final["step"]==len(row["actions"]),key
    for route,absence in (("broken","ack64"),("later","tail")):
        for arm in ("ack64","tail","clause"):
            steps=paths[arm+"/1/22/"+route+"/merchant-data-noted"]
            answer=[e for e in steps if e["method"]=="note_reply"][-1]
            assert bool(answer["held_call"]=="Payment refused")==((arm==absence) if route=="broken" else (arm!=absence))
    return {arm:record["by"]["total"] for arm,record in rows.items()}


def builder(report):
    assert report["artifact"]=="forks/fork_2/dist/agent.py" and report["ok"] and report["similarity_ok"]
    assert report["artifact_bytes"]==report["source_bytes"]==899837 and report["artifact_sha256"]==PIN
    assert report["compared"]>=98 and report["agent_main"] and report["size_ok"]
    assert not any(report[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))


def evidence(work):
    if work:
        assert histories(work)==read("history")
        assert H((work/"arms/clause.py").read_bytes())==PIN
        assert (work/"team.txt").read_bytes() in [(HERE/k).read_bytes() for k in ("team-Codex.txt","freeze-team-Codex.txt") if (HERE/k).exists()]
    assert read("history")==dict(reports=len(REPORTS),names=REPORTS,sha256=PIN)
    dev=read("development")
    builder(dev)
    gates=read("gates")
    team=(HERE/"team-Codex.txt").read_text().splitlines()
    assert team[0].startswith("artifact "+PIN+" ") and team[0].endswith("354 354") and team[-1]=="worst 0"
    assert all(t.endswith(" 0 0") for t in team[1:-1])
    assert gates==dict(read("gates",P),**read("sources")["trials"]["clause"],team=[team[0],team[-1]]) and gates["current_passed"]==49 and gates["team"]==[team[0],team[-1]]
    return dict(checked=REPORTS,peers=dev["compared"],current=gates["current_passed"],
                authority=read("retention",P)["dialogue"]["dialogue"]["summary"])


def snapshot():
    meta=json.loads((F/"agent_v64.json").read_bytes())
    gate=json.loads((F/"dist/gate-v64.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=899837,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==64 and meta["version_file"]==str(F/"agent_v64.py")
    assert meta["build"].startswith("U65.") and meta["status"]=="not submitted"
    assert meta["paid_evaluations"]==meta["submissions"]==[]
    assert meta["gates"]["report"]==str(F/"dist/gate-v64.json")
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
