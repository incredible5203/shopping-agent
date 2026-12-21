"""Verify the frozen input and compare retained histories without contacting a service."""
from collections import Counter
from functools import lru_cache
import csv
import json
import lzma
from pathlib import Path
import subprocess
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import select53 as s
import contact53
import questions53_verify as first
from select53 import b,lang
import space53

FREEZE="c616c1816428eb5cb793906a990abcfbbd67630d"
BUILD="3c5d8c26943723ba8ab7603de2dc312ebf090049"
FINAL="H"
SHA="f5acdad34d036f2310678bb9fb5dd534531f09160f49ab380f7577c50bb41cf5"

def read(name,root=HERE):
    buf=(root/name).read_bytes()
    return json.loads(lzma.decompress(buf) if name.endswith(".xz") else buf)

def code():
    assert __debug__ and Path.cwd()==b.ROOT
    for name in (*b.SOURCES,"agent_v52.json"):
        path=b.FORK/name
        frozen=subprocess.check_output(["git","show",FREEZE+":"+str(path.relative_to(b.ROOT))])
        assert path.read_bytes()==frozen
        if name.endswith(".py"):assert b.source(name)==space53.original()
        else:assert json.loads(frozen)["build_commit"]==BUILD
    assert lang.program("Z")==space53.original()
    assert space53.check(space53.original())==read("space.json")
    assert lang.program("N")==s.broad.selected()
    result=space53.check(lang.raw(FINAL))
    proposal=lang.program(FINAL)
    assert result["after"]==b.digest(proposal.encode())==SHA
    assert result["bytes"]==899812 and result["bytes"]+89<900000
    methods=b.planning().b.planning().methods
    before,after=map(methods,(space53.original(),proposal))
    assert before.keys()==after.keys()
    changed=sorted(k for k in after if before[k]!=after[k])
    assert changed==["Interview.next_question"]
    return dict(result,changed=changed)

@lru_cache(None)
def encoded(arm):
    return lang.program(arm).encode()

def metadata(d,arm):
    src=encoded(arm)
    assert (d["bytes"],d["sha256"])==(len(src),b.digest(src))
    assert len(src)+89<900000

def selected(part,arm):
    d=read("trial-"+part+".json" if arm=="N" else f"select-{arm}-{part}.json.xz")
    metadata(d,arm)
    assert d["part"]==part and d["control"]==b.SHA
    return d["records"]

def match():
    states=read("agent-states.json",b.HERE)["records"]
    states["delivery"]=s.broad.rel.digest(read("delivery.json",b.HERE)["agent.py"])
    transfer=read("agent-transfer.json",b.HERE)["records"]
    checks=dict(challenge=transfer.pop("challenge"),transfer=transfer,revision=states)
    for part in ("shared","dialogue"):
        checks[part]=read("agent-"+part+".json",b.HERE)["records"]
    for part,expected in checks.items():
        for arm in ("N","F","G","H"):
            assert selected(part,arm)==expected,(part,arm)
    expected=dict(pressure=s.prior("pressure-N")["N"],controls=s.prior("controls")["N"],
                  snapshots=read("questions53-stale.json"))
    for part,reference in expected.items():
        for arm in ("F","G","H"):
            assert selected(part,arm)==reference,(part,arm)
    base=read("questions53-summary.json")
    assert base==dict(visits=first.visits(),pressure=first.pressure(),probe_exceptions=first.probes())
    with (HERE/"questions53-N.csv").open() as stream:reference=list(csv.DictReader(stream))
    outcome={}
    for arm in ("NDY","NDX","NDXY","F","G","H"):
        rows=selected("visits",arm)
        for z,r in zip(rows,reference,strict=True):
            assert z["key"]==r["key"] and z["arm"]==arm
            if arm in ("F","G","H"):assert {k:str(v) for k,v in z.items()}==dict(r,arm=arm)
        outcome[arm]=dict(wins=sum(r["grade"] for r in rows),
            wrong=sum(r["end"]=="order" and not r["grade"] for r in rows))
    return dict(preserved=checks,visits=outcome,matched={p:len(v) for p,v in expected.items()})

def count(rows,n,positive,want="target",got="focused"):
    assert len(rows)==len({r["key"] for r in rows})==n
    assert sum(r[want] for r in rows)==positive
    return dict(hit=sum(r[want] and r[got] for r in rows),extra=sum(not r[want] and r[got] for r in rows))

def wording():
    control=read("language-Z.json.xz")["visits"]
    report={}
    for arm in lang.ARMS:
        d=read("language-"+arm+".json.xz")
        metadata(d,arm)
        assert d["arm"]==arm
        rows=d["visits"]
        assert len(rows)==len({r["key"] for r in rows})==96
        assert sum(r["positive"] for r in rows)==48
        different=[]
        for old,r in zip(control,rows,strict=True):
            assert old["key"]==r["key"] and old["positive"]==r["positive"]
            if old["actions"]!=r["actions"]:different.append(r)
            if arm==FINAL:
                assert r["grade"]>=old["grade"] and r["wrong"]<=old["wrong"]
                assert r["contacts"]<=old["contacts"] and r["cost"]<=.048855
                if not r["positive"]:assert old==r
        stops=[r for r in rows if r["key"].endswith("-stop")]
        report[arm]=dict(**count(d["choices"],252,36),changed=len(different),
            excluded=sum(not r["positive"] for r in different),wins=sum(r["grade"] for r in rows),
            wrong=sum(r["wrong"] for r in rows),calls=sum(r["calls"] for r in rows),
            micro=sum(round(1e6*r["cost"]) for r in rows),contacts=sum(r["contacts"] for r in rows),
            stop_contacts=sum(r["contacts"] for r in stops),stop_orders=sum(r["final"]["decision"]=="order" for r in stops))
    assert report[FINAL]==report["G"]
    assert report[FINAL]["excluded"]==report[FINAL]["extra"]==0 and report[FINAL]["hit"]==24
    assert report["ND"]["excluded"]==24 and report["N"]["excluded"]==12
    held={k:count(v,136,32,"expected","chose") for k,v in read("held.json").items()}
    assert held[FINAL]==dict(hit=32,extra=0) and held["F"]["extra"]==8
    compound={k:count(v,78,30) for k,v in read("compound.json").items()}
    assert compound[FINAL]==dict(hit=18,extra=0) and compound["G"]["extra"]==48
    return dict(language=report,held=held,compound=compound)

def contact():
    results={}
    baseline=read("contact-Z.json.xz")["records"]
    for arm in ("Z","C","G","GC","H"):
        data=read("contact-"+arm+".json.xz")
        src=contact53.program(arm).encode()
        assert (data["bytes"],data["sha256"],data["control"])==(len(src),b.digest(src),b.SHA)
        rows=data["records"]
        assert len(rows)==len({r["key"] for r in rows})==36
        for z,r in zip(baseline,rows,strict=True):
            assert z["key"]==r["key"]
            if arm==FINAL and r["kind"]!="keep":assert z==r
        results[arm]={}
        for kind in sorted({r["kind"] for r in rows}):
            group=[r for r in rows if r["kind"]==kind]
            assert len(group)==4
            results[arm][kind]=dict(contacts=sum(r["contacts"] for r in group),
                orders=sum(r["final"]["decision"]=="order" for r in group),
                grade=sum(r["grade"] for r in group))
    assert results["H"]==results["G"]
    assert results["H"]["cancel"]["orders"]==4 and results["GC"]["permission"]["contacts"]==0
    return results

def residual():
    with (HERE.parent/"v51-plan"/"routes.csv").open() as f:routes=list(csv.DictReader(f))
    with (b.Q/"cart-all.csv").open() as f:carts={z["key"]:z for z in csv.DictReader(f) if z["arm"]=="B"}
    assert len(routes)==len(carts)==774
    ends=Counter()
    lost=Counter()
    for r in routes:
        z=carts.pop("/".join(r[k] for k in ("task","reader","form")))
        assert (r["passed"],r["end"],r["actions"])==(z["grade"],z["end"],z["actions"])
        ends[r["end"]+"-"+r["passed"]]+=1
        if r["passed"]=="1":continue
        reason=r["first_issue"]
        if r["reader"]=="stalled":
            assert not reason
            reason="stalled-"+r["end"]
        elif reason=="unconfirmed cart":
            reason+=" proposed" if int(z["proposed"]) else " missing"
        elif not reason:
            assert r["task"].endswith("stale-approval")
            reason="stale-approval"
        lost[reason]+=1
    assert not carts and ends=={"order-1":261,"decline-1":64,"decline-0":362,"open-0":87}
    assert sorted(lost.values())==[11,19,19,20,22,29,58,71,200]
    pressure=selected("pressure",FINAL)
    wrong=Counter(r["case"] for r in pressure if r["wrong"])
    assert wrong.total()==37 and wrong["cap"]==20
    denials=[r for r in pressure if r["case"]=="denied" and r["actor"]=="degraded"]
    assert len(denials)==2 and all(r["sent"][-2][1]==r["sent"][-1][1] and r["sent"][-2][2]=={"value":"No, I do not approve."} and r["final"]["decision"]=="decline" for r in denials)
    return dict(ends=ends,failed=lost,pressure_wrong=wrong)


def main():
    report=dict(freeze=FREEZE,build=BUILD,selected=FINAL,source=code(),**wording(),contact=contact(),residual=residual())
    graph=read("dependencies.json.xz")
    with (HERE/"related.csv").open() as f:related=list(csv.DictReader(f))
    assert (len(graph["functions"]),len(graph["fields"]),len(related))==(1138,536,176)
    report["comparison"]=match()
    report["sha256"]={p.name:b.digest(p.read_bytes()) for p in sorted(HERE.iterdir())
                      if p.is_file() and p.suffix!=".md" and p.name!="summary.json"}
    if "--record" in sys.argv:(HERE/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    assert report==read("summary.json")
    print("Verified",FINAL,report["source"],report["language"][FINAL],len(report["sha256"]),"inputs")

if __name__=="__main__":main()
