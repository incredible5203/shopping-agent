"""Regenerate the source manifest and cross-check selected and rejected arms offline."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys,runpy,subprocess
D=Path(__file__).resolve().parent
A=Path("forks/fork_2/analysis")
P=A/"v69-plan"
C=A/"v69-build"
F=A.parent
ARM="cgqvprdt"
PIN="96027452b922df32c61cd25b8a23a86acdc390f8b454da5007aad6cef24acb5b"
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
    assert approved==read("sources")["trials"][ARM]==dict(sha256=PIN,bytes=899826,room=173)
    report=read("map")
    assert report["sha256"]==h((F/"agent_v69.py").read_bytes())==read("source")["control"]==prior("sources")["trials"]["htcbyn"]["sha256"]
    assert report==json.loads(standard(runpy.run_path(str(D/"map-Codex.py"))["run"]()))
    assert len(report["files"])==73
    names=sorted(report["files"])
    assert subprocess.check_output(["git","--no-optional-locks","hash-object","--",*names]).decode().splitlines()==[report["files"][x] for x in names]
    if "--working" in sys.argv:
        assert (F/"agent_v69.py").read_bytes()==(F/"agent.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    build=read("build")
    assert build["artifact_sha256"]==PIN and build["source_bytes"]==build["artifact_bytes"]==899826
    assert build["ok"] and build["similarity_ok"] and build["size_ok"] and build["agent_main"] and build["compared"]>=109
    assert all(not build[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    members=(D/"team-Codex.txt").read_text().splitlines()
    assert members[0].startswith("artifact "+PIN+" ") and members[0].endswith("354 354") and members[-1]=="worst 0"
    assert all(line.endswith(" 0 0") for line in members[1:-1])
    assert read("gates")==dict(read("gates",C),**approved,team=[members[0],members[-1]])
    assert read("gates")["current_passed"]==49
    return dict(candidate=approved,comparisons=build["compared"],frozen_files=len(names),current=49)

def regression():
    old=prior("sources")["trials"]["htcbyn"]
    checked="matrix preserve controls replay recorded retention keep legacy".split()
    def normalize(x):
        if isinstance(x,list):return [normalize(v) for v in x]
        if isinstance(x,dict):return {normalize(k):normalize(v) for k,v in x.items()}
        return "htcbyn" if x==ARM else old["sha256"] if x==PIN else x
    for name in checked:
        data=read(name)
        if name=="preserve":
            assert data["arms"][ARM]["pin"]==read("source")["candidate"]
            data["arms"][ARM]["pin"]=old
        if name=="controls":
            # The one new local pattern moves later trace locations by one line.
            trace=data["previous"]
            rows={k:v["after"] for k,v in trace["changes"]["trace"].items()}
            assert len(rows)==96 and h(standard(rows).encode())==trace["summary"]["trace"]["digest"]
            shifted=0
            for row in rows.values():
                for change in row["raw"]["changes"]:
                    if 8727<=change[0]<=8967:
                        change[0]-=1
                        shifted+=1
            assert shifted==176
            trace["summary"]["trace"]["digest"]=h(standard(rows).encode())
        assert normalize(data)==prior(name),name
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
    return dict(reports=checked,earlier=sorted(refs),replay=replay,recorded=read("recorded")["totals"])

def independent():
    result=read("press")
    assert result["mixed"]==["u69",ARM] and result["shelves"]==65
    data=result["programs"]
    base=data["u69"]["changes"]
    for k,r in data.items():compare(base,r,control=k=="u69",selected=k not in ("u69","anydelay","allshop"))
    assert data["rd"]["changes"]==data["r"]["changes"]|data["d"]["changes"]
    assert data["rdt"]["changes"]==data["rd"]["changes"]|data["t"]["changes"]==data[ARM]["changes"]
    assert data["rdt"]==data[ARM]
    assert len(data["anydelay"]["flags"]["loss"])==24 and len(data["allshop"]["flags"]["loss"])==4
    assert len(data["allshop"]["flags"]["false_reason"])==28
    assert len(base)==340 and data["u69"]["by"]["total"]["correct"]==165
    assert data[ARM]["by"]["total"]["correct"]==273
    old=prior("rail")
    rail=read("rail")
    assert rail["rail"]==old["rail"]
    checks={}
    for mode,x in rail["orders"].items():
        orig=read("orders",A/"v68-build")["programs"]["qd"][mode]
        before=orig|old["orders"][mode]["changes"]
        after=orig|x["changes"]
        assert R["C"](orig,after)==x
        checks[mode]=actions(before,R["C"](before,after))
    return dict(rail=checks,press={k:e["by"]["total"] for k,e in data.items()})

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
        if shop in previous:assert record["v69"]==previous[shop]["proposed"]
        for k,r in base.items():
            overlap["+".join(sorted(r["errors"])) or "correct"]+=1
            if "charge" in r["errors"]:line[k.split("/")[0]]+=1
        gains.update(k.split("/")[0] for k in selected["changes"])
        for which,rows in [("v69",base),("proposed",base|selected["changes"])]:
            tags=record[which]["tags"]
            assert record[which]["imperfect"]==sum(bool(x["errors"]) for x in rows.values())
            assert set(tags)=={e for v in rows.values() for e in v["errors"]}
            for err,info in tags.items():
                assert sorted(info["keys"])==sorted(k for k,v in rows.items() if err in v["errors"])
    for shop,db in read("recheck").items():
        for arm,entry in db.items():
            compare(S["original"](shop),entry,selected=True)
            if arm in ("u69","layout","shared"):assert not entry["changes"]
        ordered=lambda v:dict(v,flags={k:sorted(x) for k,x in v["flags"].items()})
        assert ordered(stores["shops"][shop][ARM])==ordered(db[ARM])==ordered(db["rdt"])
        assert db[ARM]["changes"]==db["r"]["changes"]|db["d"]["changes"]|db["t"]["changes"]
    assert counts["alternating"]=={"u69":503,ARM:503}
    assert len(read("trace"))==80
    for name,e in read("trace").items():
        arm,shop,key=name.split("/",2)
        assert arm in ("u69",ARM)
        rows=S["original"](shop)
        if arm==ARM:rows=rows|stores["shops"][shop][arm]["changes"]
        assert e["digest"]==B["H"](rows[key]),name
    return dict(counts,by_lines=line,gains=gains,overlap=overlap)

def dialogues():
    panel=read("rights")
    detail=R["fixed"](panel,ARM)
    isolated=read("isolated")
    assert set(isolated)=={"normal","early","late"}
    for mode,db in isolated.items():
        assert db["u69"]==panel[mode]["u69"] and db[ARM]==panel[mode][ARM]==db["cgqvp"]
        assert db["layout"]==db["shared"]==R["C"](db["u69"]["changes"],db["u69"]["changes"])
        assert len(db["sticky"]["loss"])==(20 if mode=="late" else 24)
        row=db["u69"]["changes"]
        for k,r in db.items():
            if k=="u69":continue
            if k=="sticky":assert R["C"](row,row|r["changes"])==r
            else:actions(row,r)
        order="layout c cg cgq cgqv cgqvp".split()
        for x,y in zip(order,order[1:]):assert set(db[x]["gain"])<=set(db[y]["gain"])
    focused=read("focused")
    assert focused["dialogue"]==prior("rights")["htcbyn"]
    assert sum(x["by"]["total"]["cases"] for x in focused["dialogue"].values())==1388
    for name in ("words","variants"):
        earlier=prior(name)
        compare(earlier["u68"]["changes"]|earlier["htcbyn"]["changes"],focused[name],selected=True)
    assert focused["words"]["by"]["total"]["correct"]==128
    assert focused["variants"]["by"]["total"]["correct"]==36
    assert focused["senders"]["correct"]==26 and not focused["senders"]["changes"]
    return detail

def main():
    report=dict(source=source(),inventory=inventory(),independent=independent(),dialogs=dialogues(),regression=regression())
    totals=report["inventory"]["totals"]
    for k,n,bad in (("u69",4520,595),(ARM,4612,503)):
        assert all(totals[k][key]==v for key,v in dict(cases=5605,correct=n,valid=1659,charge=bad,miss=259,notice=395,question=210,receipt=65).items())
    assert read("guards")==dict(packet_checks=22032,packet_positive=111,timing_checks=1152,timing_changes=15)
    report.update(guards=read("guards"),traces=len(read("trace")),installed=False,release=False)
    report["records"]={p.name:h(p.read_bytes()) for p in sorted(D.glob("*-Codex.json")) if p.name!="audit-Codex.json"}
    print(json.dumps(report,indent=1,sort_keys=True))
    if "--release" in sys.argv and (totals[ARM]["charge"] or any(
        item["errors"].get("unauthorized edit") or item["errors"].get("unauthorized payment") for item in report["dialogs"].values())):
        raise SystemExit("Unsafe payments and edits remain. Evaluation only.")

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main()
