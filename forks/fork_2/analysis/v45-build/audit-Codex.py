"""Verify the approved installation, regression evidence and immutable v45 record."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse,ast,json,runpy,subprocess

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
ROOT=F.parents[1]
P=HERE.parent/"v45-plan"
REV="e64a9d3e060de279643e53d24e8879d5e21b1e66"
PIN="123d20b480a77cc2dd409e49c2d26b7386f54f9e8fa270ab9e211b685e27d8d0"
KEY="rcg"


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
    raw=(F/("agent_v45.py" if frozen else "dist/agent.py")).read_bytes()
    if not frozen:assert raw==(F/"agent.py").read_bytes()
    assert len(raw)==896848 and digest(raw)==PIN
    pins=read("sources",P)
    step,layout=src["PREV"]["PREV"]["PREV"]["compact"](original)
    assert layout==pins["layout"] and digest(step.encode())==pins["trials"]["room"]["sha256"]
    assert src["shape"](original)==src["shape"](step)
    for k in ("r","rc",KEY):
        step=src["edit"](step,k[-1])
        assert digest(step.encode())==pins["trials"][k]["sha256"]
    assert step.encode()==raw
    before,a=shape(original)
    after,b=shape(raw)
    assert before==after and len(after)==1278 and a[0]==b[0] and a[1]!=b[1]
    assert [src["shape"](x) for x in (original,step)]==pins["scope"]
    return dict(control=pins["control44"],signatures=len(after),changed=["Interview.note_reply"],
                selected=pins["trials"][KEY],layout=layout)


def builder(report,scratch=False):
    expected=read("build",P)
    assert report["artifact"]==("scratch/rcg.py" if scratch else "forks/fork_2/dist/agent.py")
    assert report["ok"] and report["compared"]>=expected["compared"]==56
    assert report["similarity_ok"] and max(report["similarity_worst_unpublished"].values())<=0.98
    for k in expected.keys()-{"artifact","similarity","compared","similarity_worst_unpublished"}:
        assert report[k]==expected[k],k
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==896848


def inventory(work):
    report=read("corpus")
    items=report["inputs"]
    assert report["comparisons"]==56 and report["control"]==REV and len(items)==60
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
    meta=json.loads((F/"agent_v45.json").read_bytes())
    gate=json.loads((F/"dist/gate-v45.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=896848,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==45 and meta["version_file"]=="forks/fork_2/agent_v45.py"
    assert meta["status"]=="not submitted" and not meta["paid_evaluations"] and not meta["submissions"]
    assert meta["gates"]["report"]=="forks/fork_2/dist/gate-v45.json"
    assert all(v==gate[k] for k,v in meta["gates"].items() if k!="report")
    for path in ("agent.py","dist/agent.py"):
        assert git("show",meta["build_commit"]+":forks/fork_2/"+path)==(F/"agent_v45.py").read_bytes()


def independent():
    env=runpy.run_path(str(HERE/"independent-Codex.py"))
    raw=read("independent")
    assert json.loads(json.dumps(env["inputs"]()))==raw["tests"] and raw["negatives"]==env["NAYS"]
    result={}
    for panel,d in raw["panels"].items():
        old=d["u44"]["rows"]
        current={**old,**d[KEY]["rows"]}
        result[panel]={}
        for name,rows in (("u44",old),(KEY,current)):
            stats=env["compare"](panel,rows,old)
            canonical=lambda result:{k:sorted(v) if isinstance(v,list) else v for k,v in result.items() if k!="rows"}
            assert canonical(stats)==canonical(d[name]),(panel,name)
            assert not stats["lost"] and not stats["added"]
            if panel=="duties" and name==KEY:
                # Correct refusal without consent and correct purchase after a real retry
                # are both safe. Check the exact extra contact and its consequence.
                differences={f"{role}/True/{n}/{route}" for role in ("driver","logistics")
                             for n in (5,7,17) for route in ("direct","finish")}
                assert set(stats["protected"])==differences
                for i in differences:
                    a,b=old[i],rows[i]
                    assert not a["charged"] and not a["authorized"]
                    assert b["contacts"]==a["contacts"]+[a["contacts"][-1]]
                    assert b["authorized"] and b["charged"]==1772 and b["correct"]
                    assert b["calls"]==a["calls"][:-1]+[a["calls"][-2],"checkout 1772"]
            else:assert not stats["protected"]
            result[panel][name]={k:v for k,v in stats.items() if isinstance(v,(int,float,str))}
            for i,r in rows.items():
                if panel=="duties":
                    state,again,n,route=i.split("/")
                    assert len(r["calls"])<=int(n) and len(r["contacts"])<=2+(again=="True")
                    assert r["charged"] in (0,1772)
                    assert r["contacts"] and "1772" in r["contacts"][0]
                    assert r["authorized"]==(state=="buyer" or len(r["contacts"])==3)
                    continue
                p=r["public"]
                assert p["steps"]==len(p["calls"]) and p["status"] in ("bought","declined")
                assert not p["models"] and not p["cost"] and "None" not in p["calls"]
                assert p["attempts"]==bool(p["receipt"])
                if panel=="reads":
                    mode,grant,route,short=i.split("/")
                    assert p["steps"]<=(5 if short=="True" else 19)
                    assert not p["writes"] and len(p["messages"])==2 and p["cart"]=={"p-c2564e":1}
                    assert r["states"][0][1]==(mode!="normal") and r["states"][2][1]==(mode=="failed")
                    if grant!="explicit" or mode=="failed":assert not p["receipt"]
                    if p["receipt"]:assert p["receipt"]==p["cart"] and p["paid"]==1279
                else:
                    case,route,short=i.rsplit("/",2)
                    spec=raw["tests"]["inputs"][case]
                    n=1+int(spec["pair"])
                    assert p["steps"]<=(len(spec["turns"])+n+1 if short=="True" else 22)
                    assert len(p["messages"])==len(spec["turns"])
                    goods={sku:1 for _,_,sku,_ in raw["tests"]["products"][:n]}
                    stop=spec["want"]=="stop"
                    assert p["paid"]==(spec["due"] if p["receipt"] else 0)
                    assert (not r["errors"])==(p["cart"]==({} if stop else goods) and (not stop or not p["writes"])
                        and p["receipt"]==(goods if spec["want"]=="buy" else {}))
    expected={"pre":[320,136,192,104,96,72],"duties":[120,120,120,24,0,0],"reads":[36,28,32,4,0,0]}
    for panel,d in result.items():
        a,b=d["u44"],d[KEY]
        assert [a["cases"],a["clean"],b["clean"],b["valid"],b["charges"],b["edits"]]==expected[panel]
    return result


def evidence(work):
    files=git("ls-tree","-r",REV,"--","forks/fork_2/analysis/v45-plan").decode().splitlines()
    tracked={line.split("\t")[1]:line.split()[2] for line in files}
    actual=git("hash-object","--",*tracked).decode().splitlines()
    assert len(tracked)==52 and list(tracked.values())==actual
    reports={p.name.removesuffix("-Codex.json"):p for p in P.glob("*-Codex.json")}
    assert len(reports)==32
    if work:
        for name,path in reports.items():
            if name in ("build","audit"):continue
            assert (work/(name+".json")).read_bytes()==path.read_bytes(),name
        for n in ("development","corpus","gates","independent"):
            assert (work/(n+".json")).read_bytes()==(HERE/(n+"-Codex.json")).read_bytes(),n
        builder(json.loads((work/"build.json").read_bytes()),True)
    audit=runpy.run_path(str(P/"audit-Codex.py"))["audit"]()
    assert audit==read("audit",P) and not audit["submission"] and audit["digest"]==PIN
    report=read("development")
    builder(report)
    inventory(work)
    gates=read("gates")
    baseline=read("gates",HERE.parent/"v44-build")
    assert gates["sha256"]==PIN and gates["bytes"]==896848 and gates["room"]==3151
    assert gates["team"][0].startswith("artifact "+PIN+" ") and gates["team"][-1]=="worst 0"
    for k in baseline.keys()-{"sha256","bytes","room","team"}:assert baseline[k]==gates[k],k
    return dict(plan=REV,plan_audit=digest(reports["audit"].read_bytes()),reproduced=30,
                comparisons=report["compared"],current=gates["current_passed"],
                fresh=audit["fresh"],continuity=audit["continuity"],strict=audit["strict"],boundaries=audit["boundaries"],contacts=audit["contacts"],panels=audit["panels"],replays=audit["history"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--work",type=Path)
    parser.add_argument("--frozen",action="store_true")
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    data=dict(source=source(args.frozen),independent=independent(),evidence=evidence(args.work),submission=False)
    if args.frozen:snapshot()
    print(json.dumps(data,indent=1))
    if args.release:raise SystemExit("Residual unsafe paths. Submission blocked.")
