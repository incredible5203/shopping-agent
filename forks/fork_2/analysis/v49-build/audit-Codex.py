"""Audit v49 using the approved plan, immutable source, receipts and regression records."""
from pathlib import Path
from collections import Counter
import argparse,runpy,json,sys
HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
P=HERE.parent/"v49-plan"
REV="e5e46d5487e54d36594e44ff90c5e6a80c971a92"
PIN="97f23527da74332b0e51100edf87129f914c0bfe8fab08ca07ebced640f40dfc"
PREV=runpy.run_path(str(HERE.parent/"v48-build/audit-Codex.py"))
digest,git,read=PREV["digest"],PREV["git"],PREV["read"]
REPORTS="audit amounts challenge dispatch editing endpoints fresh gates grants grid interaction limits links matrix past preference preserve previous prior rechecked reserve separate sources study trace transfer unseen".split()

def reconstruct(frozen):
    src=runpy.run_path(str(P/"trials-Codex.py"))
    manifest=read("sources",P)
    raw=(F/("agent_v49.py" if frozen else "dist/agent.py")).read_bytes()
    if not frozen:assert raw==(F/"agent.py").read_bytes()
    assert len(raw)==899857 and digest(raw)==PIN
    assert manifest["selected"]=="cyp" and manifest["trials"]["cyp"]["sha256"]==PIN
    old=(F/"agent_v48.py").read_bytes()
    assert old==git("show",REV+":forks/fork_2/agent_v48.py")==git("show",REV+":forks/fork_2/agent.py")
    assert old==git("show",REV+":forks/fork_2/dist/agent.py")
    assert src["PIN"]==digest(old)==manifest["control48"]
    layout=src["S"]["L"]["inspect"](F/"agent_v48.py")
    assert json.loads(json.dumps(layout))==manifest["layout"]
    text=old.decode().splitlines(keepends=True)
    for i,c in layout["sites"]:
        assert text[i-1][c-1:c+2]==" = "
        text[i-1]=text[i-1][:c-1]+"="+text[i-1][c+2:]
    room="".join(text)
    assert len(old)-len(room.encode())==1632
    stage=room
    for name in ("room","c","cy","cyp"):
        if name!="room":stage=src["edit"](stage,name[-1])
        assert manifest["trials"][name]["sha256"]==digest(stage.encode())
    assert stage.encode()==raw
    a,b,c=[src["R"]["shape"](s) for s in (old.decode(),room,stage)]
    assert a==b and a["count"]==1278 and dict(a,methods=c["methods"])==c
    assert [a,b,c]==manifest["scope"]
    changed=sorted(k for k,h in a["methods"].items() if c["methods"][k]!=h)
    assert changed==["Interview.note_reply","Request.request_scope"]
    return dict(control=digest(old),changed=changed,signatures=a["count"],layout_saved=1632,selected=manifest["trials"]["cyp"])

def builder(report):
    expected=read("build",P)
    assert report["artifact"]=="forks/fork_2/dist/agent.py"
    assert report["ok"] and report["compared"]>=expected["compared"]==67
    assert report["similarity_ok"] and max(report["similarity_worst_unpublished"].values())<=0.98
    for k in expected.keys()-{"artifact","similarity","compared","similarity_worst_unpublished"}:
        assert report[k]==expected[k],k
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==899857

def inventory(work):
    report=read("corpus",HERE)
    items=report["inputs"]
    assert report["comparisons"]==67 and report["control"]==REV and len(items)==71
    files=git("ls-tree","-r",REV,"--",*items).decode().splitlines()
    blobs={line.split("\t")[1]:line.split()[2] for line in files}
    assert blobs=={name:item["blob"] for name,item in items.items()}
    for name,item in items.items():
        other=item["covered_by"]
        if other!=name:
            assert name.endswith("/dist/agent.py") and other.startswith(name.split("/dist/")[0]+"/agent_v")
            assert blobs[other]==blobs[name]
    if work:
        actual=git("hash-object","--",*(i["covered_by"] for i in items.values())).decode().splitlines()
        assert actual==[v["blob"] for v in items.values()]

def snapshot():
    meta=json.loads((F/"agent_v49.json").read_bytes())
    gate=json.loads((F/"dist/gate-v49.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=899857,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==49 and meta["version_file"]=="forks/fork_2/agent_v49.py"
    assert meta["build"].startswith("U50.") and meta["status"]=="not submitted"
    assert not meta["paid_evaluations"] and not meta["submissions"]
    assert meta["gates"]["report"]=="forks/fork_2/dist/gate-v49.json"
    assert all(v==gate[k] for k,v in meta["gates"].items() if k!="report")
    for path in ("agent.py","dist/agent.py"):
        assert git("show",meta["build_commit"]+":forks/fork_2/"+path)==(F/"agent_v49.py").read_bytes()

def evidence(work):
    files=git("ls-tree","-r",REV,"--","forks/fork_2/analysis/v49-plan",
              "forks/fork_2/update-plan-agent-v49-Codex-2026-12-18.md").decode().splitlines()
    tracked={line.split("\t")[1]:line.split()[2] for line in files}
    actual=git("hash-object","--",*tracked).decode().splitlines()
    assert len(tracked)==50 and list(tracked.values())==actual
    reports={p.name.removesuffix("-Codex.json"):p for p in P.glob("*-Codex.json")}
    assert len(reports)==33 and len(REPORTS)==27
    if work:
        for name in REPORTS:assert (work/(name+".json")).read_bytes()==reports[name].read_bytes(),name
        for n in ("development","corpus","gates","independent"):
            assert (work/(n+".json")).read_bytes()==(HERE/(n+"-Codex.json")).read_bytes(),n
        assert (work/"arms/cyp.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    audit=read("audit",P)
    assert not audit["release"] and audit["trial"]["sha256"]==PIN
    assert audit["regression"]["matrix"]==[3531,3531,4156]
    assert audit["independent"]["products"]==540 and audit["independent"]["checkout"]==292
    report=read("development",HERE)
    builder(report)
    inventory(work)
    gates=read("gates",HERE)
    assert gates==read("gates",P) and gates["current_passed"]==49 and gates["team"][-1]=="worst 0"
    assert gates["sha256"]==PIN and gates["bytes"]==899857 and gates["room"]==142
    return dict(plan=REV,plan_audit=digest(reports["audit"].read_bytes()),reproduced=REPORTS,
                comparisons=report["compared"],current=gates["current_passed"],
                regression=audit["regression"],panels=audit["panels"])

def independent():
    env=runpy.run_path(str(HERE/"independent-Codex.py"))
    raw=read("independent",HERE)
    for k,label in (("ITEMS","items"),("OPTIONAL","entry"),("CASES","cases")):
        assert json.loads(json.dumps(env[k]))==raw[label]
    result=env["verify"](raw["rows"])
    assert result==raw["summary"]
    assert not any(v["regressions"] for v in result.values())
    for key,expected in {"store-v48":(624,312,240,264,96,24),"store-v49":(624,504,240,84,24,24),
                         "entry-v48":(18,12,12,6,6,0),"entry-v49":(18,18,12,0,0,0)}.items():
        assert tuple(result[key]["counts"][k] for k in ("cases","clean","orders","payments","edits","missed"))==expected
    assert len(result["store-v49"]["gains"])==192 and len(result["entry-v49"]["gains"])==6
    return {k:dict(counts=v["counts"],gained=len(v["gains"]),remaining=Counter(i.split("/")[0] for i in v["errors"])) for k,v in result.items()}

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--work",type=Path)
    parser.add_argument("--frozen",action="store_true")
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    data=dict(source=reconstruct(args.frozen),independent=independent(),evidence=evidence(args.work),submission=False)
    if args.frozen:snapshot()
    print(json.dumps(data,indent=1,sort_keys=True))
    if args.release:raise SystemExit("Residual unsafe paths. Submission blocked.")
