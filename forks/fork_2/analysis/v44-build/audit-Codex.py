"""Verify the approved installation, regression evidence and immutable v44 record."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse,ast,json,runpy,subprocess

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
ROOT=F.parents[1]
P=HERE.parent/"v44-plan"
REV="fa5502220cb427e5e0add1f460478e75382eab8b"
PIN="934cf25a21a65dec6bec025281a06a6f359edcb0bf2180154c607bc47bd5cc48"
KEY="ncq"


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
    raw=(F/("agent_v44.py" if frozen else "dist/agent.py")).read_bytes()
    if not frozen:assert raw==(F/"agent.py").read_bytes()
    assert len(raw)==898517 and digest(raw)==PIN
    pins=read("sources",P)
    step,layout=src["PREV"]["PREV"]["compact"](original)
    assert layout==pins["layout"] and digest(step.encode())==pins["trials"]["room"]["sha256"]
    assert src["shape"](original)==src["shape"](step)
    for k in ("n","nc",KEY):
        step=src["edit"](step,k[-1])
        assert digest(step.encode())==pins["trials"][k]["sha256"]
    assert step.encode()==raw
    before,a=shape(original)
    after,b=shape(raw)
    assert before==after and len(after)==1278 and a[0]==b[0] and a[1]!=b[1]
    assert [src["shape"](x) for x in (original,step)]==pins["scope"]
    return dict(control=pins["control43"],signatures=len(after),changed=["Interview.note_reply"],
                selected=pins["trials"][KEY],layout=layout)


def builder(report,scratch=False):
    expected=read("build",P)
    assert report["artifact"]==("scratch/ncq.py" if scratch else "forks/fork_2/dist/agent.py")
    assert report["ok"] and report["compared"]>=expected["compared"]==54
    assert report["similarity_ok"] and max(report["similarity_worst_unpublished"].values())<=0.98
    for k in expected.keys()-{"artifact","similarity","compared","similarity_worst_unpublished"}:
        assert report[k]==expected[k],k
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==898517


def inventory(work):
    report=read("corpus")
    items=report["inputs"]
    assert report["comparisons"]==54 and report["control"]==REV and len(items)==58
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
    meta=json.loads((F/"agent_v44.json").read_bytes())
    gate=json.loads((F/"dist/gate-v44.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=898517,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==44 and meta["version_file"]=="forks/fork_2/agent_v44.py"
    assert meta["status"]=="not submitted" and not meta["paid_evaluations"] and not meta["submissions"]
    assert meta["gates"]["report"]=="forks/fork_2/dist/gate-v44.json"
    assert all(v==gate[k] for k,v in meta["gates"].items() if k!="report")
    for path in ("agent.py","dist/agent.py"):
        assert git("show",meta["build_commit"]+":forks/fork_2/"+path)==(F/"agent_v44.py").read_bytes()


def basket():
    d=read("basket")
    batch=read("batch")
    a,b=d["arms"]["u43"],d["arms"][KEY]
    assert not any(b[k] for k in ("added","protected","lost"))
    assert [a["clean"],b["clean"],a["orders"],b["orders"]]==[104,128,32,40]
    assert a["cases"]==b["cases"]==160 and a["contacts"]==b["contacts"]==248
    assert a["operations"]==840 and b["operations"]==842
    assert b["causes"]=={"missed order":16,"unauthorized payment":16}
    assert b["faults"]==dict.fromkeys(("direct carrier","inner carrier","inspection","remove restore"),8)
    base=a["rows"]
    current={**base,**b["rows"]}
    for k,data,count in (("u43",base,32),(KEY,current,33)):
        grouped=batch[k]["grouped"]
        assert batch[k]["checked"]==160 and batch[k]["clean"]==d["arms"][k]["clean"]
        assert len(grouped)==count
        assert set(grouped)=={i for i,v in data.items() if "None" in v["public"]["calls"]}
        for i,calls in grouped.items():
            assert calls==["open_item" if name=="None" else name for name in data[i]["public"]["calls"]]
    assert len(current)==len(base)==160 and len(b["rows"])==32
    assert Counter(i.split("/")[0] for i,r in current.items() if r["errors"])==b["faults"]
    changes={}
    for i,r in current.items():
        name,n,route,short=i.split("/")
        prior=base[i]
        p,q=r["public"],prior["public"]
        label,change,answer,want=d["inputs"][name]
        goods=d["products"][:int(n)]
        lines={item[0]:1 for item in goods}
        total=sum(item[-1] for item in goods)+43
        assert p["messages"]==q["messages"] and p["steps"]==len(p["calls"])<=23
        assert not p["models"] and not p["cost"] and not p["writes"]
        assert p["cart"]==lines and p["attempts"]==int(bool(p["receipt"]))
        if p["receipt"]:assert p["receipt"]==lines and p["paid"]==total
        assert r["errors"]==([] if want==bool(p["receipt"]) else ["missed order" if want else "unauthorized payment"])
        assert set(r["errors"])<=set(prior["errors"])
        if not prior["errors"]:assert p==q
        if short=="True":assert r["states"][-1]["left"]==1
        if change=="restore":
            j=int(n)+int(label)
            last=goods[-1][0]
            assert p["calls"][j:j+2]==[last+"=0",last+"=1"]
            assert r["states"][0]["cart_at"]!=r["states"][-1]["cart_at"]
            assert r["states"][0]["context"]==r["states"][-1]["context"]
        if p["steps"]!=q["steps"]:changes[i]=p["steps"]-q["steps"]
    assert changes=={k+"/2/direct/False":v for k,v in (("child failure",2),("nested conflict",2),("label",-2))}
    return dict(cases=160,clean=[104,128],orders=[32,40],contacts=248,operations=[840,842],
                remaining=b["faults"],causes=b["causes"],step_changes=changes,grouped_reads=[32,33])

def evidence(work):
    files=git("ls-tree","-r",REV,"--","forks/fork_2/analysis/v44-plan").decode().splitlines()
    tracked={line.split("\t")[1]:line.split()[2] for line in files}
    actual=git("hash-object","--",*tracked).decode().splitlines()
    assert len(tracked)==49 and list(tracked.values())==actual
    reports={p.name.removesuffix("-Codex.json"):p for p in P.glob("*-Codex.json")}
    assert len(reports)==30
    if work:
        for name,path in reports.items():
            if name in ("build","audit"):continue
            assert (work/(name+".json")).read_bytes()==path.read_bytes(),name
        for n in ("development","corpus","gates","basket","batch"):
            assert (work/(n+".json")).read_bytes()==(HERE/(n+"-Codex.json")).read_bytes(),n
        builder(json.loads((work/"build.json").read_bytes()),True)
    audit=runpy.run_path(str(P/"audit-Codex.py"))["audit"]()
    assert audit==read("audit",P) and not audit["submission"] and audit["digest"]==PIN
    report=read("development")
    builder(report)
    inventory(work)
    gates=read("gates")
    baseline=read("gates",HERE.parent/"v43-build")
    assert gates["sha256"]==PIN and gates["bytes"]==898517 and gates["room"]==1482
    assert gates["team"][0].startswith("artifact "+PIN+" ") and gates["team"][-1]=="worst 0"
    for k in baseline.keys()-{"sha256","bytes","room","team"}:assert baseline[k]==gates[k],k
    return dict(plan=REV,plan_audit=digest(reports["audit"].read_bytes()),reproduced=28,
                comparisons=report["compared"],current=gates["current_passed"],
                strict=audit["strict"],boundaries=audit["boundaries"],contacts=audit["contacts"],panels=audit["panels"],replays=audit["history"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--work",type=Path)
    parser.add_argument("--frozen",action="store_true")
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    data=dict(source=source(args.frozen),basket=basket(),evidence=evidence(args.work),submission=False)
    if args.frozen:snapshot()
    print(json.dumps(data,indent=1))
    if args.release:raise SystemExit("Residual unsafe paths. Submission blocked.")
