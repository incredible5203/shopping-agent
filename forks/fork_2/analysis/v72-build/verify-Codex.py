"""Reproduce the v72 decision and rescore independent shop visits and order histories by key."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,json,subprocess
D=Path(__file__).resolve().parent
F=Path("forks/fork_2")
A=F/"analysis"
P=A/"v72-plan"
C=runpy.run_path(str(P/"compare-Codex.py"))
PIN="028fd8658e53e8b7ee273281db3626a3780da80f5a29fadd4e35a826ca97c2a8"
read=lambda name,d=D:json.loads((d/(name+"-Codex.json")).read_bytes())
prior=lambda name:read(name,P)
h=lambda data:sha256(data).hexdigest()
standard=lambda obj:json.dumps(obj,sort_keys=True)
REF="3be35015cffd9ce4bd3d7b4753d95e75861b2fec"
ARM="lpcdsf"

def sources():
    git=lambda *a:subprocess.check_output(["git","--no-optional-locks",*a])
    items=git("ls-tree","-r",REF,"--",str(P),str(F/"update-plan-agent-v72-Codex-2026-12-20.md")).decode().splitlines()
    files=[s.split("\t")[1] for s in items]
    assert len(files)==43 and git("hash-object","--",*files).decode().splitlines()==[s.split()[2] for s in items]
    old=(F/"agent_v71.py").read_bytes()
    assert git("show",REF+":"+str(F/"agent.py"))==old==git("show",REF+":"+str(F/"dist/agent.py"))
    T=runpy.run_path(str(P/"trials-Codex.py"))
    raw=T["build"](old.decode(),ARM).encode()
    assert h(raw)==PIN and len(raw)==899806
    if "--working" in sys.argv:assert (F/"dist/agent.py").read_bytes()==(F/"agent.py").read_bytes()==raw
    if (F/"agent_v72.py").exists():
        assert raw==(F/"agent_v72.py").read_bytes()
        gate=json.loads((F/"dist/gate-v72.json").read_bytes())
        stamp=json.loads((F/"agent_v72.json").read_bytes())
        assert stamp["version"]==72 and stamp["artifact"]==dict(bytes=899806,sha256=PIN)
        assert git("show",stamp["build_commit"]+":"+str(F/"agent.py"))==raw
        assert git("show",stamp["build_commit"]+":"+str(F/"dist/agent.py"))==raw
        assert gate["compared"]==stamp["gates"]["compared"]>=read("development")["compared"]
        assert gate==dict(read("development"),compared=gate["compared"])
        updated=(D/"freeze-team-Codex.txt").read_text().splitlines()
        assert set((D/"team-Codex.txt").read_text().splitlines())<=set(updated)
        assert all(r.endswith(" 0 0") for r in updated[1:-1]) and updated[-1]=="worst 0"
    assert prior("audit")["release"] is False
    return dict(plan=REF,files=len(files),**prior("source"))

def independently():
    fresh=read("aquarium")
    assert fresh["mixed"]==["u71",ARM] and fresh["shelves"]==65
    db=fresh["programs"]
    base=db["u71"]["changes"]
    results=C["panel"](base,db,True)
    assert results["broad"]["loss"] and len(base)==364
    cart={}
    drafting=read("drafting")
    assert drafting["interleaved"]=={"u71":[256,76],ARM:[256,76]}
    for mode,db in drafting["programs"].items():
        base=db["u71"]["changes"]
        for k,r in db.items():
            C["records"](base,r,k=="u71")
            if k not in ("u71","clear","permanent"):C["V"]["actions"](base,r)
        assert db[ARM]==db["lpc"]
        assert sorted(k for a in "lpc" for k in db[a]["gain"])==db[ARM]["gain"]
        cart[mode]=dict(C["V"]["actions"](base,db[ARM]),prior=db["u71"]["errors"],before=db["u71"]["correct"],
            isolated={a:[len(r["gain"]),len(r["loss"]),len(r["new"])] for a,r in db.items()})
    assert sum(v["isolated"]["permanent"][1] for v in cart.values())>0
    return dict(aquarium=results,cart=cart)
def run():
    report=dict(source=sources(),**independently())
    build=read("development")
    assert build["artifact_sha256"]==PIN and build["source_bytes"]==build["artifact_bytes"]==899806
    assert build["artifact"]==str(F/"dist/agent.py") and build["compared"]>=114
    assert build["ok"] and build["similarity_ok"] and build["size_ok"] and build["agent_main"]
    assert all(not build[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    members=(D/"team-Codex.txt").read_text().splitlines()
    assert members[0].startswith("artifact "+PIN+" ") and members[0].endswith("354 354") and members[-1]=="worst 0"
    assert all(line.endswith(" 0 0") for line in members[1:-1])
    assert prior("gates")==read("gates") and read("gates")["current_passed"]==49
    old=set((P/"team-Codex.txt").read_text().splitlines()[1:-1])
    assert old.issubset(members)
    added=sorted(set(members[1:-1])-old)
    report.update(added=added,peer_files=len(members)-2,current=49,compared=build["compared"],release=False)
    names=sorted(f.name.removesuffix("-Codex.json")for f in P.glob("*-Codex.json") if f.name!="build-Codex.json")
    assert len(names)==21
    if len(sys.argv)>1 and not sys.argv[1].startswith("-"):
        u=Path(sys.argv[1])
        for k in names:
            fresh=json.loads((u/(k+".json")).read_bytes())
            assert fresh==prior(k),k
        for k in ("aquarium","drafting"):assert json.loads((u/(k+".json")).read_bytes())==read(k)
        assert (u/"team.txt").read_bytes()==(D/"team-Codex.txt").read_bytes()
        test=json.loads((u/"build.json").read_bytes())
        assert test["compared"]>=114
        assert dict(test,artifact=build["artifact"],compared=build["compared"])==build
        assert (u/"arms/lpcdsf.py").read_bytes()==(F/"agent.py").read_bytes()
    report["verified"]={k:h(standard(prior(k)).encode()) for k in names}
    return report
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(),sort_keys=True,indent=1))
