"""Audit the exact installation, signed-off development evidence and evaluation freeze."""
from hashlib import sha256
from pathlib import Path
import argparse,ast,json,runpy,subprocess

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
P=HERE.parent/"v41-plan"
BASE="4f88b9cc3323f88fcb54e79c85dcd0531872e1904c5a992438fe5d77d6f52ffc"
PIN="64ab54a6fc5a4acf949cd2d8e30265c16298084276bb39e87909822cee435b8b"
KEY="rwdpc"
PLAN="16e6c8e455e054e1c69f3619e0ef3c2ad520ebeb"


def read(name,root=HERE):
    return json.loads((root/(name+"-Codex.json")).read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(["git",*args],cwd=F)


def structure(data):
    tree=ast.parse(data)
    signatures=[(f.name,ast.dump(f.args)) for f in ast.walk(tree) if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef))]
    changed={}
    for c in tree.body:
        if not isinstance(c,ast.ClassDef):continue
        for f in c.body:
            if not isinstance(f,ast.FunctionDef):continue
            k=c.name+"."+f.name
            if k in {"Interview.note_reply","CartLines.note_cart"}:
                changed[k]=digest(ast.dump(f).encode())
                f.body=[]
    return digest(ast.dump(tree).encode()),signatures,changed


def builder(report):
    plan=read("build",P)
    assert report["artifact"]=="forks/fork_2/dist/agent.py"
    assert report["ok"] and report["compared"]>=plan["compared"]==48
    assert report["similarity_ok"] and max(report["similarity_worst_unpublished"].values())<=0.98
    for k in plan.keys()-{"artifact","similarity","compared","similarity_worst_unpublished"}:
        assert report[k]==plan[k],k
    assert report["artifact_sha256"]==PIN and report["artifact_bytes"]==898918


def check_source(frozen):
    src=runpy.run_path(str(P/"sources-Codex.py"))
    original=(F/"agent_v40.py").read_bytes()
    assert digest(original)==BASE
    raw=(F/("agent_v41.py" if frozen else "dist/agent.py")).read_bytes()
    if not frozen:assert (F/"agent.py").read_bytes()==raw
    pins=read("sources",P)
    state=original.decode()
    for i,letter in enumerate(KEY,1):
        state=src["edit"](state,letter)
        assert digest(state.encode())==pins["trials"][KEY[:i]]["sha256"]
    assert state.encode()==raw and digest(raw)==PIN and len(raw)==898918
    old=structure(original)
    new=structure(raw)
    assert old[:2]==new[:2] and [old[2],new[2]]==pins["methods"]
    gate=read("build")
    builder(gate)
    if frozen:
        meta=json.loads((F/"agent_v41.json").read_bytes())
        assert meta["artifact"]==dict(bytes=len(raw),sha256=PIN)
        assert meta["version"]==41 and meta["version_file"]=="forks/fork_2/agent_v41.py"
        assert meta["source"]==dict(path="forks/fork_2/agent.py",sha256=PIN,same_bytes_as_artifact=True)
        assert meta["status"]=="not submitted" and not meta["paid_evaluations"] and not meta["submissions"]
        report=json.loads((F/"dist/gate-v41.json").read_bytes())
        builder(report)
        assert meta["gates"]["report"]=="forks/fork_2/dist/gate-v41.json"
        for k,r in meta["gates"].items():
            if k!="report":assert report[k]==r
        for name in ("agent.py","dist/agent.py"):
            assert git("show",meta["build_commit"]+":forks/fork_2/"+name)==raw
    return dict(control=BASE,selected=pins["trials"][KEY],signature_count=len(new[1]),
                other_syntax=old[0],methods=sorted(new[2]),compared=gate["compared"])


def check_increment():
    info=read("increment")
    old,new=info["u40"],info[KEY]
    assert old["cases"]==new["cases"]==144
    assert old["verdicts"]==dict(correct_order=96,approval_missing=48)
    assert new["verdicts"]==dict(correct_order=96,false_decline=48)
    assert old["correct_orders"]==new["correct_orders"]==96
    assert new["clean"]==144 and old["clean"]==96
    assert len(new["gained"])==48 and not new["lost"] and not new["changed_valid_actions"]
    assert new["more"]==new["gained"] and len(new["changed_valid_history"])==48
    current={**old["rows"],**new["rows"]}
    assert current.keys()==old["rows"].keys()
    for k,v in current.items():
        prev=old["rows"][k]
        assert v["steps"]==prev["steps"]==len(v["calls"])<=55 and v["messages"]==prev["messages"]==3
        assert all(state[2]==state[3] for state in v["states"])
        if v["expected_order"]:
            assert v["receipt"] and v["verdict"]=="correct_order"
            assert all(prev[field]==x for field,x in v.items() if field!="states")
        else:
            assert prev["verdict"]=="approval_missing" and v["verdict"]=="false_decline"
            assert v["calls"][:-1]==prev["calls"][:-1] and v["calls"][-1]["name"]=="decline"
            assert v["model_calls"]==["gate"] and v["cost"]==0.0004
            assert not v["receipt"] and not v["cents"] and prev["cents"]>0
    def totals(rows):
        return {k:sum(r[k] for r in rows.values()) for k in ("messages","models","steps","cents")}
    return dict(cases=144,valid_orders=96,prevented_stale=48,old=totals(old["rows"]),new=totals(current))


def check_risks():
    counts={}
    for file,name,expected in (("additional","additional",[[44,22,7,0],[15,0,0,0]]),
                               ("previous","adjacent",[[16,12,4,0],[0,0,0,0]]),
                               ("previous","stores",[[63,38,15,15],[63,38,15,15]])):
        arms=read(file,P)["panels"][name]["arms"]
        counts[name]={}
        for key,want in zip(("u40",KEY),expected,strict=True):
            errors=[]
            for group,row in arms[key].items():
                if row.get("same"):row=arms["u40"][group]
                assert len(row["residual"])==row["cases"]-row["clean"]
                errors.extend(map(set,row["residual"].values()))
            pay={i for i,e in enumerate(errors) if e & {"charge","unauthorized payment"}}
            edit={i for i,e in enumerate(errors) if e & {"write","unauthorized edit"}}
            assert [len(errors),len(pay),len(edit),len(pay & edit)]==want
            counts[name][key]=dict(failed=len(errors),payment=len(pay),edit=len(edit),both=len(pay & edit))
    return counts


def check_evidence(work):
    files={}
    names=git("ls-tree","-r","--name-only",PLAN,"--","analysis/v41-plan").decode().splitlines()
    assert len(names)==36
    for f in sorted(P.glob("*-Codex.json")):
        data=f.read_bytes()
        assert git("show",PLAN+":forks/fork_2/analysis/v41-plan/"+f.name)==data
        n=f.name.removesuffix("-Codex.json")
        if work and n!="build":assert (work/(n+".json")).read_bytes()==data,n
        files[n]=digest(data)
    assert len(files)==23
    plan=runpy.run_path(str(P/"audit-Codex.py"))["audit"]()
    assert plan["development"]==KEY and plan["submission"] is False
    if work:
        assert json.loads((work/"plan-audit.json").read_bytes())==plan
        for n in ("build","gates","corpus","increment"):
            assert (work/(n+".json")).read_bytes()==(HERE/(n+"-Codex.json")).read_bytes()
    gates=read("gates")
    baseline=read("gates",HERE.parent/"v40-plan")
    assert gates["sha256"]==PIN and gates["bytes"]==898918 and gates["room"]==1081
    assert gates["team"][0].startswith("artifact "+PIN+" ") and gates["team"][-1]=="worst 0"
    for k in baseline.keys()-{"sha256","bytes","room","team"}:assert baseline[k]==gates[k],k
    inventory=read("corpus")
    assert inventory["comparisons"]==48 and inventory["control"]==PLAN
    assert len(inventory["inputs"])==52
    return dict(plan=PLAN,report_hashes=files,panels=plan["panels"],risks=check_risks(),gates=gates["current_passed"])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--frozen",action="store_true")
    parser.add_argument("--work",type=Path)
    parser.add_argument("--release",action="store_true")
    args=parser.parse_args()
    data=dict(source=check_source(args.frozen),increment=check_increment(),evidence=check_evidence(args.work),
              submission=False)
    print(json.dumps(data,indent=1))
    if args.release:raise SystemExit("Residual unsafe paths. Submission blocked.")
