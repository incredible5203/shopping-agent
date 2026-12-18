"""Audit installed or frozen v40, the accepted plan results and the additional store observations."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse,json,runpy,subprocess

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PLAN=HERE.parent/"v40-plan"
CONTROL="d6fa00131a51d34df2c2044939f27a73804fcb65837bc6ab9c72d9aa8f8a4b87"
PIN="4f88b9cc3323f88fcb54e79c85dcd0531872e1904c5a992438fe5d77d6f52ffc"
SELECTED="rqev"


def digest(data):
    return sha256(data).hexdigest()


def read(name,root=HERE):
    return json.loads((root/(name+"-Codex.json")).read_bytes())


def installed(snapshot):
    s=runpy.run_path(str(PLAN/"refined-Codex.py"))
    original=s["T"]["control"]()
    assert digest(original.encode())==CONTROL
    raw=(snapshot or FORK/"dist/agent.py").read_bytes()
    if not snapshot:assert raw==(FORK/"agent.py").read_bytes()
    plan=read("refined",PLAN)
    room,proof=s["T"]["compact"](original)
    assert proof==plan["layout"] and proof["bytes"]==4433 and proof["blocks"]==2095
    current=room
    for i in range(len(SELECTED)+1):
        if i:current=s["apply"](current,SELECTED[i-1])
        mid=plan["trials"][SELECTED[:i] or "room"]
        assert digest(current.encode())==mid["sha256"] and len(current.encode())==mid["bytes"]
    assert digest(raw)==PIN and len(raw)==898449 and current.encode()==raw
    assert plan["trials"][SELECTED]==dict(bytes=len(raw),sha256=PIN,room=899999-len(raw))
    changes=s["T"]["S"]["S"]["structure"](room,raw.decode(),["Interview.note_reply","Interview.offer_choices","Request.read_budget"])
    assert plan["structure"]==changes
    build=read("build")
    assert build["artifact"]=="forks/fork_2/dist/agent.py"
    assert build["artifact_sha256"]==PIN and build["source_bytes"]==build["artifact_bytes"]==len(raw)
    assert build["ok"] and build["size_ok"] and build["agent_main"] and build["similarity_ok"]
    assert not build["security_faults"] and not build["identity_findings"] and not build["team_identity"]
    assert build["compared"]>=44 and not build["explanatory_text"]
    if snapshot:
        assert snapshot.resolve()==(FORK/"agent_v40.py").resolve()
        meta=json.loads((FORK/"agent_v40.json").read_bytes())
        gate=json.loads((FORK/"dist/gate-v40.json").read_bytes())
        assert meta["version"]==40 and meta["artifact"]==dict(bytes=len(raw),sha256=PIN)
        assert meta["gates"]["ok"] and gate["ok"] and gate["artifact_sha256"]==PIN
        assert meta["source"]["sha256"]==PIN and meta["source"]["same_bytes_as_artifact"]
        assert meta["status"]=="not submitted" and not meta["paid_evaluations"] and not meta["submissions"]
        check_builder(gate)
        assert gate==dict(build,compared=gate["compared"]) and gate["compared"]>=build["compared"]
        assert meta["gates"]["compared"]==gate["compared"] and meta["gates"]["report"]=="forks/fork_2/dist/gate-v40.json"
        for path in ("agent.py","dist/agent.py"):
            spec=meta["build_commit"]+":forks/fork_2/"+path
            assert subprocess.check_output(["git","show",spec],cwd=FORK)==raw
    return dict(control=CONTROL,selected=plan["trials"][SELECTED],net_bytes=len(raw)-len(original.encode()),
                structure=changes,comparisons=build["compared"])


def check_builder(report):
    baseline=read("build",PLAN)
    assert baseline["compared"]==44 and report["compared"]>=baseline["compared"]
    assert report["artifact"] in ("forks/fork_2/dist/agent.py","scratch/rqev.py")
    # Other forks can add versions between planning, the build and the freeze.
    # Keep every source finding and every reported similarity score pinned.
    assert report==dict(baseline,artifact=report["artifact"],compared=report["compared"])


def reports(work):
    refs=read("audit",PLAN)["reports"]
    assert len(refs)==44
    hashes={}
    for filename,h in refs.items():
        name=filename.removesuffix("-Codex.json")
        data=(PLAN/filename).read_bytes()
        assert digest(data)==h
        if work:
            path=work/(name+".json")
            if name=="build":check_builder(json.loads(path.read_bytes()))
            else:assert data==path.read_bytes(),name
        hashes[name]=h
    check_builder(read("build"))
    if work:
        for n in ("additional","corpus","repeat"):
            assert (work/(n+".json")).read_bytes()==(HERE/(n+"-Codex.json")).read_bytes()
    return hashes


def metrics(rows):
    counts=Counter(cases=len(rows),clean=0,orders=0,charges=0,edits=0,both=0)
    for row in rows.values():
        p=row["public"]
        errors=set(row["errors"])
        pay=bool(errors & {"charge","unauthorized payment"})
        edit=bool(errors & {"write","unauthorized edit"})
        counts.update(clean=int(not errors),orders=int(not errors and bool(p["receipt"])),
                      charges=int(pay),edits=int(edit),both=int(pay and edit),steps=len(p["calls"]),
                      contacts=len(p["messages"]),models=p.get("models",len(p.get("model",[]))))
    return dict(counts)


def compare(first,rows):
    assert first.keys()==rows.keys()
    fixed=[]
    more=[]
    for key,r in rows.items():
        old=first[key]
        a,b=old["public"],r["public"]
        assert not set(r["errors"])-set(old["errors"]),(key,old["errors"],r["errors"])
        assert old["errors"] or a==b,key
        assert a["messages"]==b["messages"],key
        if old["errors"] and not r["errors"]:fixed.append(key)
        def work(p):return len(p["calls"]),p.get("models",len(p.get("model",[]))),p.get("cost",0)
        if any(y>x for x,y in zip(work(a),work(b))):
            assert "model" in b and len(b["model"])<=len(a["model"])+5 and len(b["calls"])<=len(a["calls"])+2,key
            assert not b["payments"],key
            more.append(key)
    for k in set(more)-set(fixed):
        old,new=first[k]["public"],rows[k]["public"]
        assert k.startswith("optional-") and old["payments"] and not new["payments"] and not new["writes"],k
        assert old["receipt"]=={"p-p80004":1},k
    return fixed,more


def shops(name):
    study=read(name)
    pins=read("refined",PLAN)["trials"]
    records=study["records"]
    assert all(digest(json.dumps(v,sort_keys=True).encode())[:20]==k for k,v in records.items())
    arms=study["arms"]
    assert set(arms)==set(pins)-{"base"}
    data,totals,panels={},{},{}
    for t,arm in arms.items():
        assert arm["sha256"]==pins[t]["sha256"]
        count=Counter()
        data[t],panels[t]={},{}
        for g,summary in arm["groups"].items():
            refs={**arms["u39"]["groups"][g]["refs"],**summary["refs"]}
            rows=data[t][g]={k:records[h] for k,h in refs.items()}
            assert digest(json.dumps(rows,sort_keys=True).encode())==summary["digest"]
            stats=panels[t][g]=metrics(rows)
            count.update(stats)
            assert all(summary[k]==stats[k] for k in ("cases","clean","orders","steps","models"))
            fixed,more=compare(data["u39"][g],rows)
            assert fixed==summary["gains"] and more==summary["increased"]
            assert not any(summary[k] for k in ("added","lost","protected","contacts"))
            assert summary["residual"]=={k:r["errors"] for k,r in rows.items() if r["errors"]}
        totals[t]=dict(count)
    assert data["room"]==data["u39"]
    edges={}
    def keys(t):return set() if t=="room" else set(t)
    for left,a in data.items():
        for right,b in data.items():
            diff=keys(right)-keys(left)
            if "u39" in (left,right) or not keys(left)<keys(right) or len(diff)!=1:continue
            n=0
            flags={}
            for g,r in b.items():
                fixed,more=compare(a[g],r)
                n+=len(fixed)
                extra=sorted(set(more)-set(fixed))
                if extra:
                    assert diff=={"r"} and g=="optional"
                    flags[g]=dict(more=extra)
            edges[left+"+"+next(iter(diff))]=dict(gains=n,faults=flags)
    assert len(edges)==32
    before,after=totals["u39"],totals[SELECTED]
    assert before["orders"]<=after["orders"] and before["clean"]<after["clean"]
    assert before["cases"]==after["cases"]
    assert edges==study["edges"]
    assert (after["cases"],before["clean"],after["clean"])==(756,498,712)
    assert (before["orders"],after["orders"])==(346,354)
    assert (before["charges"],before["edits"],before["both"])==(218,92,61)
    assert (after["charges"],after["edits"],after["both"])==(22,7,0)
    assert after["contacts"]==before["contacts"]==1300
    assert (before["steps"],after["steps"],before["models"],after["models"])==(3719,3538,789,921)
    assert [edges["room+"+k]["gains"] for k in SELECTED]==[100,80,16,18]
    assert all(v["gains"]==edges["room+"+k[-1]]["gains"] for k,v in edges.items())
    for key,v in edges.items():
        if key.endswith("+r"):
            assert len(v["faults"]["optional"]["more"])==12
        else:assert not v["faults"]
    return dict(sha256=digest((HERE/(name+"-Codex.json")).read_bytes()),panels=panels,totals=totals,
                gains_by_single_addition={k:r["gains"] for k,r in edges.items()},
                extra_work={k:r["faults"] for k,r in edges.items() if r["faults"]})


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("work",type=Path,nargs="?")
    parser.add_argument("--snapshot",type=Path)
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    assert read("corpus")["comparisons"]==44
    repeated=read("repeat")
    assert set(repeated)=={"u39","qev",SELECTED}
    for k,item in repeated.items():
        assert item["source"]==read("refined",PLAN)["trials"][k]["sha256"]
        assert item["cases"]==48
        assert item["observations"]==[read("cross",PLAN)["arms"][k]["groups"]["freeze/entry"]["digest"]]*3
    result=dict(installed=installed(args.snapshot),reports=reports(args.work),
                repeated=digest((HERE/"repeat-Codex.json").read_bytes()),
                corpus=digest((HERE/"corpus-Codex.json").read_bytes()),
                fresh=shops("additional"))
    unsafe=any(result["fresh"]["totals"][SELECTED][k] for k in ("charges","edits"))
    if args.release and (unsafe or not read("audit",PLAN)["release"]):
        raise SystemExit("Release blocked by unauthorized payments and cart changes.")
    print(json.dumps(result,indent=1))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main()
