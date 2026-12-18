"""Reproduce the v35-plan stock studies, replacing the joint trial with the installed distribution."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PLAN = HERE.parent / "v35-plan"
PREVIOUS = FORK / "agent_v34.py"
SOURCE = FORK / "agent.py"
DIST = FORK / "dist/agent.py"
PINS = {
    "base":dict(bytes=899816, sha256="8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25"),
    "qasec":dict(bytes=899314, sha256="23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e"),
}


def pin(raw):
    return dict(bytes=len(raw), sha256=sha256(raw).hexdigest())


def check_pair():
    assert pin(PREVIOUS.read_bytes())==PINS["base"]
    assert pin(DIST.read_bytes())==PINS["qasec"]
    assert SOURCE.read_bytes()==DIST.read_bytes()


def replay(root):
    assert pin(PREVIOUS.read_bytes())==PINS["base"]
    assert json.loads((PLAN / "stock-joint-Codex.json").read_bytes())==PINS
    matches={}
    def compare(result,script,*args):
        path=PLAN / ("stock"+script+"-Codex.py")
        ref=PLAN / ("stock"+result+"-Codex.json")
        raw=subprocess.check_output([sys.executable,"-IB",str(path),*map(str,args)])
        assert raw==ref.read_bytes(), (ref.name,pin(raw))
        matches[ref.name]=pin(raw)
        print("matched",ref.name,file=sys.stderr,flush=True)
    arms,joint=root/"arms",root/"joint"
    def select(names):
        return [arms / (a+".py") for a in names.split()]
    compare("","",arms,PREVIOUS)
    compare("-stores","-stores",*select("base bec room b e c be bc ec broad stale sticky"))
    compare("-past","-past",*select("base bec b e c be bc ec"))
    compare("-controls","-controls",*select("base bec b e c"))
    compare("-veto","-veto",arms)
    for name in ("-stores","-past","-controls"):
        compare("-veto"+name,name,*select("base plus"))
    for name in ("-trace","-entry"):
        compare(name,name,*select("base plus"))
    compare("-factor","-factor",arms)
    compare("-joint","-joint",PREVIOUS,joint)
    check_pair()
    samples=[joint/(name+".py") for name in ("base","qasec")]
    for path,actual in zip(samples,(PREVIOUS,DIST)):
        assert path.read_bytes()==actual.read_bytes()
        path.unlink()
        shutil.copyfile(actual,path)
        assert pin(path.read_bytes())==PINS[path.stem]
    for name in ("-stores","-past","-controls","-entry"):
        compare("-joint"+name,name,*samples)
    compare("-joint-veto","-veto",arms,samples[-1])
    compare("-audit","-audit")
    assert len(matches)==18
    check_pair()
    assert all(pin(p.read_bytes())==PINS[p.stem] for p in samples)
    return dict(pins=PINS,installed_pair_identical=True,reports=matches,
                joint_replay_input="dist/agent.py copied as qasec.py",matched=len(matches))


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    with TemporaryDirectory() as work:
        print(json.dumps(replay(Path(work)),sort_keys=True,indent=1))
