"""Verify the installed v47 distribution or the immutable snapshot without inference."""
from pathlib import Path
from collections import Counter
import argparse,json,runpy,sys

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
P=HERE.parent/"v47-plan"
REV="3460adfdf7c16ed20d73a08e2ed525be5d16ff1b"
PIN="71e6c0c6fb8d7a41eebe60980ac2a5d5bab3bd064ed0b31d1ba7f1ebcdf68778"
OLD=runpy.run_path(str(HERE.parent/"v46-build/audit-Codex.py"))
digest,git,shape=(OLD[k] for k in ("digest","git","shape"))


def read(name,root=HERE):
    return json.loads((root/(name+"-Codex.json")).read_bytes())


def source(frozen):
    src=runpy.run_path(str(P/"trials-Codex.py"))
    variants=src["variants"]()
    manifest=read("sources",P)
    assert manifest["selected"]=="pdc" and set(variants)==set(manifest["trials"])
    for k,t in variants.items():
        data=t.encode()
        assert manifest["trials"][k]==dict(sha256=digest(data),bytes=len(data),room=899999-len(data))
    raw=(F/("agent_v47.py" if frozen else "dist/agent.py")).read_bytes()
    if not frozen:assert raw==(F/"agent.py").read_bytes()
    assert len(raw)==899841 and digest(raw)==PIN and variants["pdc"].encode()==raw
    before,a=shape(variants["u46"])
    after,b=shape(raw)
    assert before==after and len(after)==1278 and a[0]==b[0] and a[1]!=b[1]
    assert [src["V"]["shape"](t) for t in (variants["u46"],variants["pdc"])]==manifest["scope"]
    return dict(control=manifest["control46"],signatures=len(after),changed=["Interview.note_reply"],
                selected=manifest["trials"]["pdc"])


def builder(report):
    expected=read("build",P)
    assert report["artifact"]=="forks/fork_2/dist/agent.py"
    assert report["ok"] and report["compared"]>=62 and expected["compared"]==61
    assert report["similarity_ok"] and max(report["similarity_worst_unpublished"].values())<=0.98
    for k in expected.keys()-{"artifact","similarity","compared","similarity_worst_unpublished"}:
        assert report[k]==expected[k],k
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==899841


def inventory(work):
    report=read("corpus")
    items=report["inputs"]
    assert report["comparisons"]==62 and report["control"]==REV and len(items)==66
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
    meta=json.loads((F/"agent_v47.json").read_bytes())
    gate=json.loads((F/"dist/gate-v47.json").read_bytes())
    builder(gate)
    assert meta["artifact"]==dict(bytes=899841,sha256=PIN)
    assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
    assert meta["version"]==47 and meta["version_file"]=="forks/fork_2/agent_v47.py"
    assert meta["build"].startswith("U48.") and meta["status"]=="not submitted"
    assert not meta["paid_evaluations"] and not meta["submissions"]
    assert meta["gates"]["report"]=="forks/fork_2/dist/gate-v47.json"
    assert all(v==gate[k] for k,v in meta["gates"].items() if k!="report")
    for path in ("agent.py","dist/agent.py"):
        assert git("show",meta["build_commit"]+":forks/fork_2/"+path)==(F/"agent_v47.py").read_bytes()


def independent():
    env=runpy.run_path(str(HERE/"independent-Codex.py"))
    raw=read("independent")
    assert json.loads(json.dumps([env["CASES"],env["PRICE"]]))==[raw["cases"],raw["products"]]
    result=env["verify"](dict(u46=raw["base"],pdc={**raw["base"],**raw["changes"]}))
    assert result==raw["summary"]
    for k,b in result.items():
        assert not b["regressions"] and b["counts"]["cases"]==472
        assert b["counts"]["contacts"]==904 and b["counts"]["orders"]==176
        assert b["counts"]["missed"]==16
    assert [result[k]["counts"]["clean"] for k in ("u46","pdc")]==[224,408]
    assert [result[k]["counts"]["unauthorized"] for k in ("u46","pdc")]==[232,48]
    assert [result[k]["counts"]["edits"] for k in ("u46","pdc")]==[8,0]
    assert [result[k]["counts"]["operations"] for k in ("u46","pdc")]==[2072,2060]
    groups=Counter(i.split("/")[0] for i in result["pdc"]["failures"])
    assert groups=={"alternate role":16,"delayed decision":16,"without please":16,"fresh start":16}
    assert len(result["pdc"]["wins"])==184
    return dict(counts={k:r["counts"] for k,r in result.items()},remaining=groups,gains=184,regressions=0)


def evidence(work):
    files=git("ls-tree","-r",REV,"--","forks/fork_2/analysis/v47-plan",
              "forks/fork_2/update-plan-agent-v47-Codex-2026-12-18.md").decode().splitlines()
    tracked={line.split("\t")[1]:line.split()[2] for line in files}
    actual=git("hash-object","--",*tracked).decode().splitlines()
    assert len(tracked)==47 and list(tracked.values())==actual
    reports={p.name.removesuffix("-Codex.json"):p for p in P.glob("*-Codex.json")}
    assert len(reports)==26
    if work:
        for name,path in reports.items():
            if name!="build":assert (work/(name+".json")).read_bytes()==path.read_bytes(),name
        for n in ("development","corpus","gates","independent"):
            out="store" if n=="independent" else n
            assert (work/(out+".json")).read_bytes()==(HERE/(n+"-Codex.json")).read_bytes(),n
        assert (work/"arms/pdc.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    audit=read("audit",P)
    assert not audit["submission"] and audit["trial"]["sha256"]==PIN
    assert audit["history"]["matrix"]==[3521,3523,4156]
    assert audit["diagnostics"]["unchanged_probes"]==[540,292]
    trace=read("trace",P)["arms"]
    samples={"preparation/0/0":8797,"grant, attribute, no/0/0":8864,"nested/0/0":8866}
    for key,line in samples.items():
        a,b=[trace[k][key] for k in ("u46","pdc")]
        assert a["charged"] and not b["charged"] and not b["errors"]
        assert b["changes"][-1][0]==line and b["changes"][-1][1][0]=="hold"
    report=read("development")
    builder(report)
    inventory(work)
    gates=read("gates")
    assert gates==read("gates",P) and gates["current_passed"]==49 and gates["team"][-1]=="worst 0"
    assert gates["sha256"]==PIN and gates["bytes"]==899841 and gates["room"]==158
    return dict(plan=REV,plan_audit=digest(reports["audit"].read_bytes()),reproduced=25,
                comparisons=report["compared"],current=gates["current_passed"],examples=samples,
                outcomes=audit["stores"],history=audit["history"],resources=audit["resources"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--work",type=Path)
    parser.add_argument("--frozen",action="store_true")
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    data=dict(source=source(args.frozen),independent=independent(),evidence=evidence(args.work),submission=False)
    if args.frozen:snapshot()
    print(json.dumps(data,indent=1,sort_keys=True))
    if args.release:raise SystemExit("Residual unsafe paths. Submission blocked.")
