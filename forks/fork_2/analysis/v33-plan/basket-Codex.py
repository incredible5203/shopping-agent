"""Disposable owner-first and property-first comparisons with a layout-only control."""
from hashlib import sha256
from pathlib import Path
import ast
import json
import re
import subprocess

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = "1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c"
FROZEN = "ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647"
ANCHOR = "        self.lanes = lanes\n"
OPEN = """        if len(self.items)>1 and self.msgs_free()<len(self.items) and not self.process:
            varied={(self.owner_of(c),k) for c,k,_,v in self.key_table() if len(v)>1}
"""
OWNER = """            self.plan_order=sorted(dict.fromkeys(self.plan_order+list(lanes)),key=lambda n:not any((n,_words(k)) in varied for k in lanes.get(n,())))
"""
FIELD = """            for n,labels in lanes.items():
                labels.sort(key=lambda k:(n,_words(k)) not in varied)
"""


def source():
    def git(k):
        return subprocess.check_output(["git", "show", "5cc2794cb:forks/fork_2/" + k], cwd=HERE)
    data = git("agent.py")
    assert data == git("dist/agent.py") and len(data) == 899817 and sha256(data).hexdigest() == PIN
    assert sha256((FORK / "agent_v30.py").read_bytes()).hexdigest() == FROZEN
    if (FORK / "agent_v32.py").is_file():
        assert (FORK / "agent_v32.py").read_bytes() == data
        assert json.loads((FORK / "agent_v32.json").read_bytes())["artifact"]["sha256"] == PIN
    return data.decode()


def bodies():
    text = source()
    compact, count = re.subn(r"\n\n(?=    (?:def |@))", "\n", text, 400)
    assert count == 400 and ast.dump(ast.parse(text)) == ast.dump(ast.parse(compact))
    assert compact.count(ANCHOR) == 1
    bodies = dict(base=text, layout=compact)
    for k, body in (("owner", OWNER), ("field", FIELD), ("both", OWNER + FIELD)):
        bodies[k] = compact.replace(ANCHOR, OPEN + body + ANCHOR)
    for value in bodies.values():
        assert len(value.encode()) < 900000
        compile(value, "<disposable>", "exec")
    return bodies


def pins(codes):
    return {k: dict(bytes=len(v.encode()), sha256=sha256(v.encode()).hexdigest()) for k, v in codes.items()}
