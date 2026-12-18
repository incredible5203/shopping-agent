"""Refresh existing offline comparisons with the committed v35 control."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"v35-plan"
PREV = runpy.run_path(str(OLD/"checks-Codex.py"))
PIN = runpy.run_path(str(HERE/"baseline-Codex.py"))["PIN"]


def group(job):
    return PREV["run"].__globals__["original"](job)


def eval_group(job):
    return PREV["run"].__globals__["matrix"]["execute"](job)


def read(name):
    if name == "paired":
        return json.loads((OLD/"paired-Codex.json").read_bytes())
    # The v35 development comparison had zero changes to any original matrix
    # signature or preservation group. Keep those original oracles in force.
    return PREV["read"](name)


def run(mode, root, manifest, *args):
    pins = json.loads(manifest.read_bytes())
    assert pins["control"] == PIN
    assert sha256((root/"base.py").read_bytes()).hexdigest() == PIN
    previous = json.loads((OLD/"matrix-Codex.json").read_bytes())["arms"]["qasec"]
    assert previous["sha256"] == PIN and not previous["changes"]
    if mode == "matrix":
        # The previous runner reserves the filename v34.py for the control slot.
        alias = root/"v34.py"
        assert not alias.exists() or alias.read_bytes() == (root/"base.py").read_bytes()
        alias.write_bytes((root/"base.py").read_bytes())
    PREV["run"].__globals__.update(PIN=PIN, SELECTED=pins["selected"], read=read,
                                   group=group, eval_group=eval_group)
    return PREV["run"](mode,root,pins,*args)


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(run(sys.argv[1],Path(sys.argv[2]).resolve(),Path(sys.argv[3]),*sys.argv[4:]),indent=1))
