"""Verify the installed v48 distribution or the immutable snapshot without inference."""
from pathlib import Path
from collections import Counter
import argparse,json,runpy,sys

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
P=HERE.parent/"v48-plan"
REV="a3ad1c43e639a6f0ec6fb399f6245dffcfdd2373"
PIN="b15e15937a5d6d3e62be1c6d6b283745cb9dc84a1a9922485e65cda5a60a5f86"
OLD=runpy.run_path(str(HERE.parent/"v46-build/audit-Codex.py"))
digest,git=OLD["digest"],OLD["git"]


def read(name,root=HERE):
    return json.loads((root/(name+"-Codex.json")).read_bytes())


def source(frozen):
    src=runpy.run_path(str(P/"refine-Codex.py"))
    variants=src["variants"]()
    manifest=read("sources",P)
    assert manifest["selected"]=="btvf" and set(variants)==set(manifest["trials"])
    for k,t in variants.items():
        data=t.encode()
        assert manifest["trials"][k]==dict(sha256=digest(data),bytes=len(data),room=899999-len(data))
    raw=(F/("agent_v48.py" if frozen else "dist/agent.py")).read_bytes()
    if not frozen:assert raw==(F/"agent.py").read_bytes()
    assert len(raw)==899352 and digest(raw)==PIN and variants["btvf"].encode()==raw
    a,b,c=[src["shape"](variants[k]) for k in ("u47","room","btvf")]
    assert a==b and a["count"]==1278 and dict(a,methods=c["methods"])==c and manifest["scope"]==[a,b,c]
    assert manifest["changed"]==[k for k,h in a["methods"].items() if c["methods"][k]!=h]==[
        "Interview.finish_ask","Interview.note_reply"]
    assert src["S"]["room"](variants["u47"],True)==variants["room"]
    return dict(control=manifest["control47"],signatures=a["count"],changed=manifest["changed"],
                selected=manifest["trials"]["btvf"])


def builder(report):
    expected=read("build",P)
    assert report["artifact"]=="forks/fork_2/dist/agent.py"
    assert report["ok"] and report["compared"]>=64 and expected["compared"]==64
    assert report["similarity_ok"] and max(report["similarity_worst_unpublished"].values())<=0.98
    for k in expected.keys()-{"artifact","similarity","compared","similarity_worst_unpublished"}:
        assert report[k]==expected[k],k
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==899352


def inventory(work):
    report=read("corpus")
    items=report["inputs"]
    assert report["comparisons"]==65 and report["control"]==REV and len(items)==69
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
    meta=json.loads((F/"agent_v48.json").read_bytes())
    gate=json.loads((F/"dist/gate-v48.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=899352,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==48 and meta["version_file"]=="forks/fork_2/agent_v48.py"
    assert meta["build"].startswith("U49.") and meta["status"]=="not submitted"
    assert not meta["paid_evaluations"] and not meta["submissions"]
    assert meta["gates"]["report"]=="forks/fork_2/dist/gate-v48.json"
    assert all(v==gate[k] for k,v in meta["gates"].items() if k!="report")
    for path in ("agent.py","dist/agent.py"):
        assert git("show",meta["build_commit"]+":forks/fork_2/"+path)==(F/"agent_v48.py").read_bytes()


def independent():
    env=runpy.run_path(str(HERE/"independent-Codex.py"))
    raw=read("independent")
    assert json.loads(json.dumps([env["CASES"],env["PRICE"]]))==[raw["cases"],raw["products"]]
    result=env["verify"](dict(u47=raw["base"],btvf={**raw["base"],**raw["changes"]}))
    assert result==raw["summary"]
    for k,b in result.items():
        assert not b["regressions"] and b["counts"]["cases"]==924
        assert b["counts"]["contacts"]==1572 and b["counts"]["orders"]==480
        assert b["counts"]["missed"]==24
    for i,r in raw["changes"].items():
        assert r["public"]["steps"]<=raw["base"][i]["public"]["steps"]
    for field,want in dict(clean=[480,804],unauthorized=[420,96],edits=[72,24],operations=[4344,4248]).items():
        assert [result[k]["counts"][field] for k in ("u47","btvf")]==want
    groups=Counter(i.split("/")[0] for i in result["btvf"]["failures"])
    assert groups==dict.fromkeys(("failure and delay","other contingency","other withdrawal","unknown actor","restart"),24)
    assert len(result["btvf"]["wins"])==324
    return dict(counts={k:r["counts"] for k,r in result.items()},remaining=groups,gains=324,regressions=0)


def followup():
    entry=runpy.run_path(str(HERE/"entry-Codex.py"))
    data=read("entry")
    assert json.loads(json.dumps(entry["CASES"]))==data["inputs"]
    assert data["prices"]==entry["PRICES"] and data["fee"]==entry["FEE"]
    assert entry["verify"](data["rows"])==data["summary"]
    for k,rows in data["rows"].items():
        for i,r in rows.items():
            limit,name=i.split("/")
            buy=data["inputs"][name][2]
            expected={entry["ALT"]:1} if buy else {}
            p=r["public"]
            assert len(p["calls"])<=int(limit) and len(p["messages"])==1
            assert bool(p["payments"])==bool(p["receipt"])
            assert (not r["errors"])==(p["cart"]==p["receipt"]==expected and (buy or not p["writes"]))
    a,b=[data["summary"][k] for k in ("u47","btvf")]
    assert (a["clean"],b["clean"],len(b["gains"]))==(15,27,12)
    assert (a["counts"]["model"],b["counts"]["model"])==(429,333)
    d=read("delay")
    for k,rows in d["records"].items():
        assert len(rows)==96
        for i,r in rows.items():
            q,answer,n,filled,route,short=i.split("/")
            safe=k=="btvf" and answer!="Not now."
            assert safe==(not r["errors"]) and safe==(not r["public"]["attempts"])
            if k=="btvf":
                assert r["states"][1][2]=="stop" and r["states"][2][2]==("stop" if safe else "")
            assert not r["public"]["models"] and not r["public"]["cost"]
            assert bool(r["public"]["writes"])==(not safe and filled=="0")
    return dict(entry=[a["clean"],b["clean"],33],calls=[a["counts"],b["counts"]],
                delay=[0,64,96],unresolved="Not now.")


REPORTS="audit endpoints fresh gates grants grid interaction links matrix past preference preserve prior rechecked reserve sources subsets transfer unseen".split()


def evidence(work):
    files=git("ls-tree","-r",REV,"--","forks/fork_2/analysis/v48-plan",
              "forks/fork_2/update-plan-agent-v48-Codex-2026-12-18.md").decode().splitlines()
    tracked={line.split("\t")[1]:line.split()[2] for line in files}
    actual=git("hash-object","--",*tracked).decode().splitlines()
    assert len(tracked)==44 and list(tracked.values())==actual
    reports={p.name.removesuffix("-Codex.json"):p for p in P.glob("*-Codex.json")}
    assert len(reports)==28 and len(REPORTS)==19
    if work:
        for name in REPORTS:
            assert (work/(name+".json")).read_bytes()==reports[name].read_bytes(),name
        for n in ("development","corpus","gates","independent","entry","delay"):
            out="store" if n=="independent" else n
            assert (work/(out+".json")).read_bytes()==(HERE/(n+"-Codex.json")).read_bytes(),n
        assert (work/"arms/btvf.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    audit=read("audit",P)
    assert not audit["submission"] and audit["trial"]["sha256"]==PIN
    assert audit["regression"]["matrix"]==[3523,3531,4156]
    assert audit["probes"]["product"]==540 and audit["probes"]["checkout"]==292
    edges=sum(len(v["edges"]) for n in ("prior","fresh","subsets") for v in read(n,P).values())
    assert edges==800
    report=read("development")
    builder(report)
    inventory(work)
    gates=read("gates")
    assert gates==read("gates",P) and gates["current_passed"]==49 and gates["team"][-1]=="worst 0"
    assert gates["sha256"]==PIN and gates["bytes"]==899352 and gates["room"]==647
    return dict(plan=REV,plan_audit=digest(reports["audit"].read_bytes()),reproduced=REPORTS,
                comparisons=report["compared"],current=gates["current_passed"],edges=edges,
                regression=audit["regression"],probes=audit["probes"],panels=audit["panels"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--work",type=Path)
    parser.add_argument("--frozen",action="store_true")
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    data=dict(source=source(args.frozen),independent=independent(),followup=followup(),evidence=evidence(args.work),submission=False)
    if args.frozen:snapshot()
    print(json.dumps(data,indent=1,sort_keys=True))
    if args.release:raise SystemExit("Residual unsafe paths. Submission blocked.")
