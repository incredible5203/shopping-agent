"""Verify the approved installation, regression evidence and immutable v46 record."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse,ast,json,runpy,subprocess

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
ROOT=F.parents[1]
P=HERE.parent/"v46-plan"
REV="3b97689356cd315cb45ce0220598b0fd880969d4"
PIN="18d9bbd3689c70cf96653a2b62494e87f8b4ba25a0b13527fcf1b3bf8762843b"
KEY="jkh"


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
    src=runpy.run_path(str(P/"finalists-Codex.py"))
    variants=src["variants"]()
    original=variants["u45"]
    pins=read("finalists",P)
    for k,t in variants.items():
        data=t.encode()
        assert pins["trials"][k]==dict(sha256=digest(data),bytes=len(data),room=899999-len(data))
    raw=(F/("agent_v46.py" if frozen else "dist/agent.py")).read_bytes()
    if not frozen:assert raw==(F/"agent.py").read_bytes()
    assert len(raw)==899525 and digest(raw)==PIN and variants[KEY].encode()==raw
    before,a=shape(original)
    after,b=shape(raw)
    assert before==after and len(after)==1278 and a[0]==b[0] and a[1]!=b[1]
    assert [src["S"]["shape"](x) for x in (original,variants[KEY])]==pins["scope"]
    return dict(control=pins["control45"],signatures=len(after),changed=["Interview.note_reply"],
                selected=pins["trials"][KEY])


def builder(report,scratch=False):
    expected=read("build",P)
    assert report["artifact"]==("scratch/jkh.py" if scratch else "forks/fork_2/dist/agent.py")
    assert report["ok"] and report["compared"]>=expected["compared"]==58
    assert report["similarity_ok"] and max(report["similarity_worst_unpublished"].values())<=0.98
    for k in expected.keys()-{"artifact","similarity","compared","similarity_worst_unpublished"}:
        assert report[k]==expected[k],k
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==899525


def inventory(work):
    report=read("corpus")
    items=report["inputs"]
    assert report["comparisons"]==58 and report["control"]==REV and len(items)==62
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
    meta=json.loads((F/"agent_v46.json").read_bytes())
    gate=json.loads((F/"dist/gate-v46.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=899525,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==46 and meta["version_file"]=="forks/fork_2/agent_v46.py"
    assert meta["status"]=="not submitted" and not meta["paid_evaluations"] and not meta["submissions"]
    assert meta["gates"]["report"]=="forks/fork_2/dist/gate-v46.json"
    assert all(v==gate[k] for k,v in meta["gates"].items() if k!="report")
    for path in ("agent.py","dist/agent.py"):
        assert git("show",meta["build_commit"]+":forks/fork_2/"+path)==(F/"agent_v46.py").read_bytes()


def independent():
    env=runpy.run_path(str(HERE/"independent-Codex.py"))
    raw=read("independent")
    assert json.loads(json.dumps([env["CASES"],env["PRICE"]]))==[raw["cases"],raw["products"]]
    result={}
    base=raw["arms"]["u45"]["rows"]
    for k,entry in raw["arms"].items():
        rows={**base,**entry["rows"]}
        canonical=lambda a:{key:sorted(v) if isinstance(v,list) else v for key,v in a.items() if key!="rows"}
        stats=env["I"]["compare"]("store",rows,base)
        assert canonical(stats)==canonical(entry)
        assert not stats["lost"] and not stats["protected"] and not stats["added"]
        groups=Counter()
        for i,r in rows.items():
            name,count,filled,route,short=i.split("/")
            count=int(count)
            rule,want,*turns=raw["cases"][name]
            assert not (filled=="1" and rule==env["LOCK"])
            p=r["public"]
            qty={sku:1 for sku,*_ in raw["products"][:count]}
            cart=qty if filled=="1" or want!="stop" else {}
            receipt=qty if want=="buy" else {}
            due=sum(g[-1] for g in raw["products"][:count])+26+count*7
            assert p["steps"]==len(p["calls"])<=(len(turns)+count+1 if short=="1" else 25)
            assert p["attempts"]==bool(p["receipt"]) and p["status"]==("bought" if p["receipt"] else "declined")
            assert len(p["messages"])==len(turns) and not p["models"] and not p["cost"]
            assert p["paid"]==(due if p["receipt"] else 0)
            assert (not r["errors"])==(p["cart"]==cart and p["receipt"]==receipt and
                       (not p["writes"] or filled=="0" and want!="stop"))
            old=base[i]["public"]
            assert len(p["writes"])<=len(old["writes"]) and p["messages"]==old["messages"]
            assert not p["receipt"] or p["receipt"]==old["receipt"]
            if r["errors"]:groups[name]+=1
        result[k]=dict({n:stats[n] for n in ("cases","clean","charges","edits","valid","operations","contacts","digest")},
                       remaining=dict(groups),gained=len(stats["wins"]))
    assert result[KEY]["remaining"]=={"size only":16,"mixed after grant":16,"older grant":16}
    assert [result[k]["clean"] for k in ("u45",KEY)]==[208,320]
    assert all(r["cases"]==368 and r["valid"]==160 and r["contacts"]==576 for r in result.values())
    assert result[KEY]["edits"]==0 and result[KEY]["charges"]==48
    return result


def evidence(work):
    files=git("ls-tree","-r",REV,"--","forks/fork_2/analysis/v46-plan").decode().splitlines()
    tracked={line.split("\t")[1]:line.split()[2] for line in files}
    actual=git("hash-object","--",*tracked).decode().splitlines()
    assert len(tracked)==57 and list(tracked.values())==actual
    reports={p.name.removesuffix("-Codex.json"):p for p in P.glob("*-Codex.json")}
    assert len(reports)==34
    if work:
        for name,path in reports.items():
            if name in ("build","audit"):continue
            out={"sources":"study/sources","finalists":"sources"}.get(name,name)
            assert (work/(out+".json")).read_bytes()==path.read_bytes(),name
        for n in ("development","corpus","gates","independent"):
            out="store" if n=="independent" else n
            assert (work/(out+".json")).read_bytes()==(HERE/(n+"-Codex.json")).read_bytes(),n
        assert (work/"arms/jkh.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    audit=runpy.run_path(str(P/"audit-Codex.py"))["main"]()
    assert audit==read("audit",P) and not audit["submission"] and audit["candidate"]==PIN
    report=read("development")
    builder(report)
    inventory(work)
    gates=read("gates")
    baseline=read("gates",HERE.parent/"v45-build")
    assert gates["sha256"]==PIN and gates["bytes"]==899525 and gates["room"]==474
    assert gates["team"][0].startswith("artifact "+PIN+" ") and gates["team"][-1]=="worst 0"
    for k in baseline.keys()-{"sha256","bytes","room","team"}:assert baseline[k]==gates[k],k
    return dict(plan=REV,plan_audit=digest(reports["audit"].read_bytes()),reproduced=32,
                comparisons=report["compared"],current=gates["current_passed"],
                outcomes=audit["subsets"],preservation=audit["preservation"],panels=audit["panels"],replays=audit["history"])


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
