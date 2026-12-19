"""Invoke the standard fork builder twice on the installed source with content-keyed peers."""
from pathlib import Path
import runpy,gc,sys,json,subprocess
A=Path("forks/fork_2/analysis")
B=runpy.run_path(str(A/"v59-build/builder-Codex.py"))
PIN="3d3b9d4cd9d2911ea6c7d368cac646b8754c6d6c83a0d23b2493af6f931bb51a"
F=A.parent


def installed(folder):
    assert B["digest"](F/"agent.py")==PIN
    subprocess.run([sys.executable,"-IB",A/"v59-build/builder-Codex.py",folder,"--prepare"],check=True)
    gc.disable()
    try:B["check"](folder,F/"agent.py",True)
    finally:gc.enable()


def freeze(folder):
    assert B["digest"](F/"agent.py")==B["digest"](F/"dist/agent.py")==PIN
    assert not (F/"agent_v65.py").exists() and not (F/"agent_v65.json").exists()
    p=F/"dist/gate-v65.json"
    assert not p.exists()
    dev=json.loads((folder.parent/"development.json").read_bytes())
    gate=json.loads((folder.parent/"checked-freeze.json").read_bytes())
    for report in (dev,gate):
        assert report["ok"] and report["artifact_sha256"]==PIN and report["artifact_bytes"]==899886
    assert (folder.parent/"verified-implementation").read_text().strip()==PIN
    script=B["B"]
    script["use_line"]("fork_2")
    from argparse import Namespace
    p.write_text(json.dumps(gate,indent=1)+"\n")
    script["freeze"](gate,Namespace(json=p,label="U66. Withhold final sign-off after a courtesy veto or a questioning acknowledgement. Evaluation only.",version=None))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    (freeze if "--freeze" in sys.argv else installed)(Path(sys.argv[1]))
