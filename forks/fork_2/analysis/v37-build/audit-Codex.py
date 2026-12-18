"""Audit the v37 distribution, frozen control, trial reports and new store outcomes."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse,json,runpy

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PLAN=HERE.parent/"v36-residual"
CONTROL="7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2"
PIN="5712d5125cf766a238f999954f699a75b87fe45d6af5124be80db79d11ce7922"
SUITES="""gates preserve authority matrix interaction joint past grid reserve paired endpoints
subsets choice history stock probe holdout pairs banner relay entries extra build""".split()
digest=lambda data:sha256(data).hexdigest()


def read(name,root=HERE):
    return json.loads((root/(name+"-Codex.json")).read_bytes())


def installed(snapshot):
    before=(FORK/"agent_v36.py").read_bytes()
    assert digest(before)==CONTROL
    assert json.loads((FORK/"agent_v36.json").read_bytes())["artifact"]==dict(bytes=len(before),sha256=CONTROL)
    if snapshot:
        raw=snapshot.read_bytes()
    else:
        raw=(FORK/"dist/agent.py").read_bytes()
        assert raw==(FORK/"agent.py").read_bytes()
    assert digest(raw)==PIN and len(raw)==898940
    f=runpy.run_path(str(PLAN/"final-Codex.py"))
    layout,proof=f["A"]["compact"](before.decode(),3)
    assert f["apply"](layout,"absc").encode()==raw
    pins=read("final",PLAN)
    assert pins["layout"]==proof and pins["structure"]==f["diff"](before.decode(),raw.decode())
    assert pins["trials"]["absc"]==dict(bytes=len(raw),sha256=PIN,room=899999-len(raw))
    build=read("build")
    assert build==dict(read("final-build",PLAN),artifact="forks/fork_2/dist/agent.py")
    assert build["artifact_sha256"]==PIN and build["source_bytes"]==build["artifact_bytes"]==len(raw)
    assert build["ok"] and build["size_ok"] and build["agent_main"] and build["similarity_ok"]
    assert build["compared"]==38 and not build["security_faults"] and not build["identity_findings"]
    return dict(control=CONTROL,working=pins["trials"]["absc"],layout=proof,
                structure=pins["structure"],net_bytes=len(raw)-len(before),comparisons=build["compared"])


def reports(work):
    refs=read("audit",PLAN)["reports"]
    hashes={}
    for name in ["final"]+["final-"+k for k in SUITES]:
        path=PLAN/(name+"-Codex.json")
        data=path.read_bytes()
        if work:assert data==(work/(name+".json")).read_bytes(),name
        hashes[name]=digest(data)
        assert hashes[name]==refs[path.name],name
    assert len(hashes)==24
    return hashes


def shops():
    study=read("stores")
    arms=study["arms"]
    pins=read("final",PLAN)["trials"]
    assert set(arms)==(set(pins)-{"base","qrsec","absc"})|{"agent_v36","installed"}
    def hash_for(name):
        return pins[{"agent_v36":"qrsec","installed":"absc"}.get(name,name)]["sha256"]
    baseline=arms["agent_v36"]["groups"]
    records=study["records"]
    assert all(digest(json.dumps(v,sort_keys=True).encode())[:20]==k for k,v in records.items())
    data={}
    for tag,a in arms.items():
        assert a["sha256"]==hash_for(tag)
        data[tag]={}
        for g,summary in a["groups"].items():
            refs={**baseline[g]["records"],**summary["records"]}
            data[tag][g]={k:records[h] for k,h in refs.items()}
    assert data["room"]==data["agent_v36"]
    totals={}
    comparison={}
    for tag,groups in data.items():
        count=Counter()
        comparison[tag]={}
        for g,rows in groups.items():
            first=data["agent_v36"][g]
            assert rows.keys()==first.keys()
            d=arms[tag]["groups"][g]
            fixed=[]
            stats=Counter(cases=len(rows))
            for k,row in rows.items():
                previous=first[k]
                p,q=row["public"],previous["public"]
                reasons=set(row["errors"])
                assert reasons<=set(previous["errors"]),(tag,g,k,reasons)
                assert previous["errors"] or p==q,(tag,g,k)
                assert p["messages"]==q["messages"]
                if not reasons and previous["errors"]:fixed.append(k)
                pay=bool(reasons & {"charge","unauthorized payment"})
                edit=bool(reasons & {"write","unauthorized edit"})
                stats.update(dict(clean=int(not reasons),orders=int(bool(p["receipt"]) and not reasons),
                                  payments=int(pay),edits=int(edit),overlap=int(pay and edit),
                                  steps=len(p["calls"]),models=p.get("models",len(p.get("model",[])))))
                if g=="last":
                    spec=study["plans"][k.rsplit("/",1)[0]]
                    assert p["steps"]==len(spec["order"])+len(spec["dialogue"])+bool(spec["delta"])+1
            assert all(d[k]==stats[k] for k in ("cases","clean","orders","models","steps"))
            assert d["fixed"]==fixed and not any(d[k] for k in ("new","lost","protected","contact_changes"))
            assert set(d["increased"])<=set(fixed) and (g=="public" or not d["increased"])
            count.update(stats)
            comparison[tag][g]=dict(stats)
        totals[tag]=dict(count)
    def changes(k):
        return set({"room":"","installed":"absc"}.get(k,k))
    edges={}
    for left,old in data.items():
        if left=="agent_v36":continue
        for right,new in data.items():
            if right=="agent_v36":continue
            a,b=changes(left),changes(right)
            if not (a<b and len(b-a)==1):continue
            gains=0
            for g,rows in new.items():
                for k,r in rows.items():
                    prior=old[g][k]
                    assert not set(r["errors"])-set(prior["errors"]),(left,right,g,k)
                    assert prior["errors"] or r["public"]==prior["public"],(left,right,g,k)
                    gains+=bool(prior["errors"]) and not r["errors"]
            edges[left+"+"+next(iter(b-a))]=gains
    assert len(edges)==32
    assert totals["agent_v36"]["clean"]==342 and totals["installed"]["clean"]==564
    assert totals["installed"]["cases"]==598 and totals["installed"]["orders"]==totals["agent_v36"]["orders"]==255
    assert totals["installed"]["payments"]==30 and totals["installed"]["edits"]==9
    return dict(digest=digest((HERE/"stores-Codex.json").read_bytes()),totals=totals,panels=comparison,
                gains_by_single_addition=edges)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("work",type=Path,nargs="?")
    parser.add_argument("--snapshot",type=Path,help="Verify an archived copy of the exact selected bytes")
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    result=dict(installed=installed(args.snapshot),reports=reports(args.work),fresh=shops())
    t=result["fresh"]["totals"]["installed"]
    if args.release and (t["payments"] or t["edits"] or not read("audit",PLAN)["release"]):
        raise SystemExit("Release blocked by unauthorized payments and cart changes.")
    print(json.dumps(result,indent=1))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main()
