"""Verify the frozen decision, the fresh reports and the independent purchase histories."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,json,subprocess
D=Path(__file__).resolve().parent
F=Path("forks/fork_2")
A=F/"analysis"
P=A/"v71-plan"
M=runpy.run_path(str(P/"audit-Codex.py"))
PIN=M["PIN"]
read=lambda name,d=D:json.loads((d/(name+"-Codex.json")).read_bytes())
prior=lambda name:read(name,P)
h=lambda data:sha256(data).hexdigest()
standard=lambda obj:json.dumps(obj,sort_keys=True)
REF="c7717c3afce78e94f7f860a7ae58e6c558007820"
ARM="hcwnasbt"

def sources():
    git=lambda *a:subprocess.check_output(["git","--no-optional-locks",*a])
    files=[s.split("\t")[1] for s in git("ls-tree","-r",REF,"--",str(P),str(F/"update-plan-agent-v71-Codex-2026-12-20.md")).decode().splitlines()]
    assert len(files)==54
    assert git("hash-object","--",*files).decode().splitlines()==[s.split()[2] for s in git("ls-tree","-r",REF,"--",str(P),str(F/"update-plan-agent-v71-Codex-2026-12-20.md")).decode().splitlines()]
    old=(F/"agent_v70.py").read_bytes()
    assert git("show",REF+":"+str(F/"agent.py"))==old==git("show",REF+":"+str(F/"dist/agent.py"))
    T=runpy.run_path(str(P/"trials-Codex.py"))
    text=T["build"](old.decode(),ARM)
    assert h(text.encode())==PIN and len(text.encode())==899949
    if "--working" in sys.argv:
        assert (F/"dist/agent.py").read_bytes()==(F/"agent.py").read_bytes()==text.encode()
    if (F/"agent_v71.py").exists():
        assert (F/"agent_v71.py").read_bytes()==text.encode()
        assert json.loads((F/"agent_v71.json").read_bytes())["artifact"]==dict(bytes=899949,sha256=PIN)
        gate=json.loads((F/"dist/gate-v71.json").read_bytes())
        stamp=json.loads((F/"agent_v71.json").read_bytes())
        assert gate["compared"]==stamp["gates"]["compared"]>=read("development")["compared"]
        assert gate==dict(read("development"),compared=gate["compared"])
        updated=(D/"freeze-team-Codex.txt").read_text().splitlines()
        assert set((D/"team-Codex.txt").read_text().splitlines())<=set(updated)
        assert all(r.endswith(" 0 0") for r in updated[1:-1]) and updated[-1]=="worst 0"
    prior_argv=sys.argv[:]
    try:
        sys.argv[:]=sys.argv[:1]
        M["source"]()
    finally:sys.argv[:]=prior_argv
    return dict(plan=REF,files=len(files),**prior("source"))

def independently():
    fresh=read("mosaic")
    assert fresh["mixed"]==["u70",ARM] and fresh["shelves"]==65
    db=fresh["programs"]
    base=db["u70"]["changes"]
    for k,rec in db.items():
        M["compare"](base,rec,k=="u70",k==ARM)
    assert db[ARM]==db["sbt"] and db["blanket"]["flags"]["loss"]
    assert db[ARM]["by"]["total"]["cases"]==len(base)==300
    observed={k:entry["by"]["total"] for k,entry in db.items()}
    cart={}
    for mode,db in read("orders").items():
        base=db["u70"]["changes"]
        for k,r in db.items():
            expected=M["R"]["C"](base,base|r["changes"])
            if k=="u70":expected["changes"]=base
            assert expected==r,(mode,k)
        assert db[ARM]==db["hcwna"] and db["loose"]["loss"] and db["stale"]["loss"]
        cart[mode]=dict(M["actions"](base,db[ARM]),prior=db["u70"]["errors"],before=db["u70"]["correct"])
    return dict(mosaic=observed,cart=cart)

def run():
    report=dict(source=sources(),**independently())
    build=read("development")
    assert build["artifact_sha256"]==PIN and build["source_bytes"]==build["artifact_bytes"]==899949
    assert build["artifact"]==str(F/"dist/agent.py") and build["compared"]>=112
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
    names="sources layout source map guards stores residuals recheck events own follow mills isolated ledger rail trace rights focused retained matrix replay recorded controls preserve retention keep legacy gates audit".split()
    if len(sys.argv)>1 and not sys.argv[1].startswith("-"):
        u=Path(sys.argv[1])
        for k in names:
            fresh=json.loads((u/(k+".json")).read_bytes())
            assert fresh==prior(k),k
        for k in ("mosaic","orders"):assert json.loads((u/(k+".json")).read_bytes())==read(k)
        assert (u/"team.txt").read_bytes()==(D/"team-Codex.txt").read_bytes()
        assert dict(json.loads((u/"build.json").read_bytes()),artifact=build["artifact"])==build
        assert (u/"arms/hcwnasbt.py").read_bytes()==(F/"agent.py").read_bytes()
    report["verified"]={k:h(standard(prior(k)).encode()) for k in names}
    return report
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(),sort_keys=True,indent=1))
