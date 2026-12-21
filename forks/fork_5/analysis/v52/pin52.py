"""Pin the v51 control and regenerate the selected repeated withdrawal rule."""
from functools import lru_cache
from pathlib import Path
import ast
import hashlib
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
Q = HERE.parent / "v52-plan"
FORK = HERE.parents[1]
ROOT = FORK.parents[1]
PLAN = "92602026f1cf882905e2c6e810bb0bd54013b928"
FREEZE = "01738955805783017ba0f4ecb72bca62a02185cb"
FINAL = "JLKU"
SIZE = 899862
SHA = "1e926356804a231820c3ef875b2824b3327327cf9b05d30cf001bcf47e41db60"
BASE = "1b421fc45aa15f6e573baecb15a74a84614dc8f204d5203ad82919f9bda417b3"
SOURCES = ("agent.py", "dist/agent.py", "agent_v52.py")
CHANGED = ["CatalogNotes.note_changes"]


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
    import final52 as proposal
    assert Path(proposal.__file__).parent == Q
    assert not subprocess.check_output(["git","diff","--name-only",PLAN,"--",str(Q)],cwd=ROOT)
    return proposal


@lru_cache(None)
def approved():
    proposal = planning()
    code = proposal.candidate()
    assert len(code.encode()) == SIZE and SIZE + 89 < 900000 and digest(code.encode()) == SHA
    return code


def check():
    p = planning()
    old = (FORK / "agent_v51.py").read_bytes()
    assert digest(old) == BASE and len(old) == 898792
    results = json.loads((Q/"summary.json").read_bytes())
    assert results["freeze"]==FREEZE and results["selected"]==FINAL
    stages = {"B":results["control"], **results["variants"]}
    methods = p.b.planning().methods
    before = methods(old)
    for arm, expected in stages.items():
        code = p.w.trial(arm)
        compile(code, "<agent>", "exec", dont_inherit=True)
        assert expected == dict(bytes=len(code.encode()),sha256=digest(code.encode()))
        after = methods(code)
        assert before.keys() == after.keys()
        assert sorted(k for k in after if before[k] != after[k]) == ([] if arm=="B" else CHANGED)
        if arm == "B":assert old == code.encode()
        if arm == FINAL:assert code == approved()
    return stages


def implement():
    check()
    inputs = [FORK / p for p in SOURCES[:2]]
    assert all(not p.is_symlink() and digest(p.read_bytes())==BASE for p in inputs)
    assert not any((FORK / ("agent_v52." + ext)).exists() for ext in ("py", "json"))
    inputs[0].write_text(approved())
    assert source("agent.py") == approved()
    print("Source", SIZE, SHA)


if __name__ == "__main__":
    implement()
