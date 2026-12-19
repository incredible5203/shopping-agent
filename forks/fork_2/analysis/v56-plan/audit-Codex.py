"""Audit trial identity, stage dependent votes, paired decisions and regressions. Offline only."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import ast,copy,json,runpy,sys
HERE=Path(__file__).resolve().parent
F=Path("forks/fork_2")
A=F/"analysis"
T=runpy.run_path(str(HERE/"trials-Codex.py"))
PIN="178b98e5dbb8b12b7feda5f7b3458332bb3622cc57f0d6a7cbca479ea2d129c3"
H=lambda x:sha256(x).hexdigest()
read=lambda name,folder=HERE:json.loads((folder/(name+"-Codex.json")).read_bytes())
prior=lambda name:read(name,A/"v55-plan")


def sources():
    m=read("sources")
    v=F/"agent_v55.py"
    assert H(v.read_bytes())==m["reference"]==T["PIN"]
    if "--working" in sys.argv:assert v.read_bytes()==(F/"agent.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    assert m["selected"]=="c" and len(m["trials"])==12
    pin=m["trials"]["c"]
    assert pin==dict(sha256=PIN,bytes=899798,room=201)
    old=v.read_text()
    for arm,p in m["trials"].items():
        src=T["T"]["B"]["control"]() if arm=="base" else old if arm=="u55" else T["build"](old,arm)
        if arm not in ("base","u55"):assert src==T["build"](old,arm[::-1])
        size=len(src.encode())
        assert p==dict(bytes=size,room=899999-size,sha256=H(src.encode()))
    def shape(src):
        tree=ast.parse(src)
        bodies={}
        for node in tree.body:
            if isinstance(node,ast.ClassDef):
                for f in node.body:
                    if not isinstance(f,ast.FunctionDef):continue
                    key=node.name+"."+f.name
                    if key in ("CatalogRows._state","CatalogRows.absorb","CartCheck.review_requirement"):
                        bodies[key]=ast.dump(f)
                        f.body=[]
        return ast.dump(tree),bodies
    a,old_bodies=shape(old)
    b,new_bodies=shape(T["build"](old,"c"))
    assert a==b and len(old_bodies)==3 and all(new_bodies[k]!=s for k,s in old_bodies.items())
    return dict(identity=pin,methods=sorted(new_bodies))


def outcome(rows):
    return Counter(row["status"] for row in rows.values())


def paired():
    studies=read("decisions")
    totals={}
    for section,prior_rows in studies["u55"].items():
        before=prior_rows["changes"]
        change=studies["c"][section]
        after=before|change["changes"]
        assert before.keys()==after.keys()
        assert outcome(before)==prior_rows["counts"] and outcome(after)==change["counts"]
        evidence_only=0
        for k,r in change["changes"].items():
            if before[k]["status"]==r["status"]:
                assert before[k]["proof"]=="proof_required" and r==dict(before[k],proof="confirmed")
                evidence_only+=1
                continue
            assert before[k]["status"]=="prohibited" and r["status"]=="ok"
            assert len(r["calls"])<=len(before[k]["calls"])
        totals[section]=dict(before=outcome(before),after=outcome(after),changed=len(change["changes"])-evidence_only,evidence_only=evidence_only)
    assert totals["facts"]["changed"]==16 and totals["revisions"]["changed"]==1
    assert totals["facts"]["evidence_only"]==4
    assert len(studies["b"]["facts"]["flags"]["lost"])==95
    assert len(studies["f"]["facts"]["flags"]["lost"])==36
    assert studies["n"]["revisions"]["flags"]["lost"]==["variant"]
    assert len(studies["l"]["price"]["flags"]["unsafe"])==11
    for name in ("mixed","transfer"):
        table=read(name)
        old=table["u55"]["rows"]
        changes=table["c"]["rows"]
        assert changes.keys()<=old.keys()
        earlier_stop=0
        for k,row in changes.items():
            if old[k]["status"]==row["status"]:
                assert row["status"]=="ok" and not row["paid"]
                assert row==dict(old[k],blocked="the current cart check found a problem")
                earlier_stop+=1
                continue
            assert old[k]["status"]=="prohibited" and row["status"]=="ok" and len(row["calls"])<=len(old[k]["calls"])
        totals[name]=dict(before=outcome(old),after=outcome(old|changes),changed=len(changes)-earlier_stop,earlier_stop=earlier_stop)
        assert totals[name]["after"]==table["c"]["counts"]
    assert totals["mixed"]["earlier_stop"]==12
    assert totals["mixed"]["changed"]==6 and totals["transfer"]["changed"]==32
    x=read("mixed")
    assert len(x["u55"]["rows"])==432
    assert [len(x[k]["flags"]["unsafe"]) for k in ("p","cp","q","cq")]==[27,21,45,39]
    fix=read("fallback")["result"]
    assert len(fix["flags"]["gain"])==len(fix["flags"]["unsafe"])==6
    assert all("/omitted/" in k for k in fix["flags"]["unsafe"])
    return totals


def interpretation():
    archived=read("recorded")
    assert archived["sha256"]==T["PIN"] and read("c-recorded")==dict(archived,sha256=PIN)
    r=archived["totals"]
    assert (r["cases"],r["wins"],r["requests"],r["actions"])==(74,51,1392,2569)
    assert r["roles"]=={"right/right":495} and r["renamed"]=={"right/right":46}
    assert r["votes"]=={"no/False":12,"no/None":5,"yes/False":4,"yes/True":88}
    events=[(e,row) for row in archived["episodes"] for e in row["reviews"] if e["linked"]]
    linked=Counter(("proof" if e["facts"] else "no_conflict")+"/"+row["label"] for e,row in events)
    assert len(events)==52 and linked["proof/correct"]==5 and linked["no_conflict/correct"]==37
    brief=read("brief")
    assert brief["u55"]["totals"]==brief["c"]["totals"] and not brief["c"]["rows"]
    assert len(brief["u55"]["rows"])==216
    align=read("align")
    assert len(align["changes"])==align["totals"]["qty"]["gain"]==12
    assert all(not x["loss"] and not x["extra"] for x in align["totals"].values())
    assert sum(bool(x["head"] and x["head"]!=[x["quantity"]]) for x in align["controls"])==5
    assert all(not x["strict"] or x["strict"]==[x["quantity"]] for x in align["controls"])
    return dict(archived=r,linked=linked,reading=brief["c"]["totals"],repair=align["totals"]["qty"])


def retained():
    m=read("matrix")
    manifest=read("sources")["trials"]
    reference=prior("matrix")["arms"]["ustnr"]
    assert m["cases"]==4156 and reference["passed"]==3531
    for k,row in m["arms"].items():
        if k!="base":assert row==dict(reference,sha256=manifest[k]["sha256"])
    assert {"c","p","cp","q","cq","u55"}<=m["arms"].keys()
    saved=read("preserve")["arms"]["c"]
    assert saved["groups"]==prior("preserve")["arms"]["ustnr"]["groups"] and saved["pin"]==manifest["c"]
    assert sum(v["cases"] for v in saved["groups"].values())==1318
    historical=prior("replay")["results"]
    total=Counter()
    for key,v in read("replay")["results"].items():
        old=historical[key]
        assert v["exceptions"]==old["exceptions"] and v["groups"].keys()==old["groups"].keys()
        assert v["totals"]["c"]==v["totals"]["control"]==old["totals"]["ustnr"]
        for name,x in v["groups"].items():assert x["c"]==x["control"]==old["groups"][name]["ustnr"]
        total.update({k:v["totals"]["c"][k] for k in ("cases","complete","changed","wins")})
    assert total==dict(cases=370,complete=362,changed=0,wins=252)
    prev=prior("controls")
    now=read("controls")
    assert now.keys()==prev.keys() and len(now)==12
    shifted=0
    for name,group in now.items():
        assert group["summary"].keys()==prev[name]["summary"].keys()
        for label,row in group["summary"].items():
            if row==prev[name]["summary"][label]:
                assert label not in group["changes"]
                continue
            assert (name,label)==("previous","trace")
            for pair in group["changes"][label].values():
                old=copy.deepcopy(pair["before"])
                for line in old["raw"]["changes"]:line[0]+=2
                assert old==pair["after"]
                shifted+=1
    assert shifted==96
    stores=read("stores")
    assert stores["u55"]==stores["c"]
    assert sum(stores["c"][k]["cases"] for k in ("office","garden","travel","cart","workshop"))==1000
    ext=read("continuity")
    assert ext["retained"]==prior("continuity")["retained"] and ext["notice"]==prior("continuity")["notice"]
    assert sum(q["cases"] for q in ext["operations"].values())==160
    return dict(matrix=3531,preservation=1318,archive=total,matched_stores=1000,trace_offsets=shifted)


def gates():
    report=read("build")
    gates=read("gates")
    team=(HERE/"team-Codex.txt").read_text().splitlines()
    assert gates==dict(prior("gates"),**read("sources")["trials"]["c"],team=[team[0],team[-1]])
    assert gates["current_passed"]==49 and not gates["static_findings"]
    assert team[0].startswith("artifact "+PIN+" ") and team[-1]=="worst 0" and team[0].endswith("354 354")
    assert report["ok"] and report["artifact_sha256"]==PIN and report["artifact_bytes"]==899798
    assert report["compared"]>=83 and report["similarity_ok"]
    return dict(comparisons=report["compared"],similarity=report["similarity_worst_unpublished"],current=49)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    result=dict(source=sources(),panels=paired(),interpretation=interpretation(),retained=retained(),gates=gates())
    assert result["panels"]["mixed"]["after"]["prohibited"]>0
    if "--release" in sys.argv:raise SystemExit("Residual unsafe purchases. Submission blocked.")
    print(json.dumps(result,sort_keys=True,indent=1))
