"""Pin the v50 control and reconstruct the two approved v51 changes independently."""
from functools import lru_cache
from pathlib import Path
import ast
import hashlib
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
Q = HERE.parent / "v51-plan"
FORK = HERE.parents[1]
ROOT = FORK.parents[1]
PLAN = "ec6f9e884a98b0085db3da3887f8e0013a567ecc"
FREEZE = "81987107e8cd9e4522ddbb29dbbb1800b8bb45b8"
FINAL = "MEF"
SIZE = 898792
SHA = "1b421fc45aa15f6e573baecb15a74a84614dc8f204d5203ad82919f9bda417b3"
BASE = "d08a301f81d3b2baf0de9ceb72dcec2aa9645e593fa029877416ab2298be16f2"
SOURCES = ("agent.py", "dist/agent.py", "agent_v51.py")
CHANGED = ["Interview.hear_answer", "Request.split_ends"]


def digest(b):
    return hashlib.sha256(b).hexdigest()


def source(name):
    path = FORK / name
    assert name in SOURCES and not path.is_symlink()
    raw = path.read_bytes()
    assert len(raw) == SIZE < 900000 and digest(raw) == SHA
    return raw.decode()


@lru_cache(None)
def planning():
    assert __debug__ and Path.cwd() == ROOT
    sys.path.insert(0,str(Q))
    import transfer51 as proposal
    assert Path(proposal.__file__).parent == Q
    assert not subprocess.check_output(["git","diff","--name-only",PLAN,"--",str(Q)],cwd=ROOT)
    return proposal


@lru_cache(None)
def approved():
    proposal = planning()
    code = proposal.trial(FINAL)
    assert len(code.encode()) == SIZE and SIZE + 89 < 900000 and digest(code.encode()) == SHA
    return code


def check():
    p = planning()
    old = (FORK / "agent_v50.py").read_bytes()
    assert digest(old) == BASE and len(old) == 898258
    stages = json.loads((Q/"combined.json").read_bytes())
    methods = p.methods(old)
    for arm, changed in (("B",[]), ("M",CHANGED[1:]), ("EF",CHANGED[:1]), (FINAL,CHANGED)):
        code = p.trial(arm)
        compile(code, "<agent>", "exec", dont_inherit=True)
        assert stages[arm] == dict(bytes=len(code.encode()),sha256=digest(code.encode()))
        after = p.methods(code)
        assert methods.keys() == after.keys()
        assert sorted(k for k in methods if methods[k] != after[k]) == changed
        if arm == "B":
            assert old == code.encode()
    assert code == approved()
    return stages


def implement():
    check()
    inputs = [FORK / p for p in SOURCES[:2]]
    assert all(not p.is_symlink() and digest(p.read_bytes())==BASE for p in inputs)
    assert not any((FORK / ("agent_v51." + ext)).exists() for ext in ("py", "json"))
    inputs[0].write_text(approved())
    assert source("agent.py") == approved()
    print("Source", SIZE, SHA)


if __name__ == "__main__":
    implement()
