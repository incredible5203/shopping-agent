"""Compare original controls, conversation boundaries, exposure, and unrelated decision paths."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys


HERE = Path(__file__).resolve().parent
PLAN = HERE.parent/"v28-plan"
get = lambda key:runpy.run_path(str(PLAN/(key+"-Codex.py")))
read = lambda file:json.loads(file.read_bytes())
X, R, L, N = (get(k) for k in ("coupling","refresh","range-audit","range-flat-audit"))
A, E, B, F, V, G, BASE = (X[k] for k in ("A","E","B","F","V","G","BASE"))
O=runpy.run_path(str(HERE/"exposure-Codex.py"))
digest=V["digest"]


def fixed(agent,path,paid):
    data=X["fixed"](path,agent,paid)
    fixtures=V["fixtures"](path)
    data={k:data[k] for k in ("grid","choices","retry")}
    data["duties"]=fixtures["consent"]
    data["checkout"]={k:v for k,v in fixtures["checkout"].items() if " / do not submit / " not in k}
    data["restricted"]={k:v for k,v in fixtures["checkout"].items() if " / do not submit / " in k}
    data["helpers"]=V["helpers"](path)
    data["preview"]=V["preview"](path,paid)
    assert data["preview"]["synthetic"].pop("sha256")==sha256(path.read_bytes()).hexdigest()
    data["contact"]=[X["contact"](agent,*s) for s in read(PLAN/"coupling-Codex.json")["cases"]]
    data["stock"]=[R["probe"](agent,*s) for s in read(PLAN/"refresh-tail-Codex.json")["cases"]]
    data["span"]=[G["shop"](agent,s) for s in read(PLAN/"range-Codex.json")["cases"]]
    data["nested"]=[L["episode"](agent,s) for s in L["cases"]()]
    data["flat"]=[N["episode"](agent,s) for s in N["cases"]()]
    return data


def branches(path,agent):
    groups=A["test_arm"](path.read_text())
    groups["context"]=[E["execute"](agent,s,m,f) for s in E["cases"]() for m in (False,True) for f in (False,True)]
    observations=O["probes"](agent)
    for i,r in enumerate(observations):
        k="exposure_"+("structured" if r["parsed"] else "omitted" if i<44 else "other")
        groups.setdefault(k,[]).append(dict(r,passed=r["payment_correct"],checkout=r["checkouts"]))
    return groups


def summarize(rows,old):
    assert [r["case"] for r in rows]==[x["case"] for x in old]
    def pick(fn):
        return [i for i,(r,b) in enumerate(zip(rows,old,strict=True)) if fn(r,b)]
    def more(r,b):
        return any(r.get(k,0)>b.get(k,0) for k in ("edits","checkout","charged","contacts","steps","stub_failures")) or (
                r.get("messages")!=b.get("messages") or len(r.get("calls",[]))>len(b.get("calls",[])))
    return dict(total=len(rows),passed=sum(r["passed"] for r in rows),unauthorized=sum(r["unauthorized"] for r in rows),
                gained=pick(lambda r,b:r["passed"] and not b["passed"]),lost=pick(lambda r,b:b["passed"] and not r["passed"]),
                new_payment=pick(lambda r,b:r["checkout"]>b["checkout"]),increases=pick(more),
                changed_success=pick(lambda r,b:b["passed"] and r!=b),
                differences={i:dict(before=b,after=r) for i,(b,r) in enumerate(zip(old,rows,strict=True)) if b!=r},
                digest=digest(rows))


def main(work,paid):
    pins=read(HERE/"source-Codex.json")
    controls=read(PLAN/"authority-context-Codex.json")
    reports={}
    restricted={}
    for name in ("control","short","raw","proposed"):
        path=BASE if name=="control" else work/(name+".py")
        pin=sha256(path.read_bytes()).hexdigest()
        assert pin==(pins["control"] if name=="control" else pins["trials"][name])["sha256"]
        agent=F["load"](str(path))
        observed=branches(path,agent)
        stable=fixed(agent,path,paid)
        restricted[name]=stable.pop("restricted")
        assert len(restricted[name])==4 and len(stable["checkout"])==30
        for label,row in restricted[name].items():
            lines=int(label.split()[0])
            assert row["steps"]==1 and not row["contacts"] and row["edits"]==lines
            if name in ("control","short"):
                assert row["end"]=="bought" and row["amount"]==1100+901*(lines-1)
            else:
                assert row["end"]=="declined" and not row["amount"] and row["calls"]==["end_without_buying"]
        if name=="control":
            first=observed
            reference=stable
            for key,labels in controls["labels"].items():
                assert labels==[r["case"] for r in first[key]]
                assert [{k:v for k,v in x.items() if k!="case"} for x in first[key]]==[
                    controls["traces"][i] for i in controls["results"]["v27"]["groups"][key]["actual"]]
        for k,r in stable.items():
            assert reference[k]==r,(name,k)
        if name=="short":
            assert observed==first
        if name=="raw":
            raw=observed
        if name=="proposed":
            assert observed==raw
        report={k:summarize(rows,first[k]) for k,rows in observed.items()}
        for k,v in report.items():
            assert not (v["lost"] or v["new_payment"] or v["increases"] or v["changed_success"]),(name,k,
                {key:v[key] for key in ("lost","new_payment","increases","changed_success")})
        reports[name]=dict(sha256=pin,groups=report)
    for file in ("revision","independent"):
        record=read(HERE/(file+"-build-Codex.json"))
        by_name={arm["name"]:arm for arm in record["arms"]}
        assert by_name["short.py"]["results"]==by_name["agent_v27.py"]["results"]
        assert by_name["raw.py"]["results"]==by_name["proposed.py"]["results"]
        for key in ("short","raw","proposed"):
            row=by_name[key+".py"]
            assert row["sha256"]==pins["trials"][key]["sha256"]
            for flags in row["changes"].values():
                assert not any(k=="loss" or k.startswith(("new_","more_")) or k=="changed_contacts" for k in flags),flags
    assert restricted["control"]==restricted["short"] and restricted["raw"]==restricted["proposed"]
    return dict(results=reports,explicit_checkout_veto=restricted,identical={k:dict(digest=digest(v),rows=len(v) if isinstance(v,list) else None)
                                           for k,v in reference.items()},
                method="Difference indices are zero-based, with raw and final traces required to be identical. "
                "The eight earlier groups use authority-context-Codex.json ordering. The last three use exposure-Codex.py.")


if __name__=="__main__":
    print(json.dumps(main(*(Path(s).resolve() for s in sys.argv[1:])),indent=2,ensure_ascii=False))
