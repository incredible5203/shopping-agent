"""Byte-check the retained planning outputs, substituting the installed distribution for the joint source."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent/"v35-plan"
FORK = HERE.parents[1]
FROZEN = FORK/"agent_v34.py"
ACTIVE = FORK/"dist/agent.py"
PIN34 = "8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25"
PIN35 = "23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e"


def pin(file):
    raw = file.read_bytes()
    return dict(bytes=len(raw),sha256=sha256(raw).hexdigest())


def controls():
    assert pin(FROZEN) == dict(bytes=899816,sha256=PIN34)
    assert json.loads(FROZEN.with_suffix(".json").read_bytes())["artifact"] == pin(FROZEN)
    assert pin(ACTIVE) == dict(bytes=899314,sha256=PIN35)
    assert ACTIVE.read_bytes()==(FORK/"agent.py").read_bytes()


def replay():
    reports={}
    def run(name,*args):
        return subprocess.check_output([sys.executable,"-IB",str(PLAN/(name+"-Codex.py")),*map(str,args)])
    def verify(output,report):
        target=PLAN/(report+"-Codex.json")
        assert output==target.read_bytes(),report
        reports[report]=pin(target)
    with TemporaryDirectory() as work:
        root=Path(work)
        verify(run("stock-joint",FROZEN,root/"planned"),"stock-joint")
        verify(run("choice-panel","--control",FROZEN,"--workers","2"),"choice-panel")
        verify(run("choice-owners","--control",FROZEN),"choice-owners")
        controls()
        chosen=root/"qasec.py"
        chosen.write_bytes(ACTIVE.read_bytes())
        assert chosen.read_bytes()==(root/"planned"/"qasec.py").read_bytes()
        panel=run("choice-panel","--control",FROZEN,"--workers","2",chosen)
        owners=run("choice-owners","--control",FROZEN,chosen)
        verify(panel,"choice-joint")
        verify(owners,"choice-owners-joint")
        (root/"panel.json").write_bytes(panel)
        (root/"owners.json").write_bytes(owners)
        summary=run("choice-audit","--control",FROZEN,"--panel",root/"panel.json","--owners",root/"owners.json")
        controls()
        assert chosen.read_bytes()==ACTIVE.read_bytes()
        return dict(v34=pin(FROZEN),v35=pin(ACTIVE),verified=reports,summary=summary.decode().splitlines())


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(replay(),indent=1))
