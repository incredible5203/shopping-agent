"""Write the next version through build_fork.freeze after checking the refreshed comparison."""
from argparse import Namespace
from pathlib import Path
import json,runpy,subprocess,sys

HERE=Path(__file__).resolve().parent
F=Path("forks/fork_2")
BF=runpy.run_path("forks/fork_1/build_fork.py")
CHECK=runpy.run_path(str(HERE/"audit-Codex.py"))


def main(work):
    current=(F/"agent.py").read_bytes()
    assert CHECK["digest"](current)==CHECK["PIN"]
    assert current==(F/"dist/agent.py").read_bytes()
    for path in ("agent.py","dist/agent.py"):
        assert subprocess.check_output(["git","show","HEAD:"+str(F/path)])==current
    assert (work/"verified-implementation").read_bytes()==(HERE/"audit-Codex.json").read_bytes()
    data=(work/"checked-freeze.json").read_bytes()
    report=json.loads(data)
    CHECK["builder"](report)
    assert (HERE/"gates-Codex.json").read_bytes()==(work/"gates.json").read_bytes()
    assert report["compared"]>=CHECK["read"]("development")["compared"]
    assert not any((F/name).exists() for name in ("agent_v58.py","agent_v58.json","dist/gate-v58.json"))
    assert max(int(t.stem[7:]) for t in F.glob("agent_v*.py") if t.stem[7:].isdigit())==57
    BF["use_line"]("fork_2")
    gate=F/"dist/gate-v58.json"
    with gate.open("xb") as out:out.write(data)
    BF["freeze"](report,Namespace(json=gate,version=58,label="U59. Retain preparation and approval ceilings and honor timed customer payment. Evaluation only."))
    assert current==(F/"agent_v58.py").read_bytes()
    CHECK["snapshot"]()


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main(Path(sys.argv[1]))
