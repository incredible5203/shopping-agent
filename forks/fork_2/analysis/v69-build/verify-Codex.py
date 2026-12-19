"""Verify the frozen decision, the fresh reports and the independent purchase histories."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,json,subprocess
D=Path(__file__).resolve().parent
F=Path("forks/fork_2")
A=F/"analysis"
P=A/"v69-plan"
M=runpy.run_path(str(P/"audit-Codex.py"))
PIN=M["PIN"]
read=lambda name,d=D:json.loads((d/(name+"-Codex.json")).read_bytes())
prior=lambda name:read(name,P)
h=lambda data:sha256(data).hexdigest()
standard=lambda obj:json.dumps(obj,sort_keys=True)
REF="9429166f35570d4f60199440e5df23967ed68ed5"
ARM="htcbyn"

def sources():
    git=lambda *a:subprocess.check_output(["git","--no-optional-locks",*a])
    files=[s.split("\t")[1] for s in git("ls-tree","-r",REF,"--",str(P),str(F/"update-plan-agent-v69-Codex-2026-12-19.md")).decode().splitlines()]
    assert len(files)==57
    assert git("hash-object","--",*files).decode().splitlines()==[s.split()[2] for s in git("ls-tree","-r",REF,"--",str(P),str(F/"update-plan-agent-v69-Codex-2026-12-19.md")).decode().splitlines()]
    old=(F/"agent_v68.py").read_bytes()
    assert git("show",REF+":"+str(F/"agent.py"))==old==git("show",REF+":"+str(F/"dist/agent.py"))
    T=runpy.run_path(str(P/"trials-Codex.py"))
    text=T["build"](old.decode(),ARM)
    assert h(text.encode())==PIN and len(text.encode())==899931
    if "--working" in sys.argv:
        assert (F/"dist/agent.py").read_bytes()==(F/"agent.py").read_bytes()==text.encode()
    if (F/"agent_v69.py").exists():
        assert (F/"agent_v69.py").read_bytes()==text.encode()
        assert json.loads((F/"agent_v69.json").read_bytes())["artifact"]==dict(bytes=899931,sha256=PIN)
        assert json.loads((F/"dist/gate-v69.json").read_bytes())==read("development")
    return dict(plan=REF,files=len(files),**prior("source"))

def independently():
    fresh=read("fountain")
    assert fresh["mixed"]==["u68",ARM] and fresh["shelves"]==65
    db=fresh["programs"]
    base=db["u68"]["changes"]
    for k,rec in db.items():
        M["compare"](base,rec,k=="u68",k==ARM)
    observed={k:entry["by"]["total"] for k,entry in db.items()}
    cart={}
    for mode,db in read("orders").items():
        base=db["u68"]["changes"]
        for k,r in db.items():
            expected=M["M"]["compare"](base,base|r["changes"])
            if k=="u68":expected["changes"]=base
            assert expected==r,(mode,k)
        assert db[ARM]==db["htc"]
        cart[mode]=M["actions"](base,db[ARM])
    return dict(fountain=observed,cart=cart)

def run():
    report=dict(source=sources(),**independently())
    build=read("development")
    assert build["artifact_sha256"]==PIN and build["source_bytes"]==build["artifact_bytes"]==899931
    assert build["artifact"]==str(F/"dist/agent.py") and build["compared"]>=109
    assert build["ok"] and build["similarity_ok"] and build["size_ok"] and build["agent_main"]
    assert all(not build[k] for k in ("security_faults","identity_findings","explanatory_text","team_identity"))
    members=(D/"team-Codex.txt").read_text().splitlines()
    assert members[0].startswith("artifact "+PIN+" ") and members[0].endswith("354 354") and members[-1]=="worst 0"
    assert all(line.endswith(" 0 0") for line in members[1:-1])
    assert prior("gates")==read("gates") and read("gates")["current_passed"]==49
    report.update(current=49,compared=build["compared"],release=False)
    names="sources layout source map guards words variants stores residuals recheck alternate music trace panels permissions rail rights retained matrix replay recorded controls preserve retention keep legacy".split()
    if len(sys.argv)>1 and not sys.argv[1].startswith("-"):
        u=Path(sys.argv[1])
        for k in names:
            fresh=json.loads((u/(k+".json")).read_bytes())
            assert fresh==prior(k),k
        assert (u/"arms/htcbyn.py").read_bytes()==(F/"agent.py").read_bytes()
    report["verified"]={k:h(standard(prior(k)).encode()) for k in names}
    return report
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(),sort_keys=True,indent=1))
