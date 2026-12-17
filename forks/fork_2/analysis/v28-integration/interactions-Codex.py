"""Replay all five sources on the same local stores, comparing entire results before summarizing."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import runpy, json, sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v28-authority"
load=lambda k:runpy.run_path(str(OLD/(k+"-Codex.py")))
read=lambda k:json.loads((OLD/(k+"-Codex.json")).read_bytes())["arms"]
U,L=load("interactions"),load("live-path")
J,digest=U["J"],U["digest"]
source=runpy.run_path(str(HERE/"source-Codex.py"))
roles=("base","lean","odank","compact","combined")


def check(job):
    path,paid,pin=job
    assert source["snapshot"](path.read_text())==pin
    name,result=U["evaluate"](job)
    agent=L["F"]["load"](str(path))
    live={}
    for key,query,answer,expected in L["examples"]():
        row=L["episode"](agent,query,answer)
        live[key]=dict(ok=row["paid"]==expected,**row)
    result["live"]=live
    return name,result


def compare(rows,base):
    assert rows.keys()==base.keys()
    good=lambda group:sum(r["ok"] for r in group.values())
    diff={k:r for k,r in rows.items() if r!=base[k]}
    increases={k:[a for a in ("steps","edits","contacts","cost","charged","attempts","model_calls","model_requests")
                  if a in r and r[a]>base[k][a]] for k,r in diff.items()}
    return dict(cases=len(rows),before=good(base),after=good(rows),changes=sorted(diff),
                changed_success=[k for k in diff if base[k]["ok"]],
                increases={k:v for k,v in increases.items() if v},
                digest=digest(rows))


def main(work,paid,pins):
    previous=read("interactions")
    stored=json.loads((OLD/"interactions-Codex.json").read_bytes())["traces"]
    episodes=read("live-path")
    for k in roles:
        assert pins[k]["sha256"]==(source["PINS"][k] if k in source["PINS"] else previous[k]["sha256"])
    with ProcessPoolExecutor(max_workers=3) as pool:
        results=dict(pool.map(check,[(work/(k+".py"),paid,pins[k]) for k in roles]))
    for left,right in (("base","lean"),("odank","compact"),("compact","combined")):
        for key,row in results[left].items():
            assert row==results[right][key],(left,right,key)
    for k in ("base","odank"):
        out=results[k]
        for kind in ("groups","prior"):
            assert out[kind].keys()==previous[k][kind].keys()
            for group,data in out[kind].items():
                assert digest(data)==previous[k][kind][group]["digest"],(k,kind,group)
        assert out["live"]==episodes[k]["rows"] and out["fixed"]==previous[k]["fixed"]
    base,final=results["base"],results["combined"]
    assert base["prior"]==final["prior"] and base["dispatch"]==final["dispatch"] and base["fixed"]==final["fixed"]
    groups={}
    contact_changes=[]
    for k,rows in final["groups"].items():
        a=base["groups"][k]
        info=J["summary"](rows,a)
        for name,change in info["delta"].items():
            if "contact_difference" in change["flags"]:
                # The earlier study already identified one disallowed question followed by checkout.
                assert (k,name)==("extra_initial","roles/ask/finish")
                prior=previous["base"]["groups"][k]["delta"][name]
                assert change["before"]==stored[prior["after"]] and change["after"]==stored[prior["before"]]
                assert "contact" in change["before"]["errors"] and change["after"]["correct"]
                assert change["after"]["calls"]==["end_without_buying"] and not change["after"]["messages"]
                contact_changes.append(dict(group=k,case=name,**change))
        groups[k]=dict(before=J["summary"](a,a)["counts"],after=info["counts"],digest=info["digest"],
                       changes={name:entry["flags"] for name,entry in info["delta"].items()})
    other={k:compare(final[k],base[k]) for k in ("threshold","full_loop","live")}
    for k,data in groups.items():
        bad={key:v for key,v in data["after"].items()
             if key in ("loss","changed_success") or key.startswith(("more_","new_"))}
        assert not any(bad.values()),(k,bad)
    assert len(contact_changes)==1
    for k,r in other.items():
        assert not r["changed_success"] and not r["increases"],(k,r)
    return dict(pins={k:pins[k]["sha256"] for k in roles},full_matches=[["base","lean"],["odank","compact","combined"]],
                full_digests={k:digest(v) for k,v in results.items()},groups=groups,
                prior={k:len(v) for k,v in base["prior"].items()},fixed=sorted(base["fixed"]),
                dispatch_equal=True,contact_changes=contact_changes,**other)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2]),json.loads(Path(sys.argv[3]).read_bytes())["trials"]),indent=2))
