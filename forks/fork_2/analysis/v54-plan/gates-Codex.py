"""Run established offline checks without writing to a working source, build or baseline."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OLD = Path("forks/fork_2/analysis")
V = runpy.run_path(str(OLD/"v26-plan/verification-Codex.py"))
G = OLD/"v25-build"


def gates(source, scratch, paid):
    scratch.mkdir(parents=True,exist_ok=False)
    pin = sha256(source.read_bytes()).hexdigest()
    def check(name, runner, *args):
        with (scratch/name).open("xb") as file:
            subprocess.run([sys.executable,"-IB",runner,source,*args],stdout=file,check=True)
    check("rev-checks.json", OLD/"v24-build/verify.py",scratch/"logs","--workers","4")
    check("rev-duties.json", G/"duties.py","--records",paid,"--require")
    check("rev-holds.json", G/"local_tests.py")
    check("rev-ind.json", G/"independent.py")
    check("transport.txt", G/"transport.py")
    assert (scratch/"transport.txt").read_bytes()==(OLD/"v26-build/transport-Codex.txt").read_bytes()
    # The separate fingerprint runner has already called the original team checker.
    (scratch/"team.txt").write_bytes((source.parent.parent/"team.txt").read_bytes())
    team = (scratch/"team.txt").read_text().splitlines()
    assert team[0].startswith("artifact "+pin+" ") and team[-1]=="worst 0"
    assert sha256(source.read_bytes()).hexdigest()==pin
    return dict(V["verify"](source,scratch/"rev"),transport_equal=True,team=[team[0],team[-1]])


if __name__=="__main__":
    print(json.dumps(gates(*(Path(arg).resolve() for arg in sys.argv[1:])),indent=2))
