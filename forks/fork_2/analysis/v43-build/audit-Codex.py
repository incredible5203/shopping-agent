"""Verify the approved installation, regression evidence and immutable v43 record."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse,ast,json,runpy,subprocess

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
ROOT=F.parents[1]
P=HERE.parent/"v43-plan"
REV="d52b9998a7d7d8189b03b96b7f292b9c0f3a77da"
PIN="ae1b642cab50d6e7dc8ce8bf603696500366f724c9af58d39778fc14cbf3a537"
KEY="acw"


def digest(data):
    return sha256(data).hexdigest()


def read(name,root=HERE):
    return json.loads((root/(name+"-Codex.json")).read_bytes())


def git(*args):
    return subprocess.check_output(["git",*args],cwd=ROOT)


def shape(data):
    tree=ast.parse(data)
    sig=[(f.name,ast.dump(f.args)) for f in ast.walk(tree) if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef))]
    one,=[m for c in tree.body if isinstance(c,ast.ClassDef) and c.name=="Interview"
          for m in c.body if isinstance(m,ast.FunctionDef) and m.name=="note_reply"]
    body=digest(ast.dump(one).encode())
    one.body=[]
    return sig,[digest(ast.dump(tree).encode()),{"note_reply":body}]


def source(frozen):
    src=runpy.run_path(str(P/"sources-Codex.py"))
    original=src["control"]()
    raw=(F/("agent_v43.py" if frozen else "dist/agent.py")).read_bytes()
    if not frozen:assert raw==(F/"agent.py").read_bytes()
    assert len(raw)==898677 and digest(raw)==PIN
    pins=read("sources",P)
    step=original
    for k in ("a","ac",KEY):
        step=src["edit"](step,k[-1])
        assert digest(step.encode())==pins["trials"][k]["sha256"]
    assert step.encode()==raw
    before,a=shape(original)
    after,b=shape(raw)
    assert before==after and len(after)==1278 and a[0]==b[0] and a[1]!=b[1]
    assert [src["shape"](x) for x in (original,step)]==pins["scope"]
    return dict(control=pins["control42"],signatures=len(after),changed=["Interview.note_reply"],
                selected=pins["trials"][KEY])


def builder(report,scratch=False):
    expected=read("build",P)
    assert report["artifact"]==("scratch/acw.py" if scratch else "forks/fork_2/dist/agent.py")
    assert report["ok"] and report["compared"]>=expected["compared"]==52
    assert report["similarity_ok"] and max(report["similarity_worst_unpublished"].values())<=0.98
    for k in expected.keys()-{"artifact","similarity","compared","similarity_worst_unpublished"}:
        assert report[k]==expected[k],k
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==898677


def inventory(work):
    report=read("corpus")
    items=report["inputs"]
    assert report["comparisons"]==52 and report["control"]==REV and len(items)==56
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
    meta=json.loads((F/"agent_v43.json").read_bytes())
    gate=json.loads((F/"dist/gate-v43.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=898677,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==43 and meta["version_file"]=="forks/fork_2/agent_v43.py"
    assert meta["status"]=="not submitted" and not meta["paid_evaluations"] and not meta["submissions"]
    assert meta["gates"]["report"]=="forks/fork_2/dist/gate-v43.json"
    assert all(v==gate[k] for k,v in meta["gates"].items() if k!="report")
    for path in ("agent.py","dist/agent.py"):
        assert git("show",meta["build_commit"]+":forks/fork_2/"+path)==(F/"agent_v43.py").read_bytes()


def channel():
    rows=read("channel")["arms"]
    old,new=rows["u42"],rows[KEY]
    assert old["cases"]==new["cases"]==192 and old["authorized"]==new["authorized"]==48
    assert old["correct"]==80 and new["correct"]==144 and not new["changed_clean"]
    assert old["messages"]==new["messages"]==576 and old["calls"]==new["calls"]==1632
    assert old["requests"]==32 and new["requests"]==96
    assert old["verdicts"]==dict(approval_missing=112,correct_order=48,false_decline=32)
    assert new["verdicts"]==dict(approval_missing=48,correct_order=48,false_decline=96)
    assert new["faults"]==dict.fromkeys(("warehouse","data","inner failure"),16)
    assert Counter(k.split("/")[-1] for k in new["rows"])==dict.fromkeys(
        ("supplier","supplier role","nested vendor","nested supplier"),16)
    current={**old["rows"],**new["rows"]}
    assert len(current)==len(old["rows"])==192
    for k,v in current.items():
        prev=old["rows"][k]
        assert v["messages"]==3 and len(v["calls"])<=55 and prev["calls"][:-1]==v["calls"][:-1]
        assert all(r[2]==r[3] for r in v["states"][:-1])
        assert v["states"][-1][2]==v["authorized"] and v["states"][-1][3]==bool(v["cents"])
        if v["authorized"]:
            assert prev==v and v["receipt"]==v["states"][-1][1] and v["cents"]==v["states"][-1][-1]
        elif not v["correct"]:
            assert prev==v and v["cents"] and k.split("/")[-1] in new["faults"]
        else:
            assert v["calls"][-1]["name"]=="decline" and not v["receipt"] and v["cents"]==0
            assert v["models"]==["gate"] and v["cost"]==0.0004
            if k in new["rows"]:
                assert not prev["authorized"] and prev["cents"] and prev["calls"][-1]["name"]=="submit_purchase"
    return dict(cases=192,prior_correct=80,correct=144,valid_orders=48,blocked=64,
                remaining=new["faults"],messages=576,steps=1632,extra_mock_requests=64)


def evidence(work):
    files=git("ls-tree","-r",REV,"--","forks/fork_2/analysis/v43-plan").decode().splitlines()
    tracked={line.split("\t")[1]:line.split()[2] for line in files}
    actual=git("hash-object","--",*tracked).decode().splitlines()
    assert len(tracked)==43 and list(tracked.values())==actual
    reports={p.name.removesuffix("-Codex.json"):p for p in P.glob("*-Codex.json")}
    assert len(reports)==27
    if work:
        for name,path in reports.items():
            if name in ("build","audit"):continue
            assert (work/(name+".json")).read_bytes()==path.read_bytes(),name
        for n in ("development","corpus","gates","channel"):
            assert (work/(n+".json")).read_bytes()==(HERE/(n+"-Codex.json")).read_bytes(),n
        builder(json.loads((work/"build.json").read_bytes()),True)
    audit=runpy.run_path(str(P/"audit-Codex.py"))["audit"]()
    assert audit==read("audit",P) and not audit["submission"] and audit["digest"]==PIN
    report=read("development")
    builder(report)
    inventory(work)
    gates=read("gates")
    baseline=read("gates",HERE.parent/"v42-build")
    assert gates["sha256"]==PIN and gates["bytes"]==898677 and gates["room"]==1322
    assert gates["team"][0].startswith("artifact "+PIN+" ") and gates["team"][-1]=="worst 0"
    for k in baseline.keys()-{"sha256","bytes","room","team"}:assert baseline[k]==gates[k],k
    return dict(plan=REV,plan_audit=digest(reports["audit"].read_bytes()),reproduced=25,
                comparisons=report["compared"],current=gates["current_passed"],
                strict=audit["strict"],contacts=audit["contacts"],panels=audit["panels"],replays=audit["history"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--work",type=Path)
    parser.add_argument("--frozen",action="store_true")
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    data=dict(source=source(args.frozen),channel=channel(),evidence=evidence(args.work),submission=False)
    if args.frozen:snapshot()
    print(json.dumps(data,indent=1))
    if args.release:raise SystemExit("Residual unsafe paths. Submission blocked.")
