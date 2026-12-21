"""Reproduce the exact trial from its unmodified v49 inputs, even after installation."""
from pathlib import Path
from functools import lru_cache
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
Q = HERE.parent / "v50-race60"
FORK = HERE.parents[1]
ROOT = FORK.parents[1]
PLAN = "2fb4dc61ac9203ef9d0e5794967d8c42086bf258"
FREEZE = "a71c44cc9e17c809d321b65f74c0ac0e4e8ff8e4"
FINAL = "CNDRIVK"
SIZE = 898258
SHA = "d08a301f81d3b2baf0de9ceb72dcec2aa9645e593fa029877416ab2298be16f2"
BASE = "380469f8318a3c20593c95659a2346300ebdf0016061d822182d9d2a5d813873"
SOURCES = ("agent.py", "dist/agent.py", "agent_v50.py")
CHANGED = ["Request.closing_pair", "Request.explicit_duties", "Request.split_ends", "Runtime.dispatch_issue", "Runtime.note_seen"]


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
    summary = Q / "summary.json"
    assert summary.read_bytes() == subprocess.check_output(["git", "show", f"{PLAN}:{summary.relative_to(ROOT)}"])
    record = json.loads(summary.read_bytes())
    assert record["selected"] == FINAL
    for name, h in record["inputs"].items():
        assert digest((ROOT / name).read_bytes()) == h, name
    old = (FORK / "agent_v49.py").read_bytes()
    assert digest(old) == BASE and len(old) == 899114
    # The original generator checks both working copies at import time.
    with tempfile.TemporaryDirectory() as d:
        line = Path(d) / "forks/fork_5"
        generator = line / "analysis/v50-race60/trial60.py"
        generator.parent.mkdir(parents=True)
        generator.write_bytes((Q / generator.name).read_bytes())
        (line / "dist").mkdir()
        for name in SOURCES[:2]:
            (line / name).write_bytes(old)
        sys.path.insert(0, str(ROOT / "winners/research/race60-Codex_jasmine"))
        spec = importlib.util.spec_from_file_location("trial60", generator)
        study = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(study)
    study.HERE, study.FORK, study.J = Q, FORK, Path(study.store.__file__).parent
    assert study.BASE.encode() == old and study.FINAL == FINAL
    assert Path(study.store.__file__) == ROOT / "winners/research/race60-Codex_jasmine/transfer_jasmine.py"
    return study


def approved():
    from correction50 import revise
    text = revise(planning())
    raw = text.encode()
    assert len(raw) == SIZE and len(raw) + 89 < 900000 and digest(raw) == SHA
    return text


def implement():
    from correction50 import revise
    code = approved()
    inputs = [FORK / p for p in SOURCES[:2]]
    assert all(not p.is_symlink() for p in inputs)
    assert inputs[0].read_bytes() == inputs[1].read_bytes()
    assert inputs[0].read_text() in (planning().BASE, planning().trial(FINAL), revise(planning(), "PNAL"))
    assert not any((FORK / ("agent_v50." + ext)).exists() for ext in ("py", "json"))
    compile(code, "<agent>", "exec", dont_inherit=True)
    (FORK / "agent.py").write_text(code)
    assert source("agent.py") == code
    print("Source", SIZE, SHA)


if __name__ == "__main__":
    implement()
