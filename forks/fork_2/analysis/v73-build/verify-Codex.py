"""Reproduce the v73 decision and rescore independent shop visits and order histories by key."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,json,subprocess
D=Path(__file__).resolve().parent
F=Path("forks/fork_2")
A=F/"analysis"
P=A/"v73-plan"
C=runpy.run_path(str(P/"compare-Codex.py"))
PIN="c3150ebca8588443457e72722fc274bad439e63d55eca21d4dbae17870157954"
read=lambda name,d=D:json.loads((d/(name+"-Codex.json")).read_bytes())
prior=lambda name:read(name,P)
h=lambda data:sha256(data).hexdigest()
standard=lambda obj:json.dumps(obj,sort_keys=True)
REF="4f3e9e483d2a21ca66d3e307d20070282f1ddde0"
ARM="bpqcsr"

def sources():
    git=lambda *a:subprocess.check_output(["git","--no-optional-locks",*a])
    items=git("ls-tree","-r",REF,"--",str(P),str(F/"update-plan-agent-v73-Codex-2026-12-20.md")).decode().splitlines()
    files=[s.split("\t")[1] for s in items]
    assert len(files)==42 and git("hash-object","--",*files).decode().splitlines()==[s.split()[2] for s in items]
    old=(F/"agent_v72.py").read_bytes()
    assert git("show",REF+":"+str(F/"agent.py"))==old==git("show",REF+":"+str(F/"dist/agent.py"))
    T=runpy.run_path(str(P/"trials-Codex.py"))
    raw=T["build"](old.decode(),ARM).encode()
    assert h(raw)==PIN and len(raw)==899502
    if "--working" in sys.argv:assert (F/"dist/agent.py").read_bytes()==(F/"agent.py").read_bytes()==raw
    if (F/"agent_v73.py").exists():
        assert raw==(F/"agent_v73.py").read_bytes()
        gate=json.loads((F/"dist/gate-v73.json").read_bytes())
        stamp=json.loads((F/"agent_v73.json").read_bytes())
        assert stamp["version"]==73 and stamp["artifact"]==dict(bytes=899502,sha256=PIN)
        assert git("show",stamp["build_commit"]+":"+str(F/"agent.py"))==raw
        assert git("show",stamp["build_commit"]+":"+str(F/"dist/agent.py"))==raw
        assert gate["compared"]==stamp["gates"]["compared"]>=read("development")["compared"]
        assert gate==dict(read("development"),compared=gate["compared"])
        updated=(D/"freeze-team-Codex.txt").read_text().splitlines()
        assert set((D/"team-Codex.txt").read_text().splitlines())<=set(updated)
        assert all(r.endswith(" 0 0") for r in updated[1:-1]) and updated[-1]=="worst 0"
    assert prior("audit")["release"] is False
    assert prior("source")["changed"]==["Interview.note_reply"]
    assert prior("source")["candidate"]==dict(bytes=len(raw),sha256=h(raw),room=497)
    return dict(plan=REF,files=len(files),**prior("source"))

def independently():
    fresh=read("darkroom")
    assert fresh["mixed"]==["u72",ARM] and fresh["shelves"]==65
    db=fresh["programs"]
    base=db["u72"]["changes"]
    assert len(base)==364 and set(db)=={"u72","s","r","sr",ARM,"broad"}
    for key,v in db.items():
        C["C"]["stores"](base,v,control=key=="u72",selected=key not in ("u72","broad"))
    assert db[ARM]==db["sr"]
    seller,reservation=[db[a]["changes"] for a in "sr"]
    assert seller and reservation and not seller.keys()&reservation.keys()
    assert seller|reservation==db[ARM]["changes"]
    assert all(k.endswith(("-track","-author","-metadata")) for k in seller)
    assert all(k.endswith(("-personal","-capital","-own")) and "/token/" not in k for k in reservation)
    assert db["broad"]["by"]["total"]["loss"] and db["broad"]["by"]["total"]["false_reason"]
    after=base|db[ARM]["changes"]
    keys=[k for k in base if "/token/" in k and k.endswith("-own")]
    assert len(keys)==4 and all(base[k]==after[k] and base[k]["allowed"] for k in keys)
    codes=sum(bool(after[k]["bills"]) and not after[k]["errors"] for k in keys)
    assert codes==4
    dark={k:v["by"]["total"] for k,v in db.items()}
    for field in ("steps","requests","valid","question","notice","miss"):
        assert dark["u72"][field]==dark[ARM][field]
    assert dark[ARM]["gain"]==52 and dark[ARM]["valid"]==136
    partial={k:row["errors"] for k,row in db[ARM]["changes"].items() if row["errors"]}
    assert len(partial)==5 and all("/fee/" in k and e==["notice"] for k,e in partial.items())
    cart=read("woodwork")
    assert cart["interleaved"]=={"u72":[248,76],ARM:[248,76]}
    by={}
    for mode,arms in cart["programs"].items():
        base=arms["u72"]["changes"]
        assert set(arms)=={"u72","b","p","q","c","bpqc",ARM,"clear","permanent"}
        by[mode]=C["trials"](base,arms,True)
        # The control stores the complete panel in changes for independent reconstruction.
        by[mode]["u72"]["internal"]=0
        rows=base|arms[ARM]["changes"]
        assert all(rows[k]["public"]==x["public"] for k,x in base.items() if k.startswith(("signal/","signalgrant/")))
    total=C["accumulated"](by)
    assert total["clear"]["loss"] and total["permanent"]["loss"]
    assert total[ARM]["gain"]==156 and all(total[a]["gain"] for a in "bpqc")
    assert total[ARM]["cases"]==688 and total[ARM]["correct"]==572
    assert total[ARM]["unauthorized edit"]==12 and total[ARM]["unauthorized payment"]==72
    return dict(darkroom=dark,coded_purchases=codes,partial=partial,woodwork=total,per_mode=by)
def run():
    report=dict(source=sources(),**independently())
    build=read("development")
    assert build["artifact_sha256"]==PIN and build["source_bytes"]==build["artifact_bytes"]==899502
    assert build["artifact"]==str(F/"dist/agent.py") and build["compared"]>=115
    assert build["ok"] and build["similarity_ok"] and build["size_ok"] and build["agent_main"]
    assert all(not build[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    members=(D/"team-Codex.txt").read_text().splitlines()
    assert members[0].startswith("artifact "+PIN+" ") and members[0].endswith("354 354") and members[-1]=="worst 0"
    assert all(line.endswith(" 0 0") for line in members[1:-1])
    assert prior("gates")==read("gates") and read("gates")["current_passed"]==49
    old=set((P/"team-Codex.txt").read_text().splitlines()[1:-1])
    assert old.issubset(members)
    assert build==dict(prior("build"),artifact=build["artifact"],compared=build["compared"])
    added=sorted(set(members[1:-1])-old)
    report.update(added=added,peer_files=len(members)-2,current=49,compared=build["compared"],release=False)
    names=sorted(f.name.removesuffix("-Codex.json")for f in P.glob("*-Codex.json") if f.name!="build-Codex.json")
    assert len(names)==23
    if len(sys.argv)>1 and not sys.argv[1].startswith("-"):
        u=Path(sys.argv[1])
        for k in names:
            fresh=json.loads((u/(k+".json")).read_bytes())
            assert fresh==prior(k),k
        for k in ("darkroom","woodwork"):assert json.loads((u/(k+".json")).read_bytes())==read(k)
        comparison=D/("freeze-team-Codex.txt" if (F/"agent_v73.py").exists() else "team-Codex.txt")
        assert (u/"team.txt").read_bytes()==comparison.read_bytes()
        test=json.loads((u/"build.json").read_bytes())
        assert test["compared"]>=115
        assert (u/"release.txt").read_text().strip()=="Release blocked. Prohibited payments and unauthorized cart edits remain."
        assert dict(test,artifact=build["artifact"],compared=build["compared"])==build
        assert (u/"arms/bpqcsr.py").read_bytes()==(F/"agent.py").read_bytes()
    report["verified"]={k:h(standard(prior(k)).encode()) for k in names}
    return report
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(),sort_keys=True,indent=1))
