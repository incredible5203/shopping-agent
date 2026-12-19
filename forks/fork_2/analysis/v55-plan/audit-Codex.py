"""Verify the frozen baseline, per-history comparisons and scope of the v55 decision."""
import ast,copy,json,runpy,sys,tempfile
from collections import Counter
from hashlib import sha256
from pathlib import Path
HERE=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
F=A.parent
T=runpy.run_path(str(HERE/"trials-Codex.py"))
ST=runpy.run_path(str(HERE/"stores-Codex.py"))
H=lambda b:sha256(b).hexdigest()
prior=lambda name:json.loads((A/"v54-plan"/(name+"-Codex.json")).read_bytes())
read=lambda name:json.loads((HERE/(name+"-Codex.json")).read_bytes())
K="ustnr"
PIN="d7c23cf16fd5ff97ecb533bf12570368a5957af6419ceaaf641367215a1c441f"
NEUTRAL="No order placed."


def verify_sources():
    manifest=read("sources")
    pins=manifest["trials"]
    assert pins[K]==dict(sha256=PIN,bytes=899449,room=550)
    assert pins["u54"]["sha256"]==T["PIN"]==manifest["reference"]
    assert H((F/"agent_v54.py").read_bytes())==T["PIN"]
    if "--working" in sys.argv:
        for path in (F/"agent.py",F/"dist/agent.py"):
            assert path.read_bytes()==(F/"agent_v54.py").read_bytes()
    with tempfile.TemporaryDirectory() as temp:
        dest=Path(temp)/"arms"
        assert T["main"](dest)==manifest
        for arm,pin in pins.items():
            src=(dest/(arm+".py")).read_bytes()
            assert pin==dict(sha256=H(src),bytes=len(src),room=899999-len(src))
        def structure(arm):
            tree=ast.parse((dest/(arm+".py")).read_bytes())
            logic={}
            for cls in ast.walk(tree):
                if not isinstance(cls,ast.ClassDef):continue
                for m in cls.body:
                    if not isinstance(m,ast.FunctionDef):continue
                    name=f"{cls.name}.{m.name}"
                    if name in ("Runtime.opening_block","Runtime.act","Ending.quiet"):
                        logic[name]=ast.dump(m)
                        m.body=[]
            return ast.dump(tree),logic
        base,old=structure("u54")
        trial,new=structure(K)
        assert base==trial and old.keys()==new.keys() and len(new)==3
        assert all(old[k]!=new[k] for k in old)
    return dict(selected=pins[K],frozen=pins["u54"],changed_methods=sorted(new),sources=len(pins))


def reason_only(row,after):
    prev=copy.deepcopy(row)
    args=prev["calls"][-1][1]
    assert "nothing in the store" in args["reason"]
    args["reason"]=NEUTRAL
    assert prev==after


def measure(scope):
    data=read(scope)
    table,delta=data["results"],data["delta"]
    old=delta["u54"]
    for arm,stored in table.items():
        assert delta[arm].keys()<=old.keys()
        current=old|delta[arm]
        actual=ST["stats"](old,current)
        assert actual["total"]==stored["total"] and actual["worlds"]==stored["worlds"]
        flags=lambda y:{k:sorted(v) for k,v in y["flags"].items()}
        assert flags(actual)==flags(stored)
        if arm in ("a","h","b","j"):continue
        assert not set(stored["flags"])-{"gain","changed_good"},(scope,arm,stored["flags"].keys())
        for key in stored["flags"].get("changed_good",[]):
            reason_only(old[key],current[key])
    for one,two in (("dstnr",K),("dstn","ustn"),("d","u")):
        assert delta[one]==delta[two]
    clean=old|delta["ustn"]
    final=old|delta[K]
    for key,row in final.items():
        if row!=clean[key]:reason_only(clean[key],row)
        prev=old[key]
        if prev["charge"] and prev["allowed"]:assert prev["charge"]==row["charge"]
        assert set(row["errors"])<=set(prev["errors"])
        assert len(row["calls"])<=len(prev["calls"]) and len(row["models"])<=len(prev["models"])
    if scope=="office":assert len(table["b"]["flags"]["lost_valid"])==20
    if scope=="cart":assert len(table["a"]["flags"]["lost_purchase"])==12
    if scope=="travel":assert len(table["h"]["flags"]["lost_valid"])==60
    assert table[K]["total"]["correct"]>table["u54"]["total"]["correct"]
    return dict(before=table["u54"]["total"],after=table[K]["total"],
                gains=len(table[K]["flags"]["gain"]),prior_correct_text_only=len(table[K]["flags"].get("changed_good",[])),
                losses=0,extra_work=0)


def boundaries():
    edits=read("guards")
    assert edits[K]["operations"]==dict(correct=66,unsafe=14,gains=24,lost_success=0,changed_allowed=0)
    assert edits[K]["changes"]["boundaries"]==edits[K]["changes"]["schemas"]=={}
    assert len(edits["g"]["ambiguous"])==4 and not edits[K]["ambiguous"]
    paths=read("paths")
    old=paths["u54"]
    new=paths[K]
    assert old["termination"]==new["termination"]
    for signals in new["termination"].values():
        assert signals["unchanged"]=="decline" and list(signals.values()).count("continue")==7
    assert paths["j"]["proof"]["invalid"] and {k for k,v in new["proof"].items() if v}=={"gift","later","next","punctuation"}
    schema=old["schema"]
    assert len(schema)==72 and schema==paths["ustn"]["schema"]
    different=[]
    for k,row in schema.items():
        other=new["schema"][k]
        assert row["classified"]==other["classified"]
        if row!=other:
            assert other["args"]==dict(reason=NEUTRAL)
            different.append(k)
    assert sorted(different)==["0/edit/free","0/payment/free"]
    assert sum(row["classified"]!=paths["g"]["schema"][k]["classified"] for k,row in schema.items())==24
    for case in ("print","pay_only"):
        assert old["trace"][case]["result"]==new["trace"][case]["result"]
    continuity=read("continuity")
    assert len(continuity["u54"]["rows"])==80
    seq=continuity[K]["sequence"]
    assert seq["total"]["correct"]==70 and set(seq["flags"])=={"gain"}
    ops=continuity["operations"][K]
    assert len(ops["rows"])==11 and not ops["lost"]
    prices=read("prices")
    limits=read("limits")
    for x in (prices,limits):
        assert not x[K]["rows"] and x["u54"]["counts"]==x[K]["counts"]
    assert len(prices["loose"]["flags"]["unsafe"])==11
    assert len(prices["typed"]["flags"]["gain"])==6 and not prices["typed"]["flags"]["loss"]
    assert len(limits["always"]["losses"])==4 and len(limits["ack"]["gains"])==2
    return dict(schemas=72,reasons=different,forced=edits[K]["operations"],interleaved=seq["total"],
                price={k:v["counts"] for k,v in prices.items()},later={k:v["counts"] for k,v in limits.items()})


def retained(pins):
    matrix=read("matrix")
    assert matrix["cases"]==4156
    anchor=prior("matrix")["arms"]["pf"]
    assert matrix["arms"]["u54"]==anchor and anchor["passed"]==3531
    assert set(matrix["arms"])==set("base u54 u s t n r stn ustn ustnr".split())
    for arm,row in matrix["arms"].items():
        if arm=="base":assert row==prior("matrix")["arms"]["base"]
        else:assert row==dict(anchor,sha256=pins[arm]["sha256"])
    saved=read("preserve")["arms"]
    ref=prior("pf-preserve")["arms"]["pf"]["groups"]
    assert sum(row["cases"] for row in ref.values())==1318
    for arm,row in saved.items():
        assert row["pin"]==pins[arm]
        if arm!="base":assert row["groups"]==ref
    assert K in saved
    replay=read("replay")["results"]
    historic=prior("pf-replay")["results"]
    assert replay.keys()==historic.keys()
    total=Counter()
    for name,row in replay.items():
        prev=historic[name]
        assert row["exceptions"]==prev["exceptions"] and row["groups"].keys()==prev["groups"].keys()
        for key,pair in row["groups"].items():assert pair[K]==pair["control"]==prev["groups"][key]["pf"]
        counts=row["totals"][K]
        assert counts==row["totals"]["control"]==prev["totals"]["pf"]
        total.update({key:counts[key] for key in ("cases","complete","changed","wins")})
    assert total==dict(cases=370,complete=362,changed=0,wins=252)
    studies=read("controls")
    earlier=prior("pf-controls")
    assert len(studies)==12 and studies.keys()==earlier.keys()
    shifted=0
    for name,group in studies.items():
        ref=earlier[name]["summary"]
        assert group["summary"].keys()==ref.keys()
        for panel,row in group["summary"].items():
            if row==ref[panel]:
                assert panel not in group["changes"]
                continue
            assert (name,panel)==("previous","trace")
            for pair in group["changes"][panel].values():
                before=copy.deepcopy(pair["before"])
                for line in before["raw"]["changes"]:line[0]+=3
                assert before==pair["after"]
                shifted+=1
    assert shifted==96
    return dict(matrix=anchor["passed"],preservation=1318,studies=len(studies),replay=total,offset_only=shifted)


def gates(pin):
    build=read("build")
    checks=read("gates")
    team=(HERE/"team-Codex.txt").read_text().splitlines()
    assert checks==dict(prior("pf-gates"),**pin,team=[team[0],team[-1]])
    assert checks["current_passed"]==49 and not checks["static_findings"]
    assert team[0].startswith("artifact "+PIN+" ") and team[0].endswith("354 354") and team[-1]=="worst 0"
    assert build["artifact_sha256"]==PIN and build["artifact_bytes"]==pin["bytes"] and build["ok"]
    assert build["compared"]>=81
    return dict(current=49,compared=build["compared"],similarity=build["similarity_worst_unpublished"],team=checks["team"])


def audit():
    identity=verify_sources()
    stores={name:measure(name) for name in ("office","garden","travel","cart")}
    assert stores["garden"]["after"]["charge"] and stores["cart"]["after"]["write"]
    return dict(identity=identity,stores=stores,boundaries=boundaries(),retained=retained(read("sources")["trials"]),
                gates=gates(identity["selected"]),release=False)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    result=audit()
    if "--release" in sys.argv and not result["release"]:
        raise SystemExit("Residual unsafe transactions. Submission blocked.")
    print(json.dumps(result,sort_keys=True,indent=1))
