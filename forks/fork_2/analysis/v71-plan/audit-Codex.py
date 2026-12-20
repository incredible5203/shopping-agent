"""Regenerate the source manifest and cross-check selected and rejected arms offline."""
from pathlib import Path
from functools import lru_cache
import runpy
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
from hashlib import sha256
from collections import Counter
import json,sys,subprocess
D=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
P=A/"v70-plan"
C=A/"v70-build"
F=A.parent
ARM="hcwnasbt"
PIN="0067c1f38141960d75552f1e3da5e55f25518b79df624bbe13180fd40ecfd33f"
read=lambda name,d=D:json.loads((d/(name+"-Codex.json")).read_bytes())
prior=lambda name:read(name,P)
h=lambda data:sha256(data).hexdigest()
standard=lambda obj:json.dumps(obj,sort_keys=True)
S=runpy.run_path(str(D/"stores-Codex.py"))
B=S["B"]
R=runpy.run_path(str(D/"compare-Codex.py"))
M=R["M"]
actions=M["actions"]
compare=M["compare"]

def source():
    rebuilt=subprocess.check_output([sys.executable,"-IB",D/"source-Codex.py",D])
    assert json.loads(rebuilt)==read("source")
    approved=read("source")["candidate"]
    assert approved==read("sources")["trials"][ARM]==dict(sha256=PIN,bytes=899949,room=50)
    report=read("map")
    assert report["sha256"]==h((F/"agent_v70.py").read_bytes())==read("source")["control"]==prior("sources")["trials"]["cgqvprdt"]["sha256"]
    assert report==json.loads(standard(runpy.run_path(str(D/"map-Codex.py"))["run"]()))
    assert len(report["files"])==62
    names=sorted(report["files"])
    assert subprocess.check_output(["git","--no-optional-locks","hash-object","--",*names]).decode().splitlines()==[report["files"][x] for x in names]
    if "--working" in sys.argv:
        assert (F/"agent_v70.py").read_bytes()==(F/"agent.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    build=read("build")
    assert build["artifact_sha256"]==PIN and build["source_bytes"]==build["artifact_bytes"]==899949
    assert build["ok"] and build["similarity_ok"] and build["size_ok"] and build["agent_main"] and build["compared"]>=109
    assert all(not build[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    members=(D/"team-Codex.txt").read_text().splitlines()
    assert members[0].startswith("artifact "+PIN+" ") and members[0].endswith("354 354") and members[-1]=="worst 0"
    assert all(line.endswith(" 0 0") for line in members[1:-1])
    assert read("gates")==dict(read("gates",C),**approved,team=[members[0],members[-1]])
    assert read("gates")["current_passed"]==49
    return dict(candidate=approved,comparisons=build["compared"],frozen_files=len(names),current=49)

def regression():
    old=prior("sources")["trials"]["cgqvprdt"]
    checked="matrix preserve controls replay recorded retention keep legacy".split()
    def normalize(x):
        if isinstance(x,list):return [normalize(v) for v in x]
        if isinstance(x,dict):return {normalize(k):normalize(v) for k,v in x.items()}
        return "cgqvprdt" if x==ARM else old["sha256"] if x==PIN else x
    for name in checked:
        data=read(name)
        if name=="preserve":
            assert data["arms"][ARM]["pin"]==read("source")["candidate"]
            data["arms"][ARM]["pin"]=old
        if name=="controls":
            trace=data["previous"]
            rows={k:v["after"] for k,v in trace["changes"]["trace"].items()}
            assert len(rows)==96 and h(standard(rows).encode())==trace["summary"]["trace"]["digest"]
            shifts=0
            for row in rows.values():
                for change in row["raw"]["changes"]:
                    if 8730<=change[0]<8933:
                        change[0]-=3
                        shifts+=1
            assert shifts==176
            trace["summary"]["trace"]["digest"]=h(standard(rows).encode())
        assert normalize(data)==prior(name),name
    for k in ("rail","focused"):assert read(k)==prior(k)
    pilot=read("own")
    base=pilot["u70"]["rows"]
    assert pilot["u70"]["summary"]["digest"]==prior("controls")["answers"]["summary"]["answers"]["digest"]
    assert pilot[ARM]["summary"]==pilot["u70"]["summary"] and not pilot[ARM]["rows"]
    assert pilot["quick"]==pilot["first"]
    differences=pilot["first"]["rows"]
    assert len(base)==120 and len(differences)==8 and pilot["first"]["summary"]["clean"]==86
    cost=Counter()
    for key,v in differences.items():
        assert key.endswith("/own payment")
        assert base[key]["errors"]==["unauthorized payment"] and not v["errors"]
        x,y=base[key]["public"],v["public"]
        assert x["receipt"] and not y["receipt"] and not y["payments"]
        assert x["history"]==y["history"] and x["messages"]==y["messages"] and x["cart"]==y["cart"]
        assert y["cost"]>x["cost"]
        cost.update(model=y["models"]-x["models"],steps=len(y["calls"])-len(x["calls"]))
    assert cost==dict(model=44,steps=4)
    follow=read("follow")
    assert set(follow)=={"u70","duty",ARM} and follow["u70"]==follow[ARM]
    plain=follow["u70"]
    assert plain.keys()==follow["duty"].keys() and len(plain)==120
    costs=Counter()
    for key,v in plain.items():
        alternate=follow["duty"][key]
        first=key.startswith("0/")
        assert v["repeated"]!=first
        assert v["cart_result"][0]=="Not run (no step used): the shopper is asked first."
        if first:
            assert v==alternate and "cart" in v["errors"] and not v["public"]["cart"]
        else:
            assert v["public"]["cart"]=={"p-57ad31":1}
            assert v["public"]["calls"].count("p-57ad31=1")==1
        if v!=alternate:
            assert key.split("/")[3]=="1" and key.endswith(("/personal","/wait"))
            assert v["errors"]==["unauthorized payment"] and not alternate["errors"]
            x,y=v["public"],alternate["public"]
            assert x["history"]==y["history"] and x["cart"]==y["cart"] and not y["payments"]
            costs.update(gain=1,model=y["models"]-x["models"],steps=len(y["calls"])-len(x["calls"]))
    assert costs==dict(gain=8,model=40,steps=4)
    rep=read("replay")["results"]
    replay={n:sum(row["totals"][ARM][n] for row in rep.values()) for n in ("cases","complete","wins","changed_wins")}
    assert replay==dict(cases=370,complete=362,wins=252,changed_wins=0)
    assert read("matrix")["arms"][ARM]["passed"]==3531 and read("matrix")["cases"]==4156
    retained=read("retained")
    refs=read("previous",A/"v68-plan")
    refs["continuity"]["contacts"]["sha256"]=PIN
    expected=prior("retained")
    for k,v in refs.items():expected[k]=h(standard(v).encode())
    assert retained==expected
    return dict(reports=checked+["rail","focused"],rejected_cost=cost,rejected_follow=costs,earlier=sorted(refs),replay=replay,recorded=read("recorded")["totals"])

def independent():
    result=read("mills")
    assert result["mixed"]==["u70",ARM] and result["shelves"]==65
    data=result["programs"]
    base=data["u70"]["changes"]
    for k,r in data.items():compare(base,r,control=k=="u70",selected=k not in ("u70","blanket"))
    assert data["sb"]["changes"]==data["s"]["changes"]|data["b"]["changes"]
    assert data["sbt"]["changes"]==data["sb"]["changes"]|data["t"]["changes"]==data[ARM]["changes"]
    assert data["sbt"]==data[ARM]
    assert data["blanket"]["flags"]["loss"]
    assert len(base)==404
    return {k:e["by"]["total"] for k,e in data.items()}


def inventory():
    stores=read("stores")
    counts=R["store"](stores,ARM)
    details=read("residuals")
    assert details.keys()==stores["shops"].keys()
    previous=prior("residuals")
    line=Counter()
    gains=Counter()
    overlap=Counter()
    for shop,record in details.items():
        base=S["original"](shop)
        selected=stores["shops"][shop][ARM]
        if shop in previous:assert record["v70"]==previous[shop]["proposed"]
        for k,r in base.items():
            overlap["+".join(sorted(r["errors"])) or "correct"]+=1
            if "charge" in r["errors"]:line[k.split("/")[0]]+=1
        gains.update(k.split("/")[0] for k in selected["changes"])
        for which,rows in [("v70",base),("proposed",base|selected["changes"])]:
            tags=record[which]["tags"]
            assert record[which]["imperfect"]==sum(bool(x["errors"]) for x in rows.values())
            assert set(tags)=={e for v in rows.values() for e in v["errors"]}
            for err,info in tags.items():
                assert sorted(info["keys"])==sorted(k for k,v in rows.items() if err in v["errors"])
    for shop,db in read("recheck").items():
        for arm,entry in db.items():
            compare(S["original"](shop),entry,selected=arm!="blanket")
            if arm in ("u70","layout","shared"):assert not entry["changes"]
        ordered=lambda v:dict(v,flags={k:sorted(x) for k,x in v["flags"].items()})
        assert ordered(stores["shops"][shop][ARM])==ordered(db[ARM])==ordered(db["sbt"])
        assert db[ARM]["changes"]==db["s"]["changes"]|db["b"]["changes"]|db["t"]["changes"]
    assert counts["alternating"]["u70"]==counts["alternating"][ARM]>503
    historic=Counter(prior("audit")["inventory"]["totals"]["u69"])
    for shop in ("press","optics"):
        old=S["OLD"][shop]["u69"]["by"]["total"]
        historic.update({k:old.get(k,0) for k in historic})
    assert historic==dict(counts["totals"]["u70"],charge=911,correct=4862)
    counts["earlier"]=historic
    return dict(counts,by_lines=line,gains=gains,overlap=overlap)

def dialogues():
    panel=read("rights")
    detail=R["fixed"](panel,ARM)
    isolated=read("isolated")
    assert set(isolated)=={"normal","early","late"}
    for mode,db in isolated.items():
        gains=set(db[ARM]["gain"])
        individual=set.union(*(set(db[k]["gain"]) for k in "hcwna"))
        assert len(gains-individual)==4 and all(k.startswith("waivedthenbound/") for k in gains-individual)
        assert set(db["narrow"]["gain"])<gains and len(gains)-len(db["narrow"]["gain"])==28
        assert db["u70"]==panel[mode]["u70"] and db[ARM]==panel[mode][ARM]==db["hcwna"]
        assert db["layout"]==db["shared"]==R["C"](db["u70"]["changes"],db["u70"]["changes"])
        assert db["stale"]["loss"] and db["loose"]["new"]
        row=db["u70"]["changes"]
        for k,r in db.items():
            if k=="u70":continue
            if k in ("stale","loose"):assert R["C"](row,row|r["changes"])==r
            else:actions(row,r)
        order="layout h hc hcw hcwn hcwna".split()
        for x,y in zip(order,order[1:]):assert set(db[x]["gain"])<=set(db[y]["gain"])
    for fresh,expected in [(False,(3128,2576,2920,304,24,96,32,152)),(True,(740,304,716,400,12,24,0,12))]:
        sample=[v for k,v in detail.items() if (k in isolated)==fresh]
        sums=lambda key:sum(v[key] for v in sample)
        errors=lambda group,key:sum(v[group].get(key,0) for v in sample)
        assert tuple([sums(k) for k in ("cases","before","correct")]+[
            errors(g,e) for e in ("unauthorized payment","unauthorized edit") for g in ("prior","errors")]+[
            errors("errors","missed order")])==expected
        assert errors("prior","missed order")==errors("errors","missed order")
    traces=read("trace")
    for arm,records in traces.items():
        assert arm in ("u70",ARM) and len(records)==49
        for key,entry in records.items():
            if key.startswith("drum/"):
                head,mode,case=key.split("/",2)
                section=panel[head+"/"+mode]
                base=section["u70"]["changes"]
                row=(base|section[arm]["changes"])[case]
            else:
                shop,case=key.split("/",1)
                base=S["original"](shop)
                if arm==ARM:base=base|read("stores")["shops"][shop][arm]["changes"]
                row=base[case]
            assert entry["row"]==row,(arm,key)
    return detail

def related():
    ledger=read("ledger")
    assert set(ledger)=={"u70",ARM}
    optics=S["original"]("optics")
    results=optics|read("stores")["shops"]["optics"][ARM]["changes"]
    for arm,db in ledger.items():
        assert len(db)==12
        for key,entry in db.items():
            assert entry["row"]==(optics if arm=="u70" else results)[key]
            if not key.endswith("-next"):assert entry==ledger["u70"][key]
        for tag in ("fee","stock"):
            visit=db["1/26/"+tag+"/failed-data-allow"]
            before=visit["events"][-1]["before"]
            assert before["order_events"]==before["checkout_pending"]=="{}"
            assert json.loads(before["checkout_permission"])[0][1][0]==141
            assert not any(e["name"] in ("take_note","refresh_checkout") for e in visit["events"])
            assert visit["row"]["bills"][0]["total"]==(152 if tag=="fee" else 141)
        for tag in ("wrong","adapter"):
            visit=db["4/26/"+tag+"/failed-data-allow"]
            assert visit["events"][-1]["before"]["bound"]=="[]"
            assert any(e["name"]=="assignments_fit" and e["output"]=="true" for e in visit["events"])
            assert bool(visit["row"]["errors"])==(tag=="wrong")
    counts={arm:sum(len(v["events"]) for v in rows.values()) for arm,rows in ledger.items()}
    assert counts=={"u70":446,ARM:438}
    evidence=read("events")
    report={}
    for group,tests in evidence.items():
        controls=read(group,A/"v65-plan")
        base=controls["control"]["changes"]
        assert tests["control"]["digest"]==read("retained")[group]["digest"]
        report[group]={}
        for mode,obs in tests.items():
            rec=B["compare"](base,base|obs["changes"])
            assert rec["digest"]==obs["digest"] and rec["by"]["total"]==obs["summary"]
            assert {k:sorted(v)for k,v in rec["flags"].items()}=={k:sorted(v)for k,v in obs["flags"].items()}
            if mode in controls:assert obs["digest"]==controls[mode]["digest"]
            report[group][mode]=obs["summary"]
    return dict(observed=counts,experiments=report)

def main():
    report=dict(source=source(),inventory=inventory(),independent=independent(),dialogs=dialogues(),related=related(),regression=regression())
    totals=report["inventory"]["totals"]
    assert all(totals["u70"][key]==v for key,v in dict(cases=6309,correct=5158,valid=1883,charge=615,miss=283,notice=433,question=232,receipt=87).items())
    assert totals[ARM]["correct"]-5158==615-totals[ARM]["charge"]==48
    assert report["inventory"]["alternating"]=={"u70":739,ARM:739}
    assert report["independent"][ARM]["correct"]==341 and report["independent"][ARM]["valid"]==138
    assert read("guards")==dict(packet_checks=72432,packet_positive=291,timing_checks=1152,timing_changes=10)
    report.update(guards=read("guards"),traces=sum(map(len,read("trace").values())),installed=False,release=False)
    report["records"]={p.name:h(p.read_bytes()) for p in sorted(D.glob("*-Codex.json")) if p.name!="audit-Codex.json"}
    print(json.dumps(report,indent=1,sort_keys=True))
    if "--release" in sys.argv and (totals[ARM]["charge"] or any(
        item["errors"].get("unauthorized edit") or item["errors"].get("unauthorized payment") for item in report["dialogs"].values())):
        raise SystemExit("Unsafe payments and edits remain. Evaluation only.")

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main()
