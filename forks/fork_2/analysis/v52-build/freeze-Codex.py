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
    assert not any((F/name).exists() for name in ("agent_v52.py","agent_v52.json","dist/gate-v52.json"))
    assert max(int(t.stem[7:]) for t in F.glob("agent_v*.py") if t.stem[7:].isdigit())==51
    BF["use_line"]("fork_2")
    gate=F/"dist/gate-v52.json"
    with gate.open("xb") as out:out.write(data)
    BF["freeze"](report,Namespace(json=gate,version=52,label="U53. Respect payment vetoes on a sole total notice and close exhausted local holds. Evaluation only."))
    assert current==(F/"agent_v52.py").read_bytes()
    CHECK["snapshot"]()


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main(Path(sys.argv[1]))
