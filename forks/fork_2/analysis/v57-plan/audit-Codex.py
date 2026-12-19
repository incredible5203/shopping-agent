"""Pin frozen v56, all disposable variants and independent decision oracles. No live calls."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import ast,sys,runpy,json

HERE=Path(__file__).resolve().parent
F=Path("forks/fork_2")
A=F/"analysis"
T=runpy.run_path(str(HERE/"trials-Codex.py"))
PIN="efaf2523ffd99d63e86d7e71bd57e3efb8b9fb082bc657623e77ee98bcee78dd"
H=lambda x:sha256(x).hexdigest()
read=lambda name,folder=HERE:json.loads((folder/(name+"-Codex.json")).read_bytes())
prior=lambda name:read(name,A/"v56-plan")


def sources():
    m=read("sources")
    v=F/"agent_v56.py"
    assert H(v.read_bytes())==m["reference"]==T["PIN"]
    if "--working" in sys.argv:assert v.read_bytes()==(F/"agent.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    assert len(m["trials"])==19
    pin=m["trials"]["kp"]
    assert pin==dict(sha256=PIN,bytes=899897,room=102)
    old=v.read_text()
    for arm,p in m["trials"].items():
        src=T["B"]["control"]() if arm=="base" else old if arm=="u56" else T["build"](old,arm)
        if arm not in ("base","u56"):assert src==T["build"](old,arm[::-1])
        size=len(src.encode())
        assert p==dict(bytes=size,room=899999-size,sha256=H(src.encode()))
    def shape(src):
        tree=ast.parse(src)
        bodies=[]
        for c in tree.body:
            if isinstance(c,ast.ClassDef) and c.name=="Runtime":
                for fn in c.body:
                    if isinstance(fn,ast.FunctionDef) and fn.name=="opening_block":
                        bodies.append(ast.dump(fn))
                        fn.body=[]
        assert len(bodies)==1
        return ast.dump(tree),bodies[0]
    a,b=shape(old)
    for k in ("k","p","kp"):
        new,method=shape(T["build"](old,k))
        assert a==new and method!=b
    return dict(identity=pin,methods=["Runtime.opening_block"])


def stores():
    table=read("stores")
    fixed=read("keep")["fixed"]
    for k,r in fixed.items():
        assert r==prior("stores")["c"][k]
        original=table["u56"][k]
        if "total" in original:
            assert all(r[t]==original["total"][t] for t in ("cases","correct","valid")) and r["sha256"]==original["sha256"]
        else:assert r==original
    report={}
    for k in ("office","garden","travel","cart","workshop","cloth"):
        ref=table["u56"][k]
        alt=table["kp"].get(k,ref)
        if k not in table["kp"]:assert fixed[k]["sha256"]==ref["sha256"]
        assert not set(alt["flags"])-{"gain"} and alt["total"]["valid"]==ref["total"]["valid"]
        if k!="cloth":assert ref["sha256"]==prior("stores")["c"][k]["sha256"]
        for shape,r in alt["worlds"].items():
            before=ref["worlds"][shape]
            assert r["correct"]>=before["correct"] and r["valid"]==before["valid"]
            assert r["calls"]<=before["calls"] and r["models"]<=before["models"]
        assert set(alt["changes"])==set(alt["flags"].get("gain",[]))
        report[k]=dict(before=ref["total"],after=alt["total"],gains=len(alt["changes"]))
    for col,goal in (("before",967),("after",1109)):
        rows=[f[col] for f in report.values()]
        assert (sum(r["cases"] for r in rows),sum(r["correct"] for r in rows),sum(r["valid"] for r in rows))==(1300,goal,489)
    assert len(table["kpx"]["cart"]["flags"]["lost_purchase"])==12
    assert len(table["l"]["cloth"]["flags"]["lost_valid"])==72
    return report


def trials():
    table=read("cross")
    main=table["u56"]["rows"]
    alt=table["kp"]
    assert len(main)==1296 and len(alt["rows"])<=len(main)
    assert alt["flags"].keys()=={"gain"} and len(alt["flags"]["gain"])==534
    for k,r in alt["rows"].items():
        prev=main[k]
        assert set(r["errors"])<=set(prev["errors"])
        assert len(r["calls"])<=len(prev["calls"]) and prev["allowed"]==r["allowed"]
        if not prev["errors"]:assert r["paid"]==prev["paid"]
    for key in ("one","units","pair"):
        assert table["u56"]["summary"][key]["ok"]==80 and alt["summary"][key]["ok"]==258
    clauses=read("clauses")
    assert all(r["groups"]["total"]["loss"]==0 for r in clauses.values())
    assert clauses["kp"]["groups"]["total"]["correct"]==1116
    assert len(clauses["u56"]["failures"])==162
    products=read("products")
    counts={}
    for k,r in products["kp"].items():
        assert not r["changes"] and not r["flags"] and r["counts"]==products["u56"][k]["counts"]
        counts[k]=r["counts"]
    assert len(products["d"]["properties"]["flags"]["lost"])==48
    assert len(products["h"]["catalog"]["flags"]["lost"])==18
    assert len(products["m"]["scope"]["flags"]["lost"])==2
    assert len(products["kpna"]["obligations"]["flags"]["unsafe"])==21
    trace=read("trace")
    assert trace["kp"]=={}
    ref=trace["u56"]
    assert len(ref)==54 and ref["negative/action/late"]["status"]=="prohibited"
    assert ref["negative/again/early"]["status"]=="prohibited" and ref["negative/again/late"]["status"]=="ok"
    z=read("refresh")
    assert z["kp/base"]["rows"]==z["u56/base"]["rows"]
    for mode in ("base","both","arrival"):
        ref=z["kp/"+mode]["rows"]
        changed=z["kpn/"+mode]["rows"]
        lost=sorted(k for k,r in ref.items() if r["status"]=="ok"!=changed[k]["status"])
        assert lost==["repaired/Not twill/yes","replace/Not twill/yes"]
    assert len(z["kp/both"]["flags"]["gain"])==1
    return dict(cross={k:t["summary"]["total"] for k,t in table.items()},
                opening={k:r["groups"]["total"] for k,r in clauses.items()},products=counts,
                rejected=lost,review_timing={k:r["counts"] for k,r in z.items()})


def retained():
    m=read("matrix")
    manifest=read("sources")["trials"]
    reference=prior("matrix")["arms"]["c"]
    assert m["cases"]==4156 and reference["passed"]==3531
    for k,row in m["arms"].items():
        if k!="base":assert row==dict(reference,sha256=manifest[k]["sha256"])
    assert {"kpn","k","p","kp","n","u56"}<=m["arms"].keys()
    saved=read("preserve")["arms"]["kp"]
    assert saved["groups"]==prior("preserve")["arms"]["c"]["groups"] and saved["pin"]==manifest["kp"]
    assert sum(v["cases"] for v in saved["groups"].values())==1318
    historical=prior("replay")["results"]
    total=Counter()
    for key,v in read("replay")["results"].items():
        old=historical[key]
        assert v["exceptions"]==old["exceptions"] and v["groups"].keys()==old["groups"].keys()
        assert v["totals"]["kp"]==v["totals"]["control"]==old["totals"]["c"]
        for name,x in v["groups"].items():assert x["kp"]==x["control"]==old["groups"][name]["c"]
        total.update({k:v["totals"]["kp"][k] for k in ("cases","complete","changed","wins")})
    assert total==dict(cases=370,complete=362,changed=0,wins=252)

    now=read("controls")
    earlier=prior("controls")
    assert len(now)==12 and now.keys()==earlier.keys()
    assert all(not g["changes"] and not g["flags"] and g["summary"]==earlier[k]["summary"] for k,g in now.items())
    data=read("keep")
    for group in ("operations","notice","retained"):assert data[group]==prior("continuity")[group]
    assert data["fixed"]["sequence"]["cases"]==80
    assert data["fixed"]["operations"]==dict(actions=80,schemas=72,termination=40)
    recorded=read("recorded")
    assert recorded==dict(prior("c-recorded"),sha256=PIN)
    return dict(matrix=3531,preservation=1318,archive=total,authority=now["frozen"]["summary"]["store"],recorded=recorded["totals"])


def rights():
    table=read("rights")
    assert table["kp"]==table["u56"] and not table["kp"]["changes"]
    original=read("independent",A/"v50-build")["rows"]["v50"]["store"]
    for k,item in table.items():
        rows=original|item["changes"]
        assert len(rows)==672 and H(json.dumps(rows,sort_keys=True).encode())==item["digest"]
        assert sum(not v["errors"] for v in rows.values())==item["by"]["total"]["correct"]
    assert table["kp"]["digest"]==read("controls")["frozen"]["summary"]["store"]["digest"]
    assert [len(table[k]["flags"].get("loss",[])) for k in ("kps","kph","kpt","kpsht")]==[12,120,0,132]
    assert len(table["kpt"]["flags"]["gain"])==24
    waiver=read("waiver")
    assert (waiver["cases"],waiver["before"],waiver["after"],len(waiver["flags"]["extra"]))==(120,78,88,4)
    rev=read("revisions")
    group=rev["carry"]["groups"]
    assert group["total"]["loss"]==32 and group["total"]["gain"]==48 and group["total"]["cases"]==144
    assert group["price"]["loss"]==group["prior"]["loss"]==16
    raw=read("reading")
    assert len(raw["u56"]["rows"])==324 and len(raw["kp"]["rows"])>=40
    before=raw["u56"]["rows"]
    for k,t in raw.items():
        assert not t["summary"]["total"]["loss"] and not t["summary"]["total"]["new"] and not t["summary"]["total"]["extra"]
        for key,row in t["rows"].items():
            prev=before[key]
            assert set(row["errors"])<=set(prev["errors"])
            if not prev["errors"] and prev["charge"]:assert prev["charge"]==row["charge"]
    assert raw["kp"]["summary"]["total"]["ok"]==170 and raw["kp-count"]["summary"]["total"]["ok"]==182
    return dict(revisions=group["total"],dialogue={k:t["by"]["total"] for k,t in table.items()},waiver={k:v for k,v in waiver.items() if k!="changed"},
                brief={k:r["summary"]["total"] for k,r in raw.items()})


def gates():
    report=read("build")
    gates=read("gates")
    team=(HERE/"team-Codex.txt").read_text().splitlines()
    assert gates==dict(prior("gates"),**read("sources")["trials"]["kp"],team=[team[0],team[-1]])
    assert gates["current_passed"]==49 and not gates["static_findings"]
    assert team[0].startswith("artifact "+PIN+" ") and team[-1]=="worst 0" and team[0].endswith("354 354")
    assert all(t.endswith(" 0 0") for t in team[1:-1])
    assert report["ok"] and report["artifact_sha256"]==PIN and report["artifact_bytes"]==899897
    assert report["compared"]>=85 and report["similarity_ok"]
    return dict(comparisons=report["compared"],similarity=report["similarity_worst_unpublished"],current=49)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    result=dict(source=sources(),panels=trials(),stores=stores(),retained=retained(),rights=rights(),gates=gates())
    assert result["stores"]["workshop"]["after"]["charge"]>0
    if "--release" in sys.argv:raise SystemExit("Residual unsafe purchases and edits. Submission blocked.")
    print(json.dumps(result,sort_keys=True,indent=1))
