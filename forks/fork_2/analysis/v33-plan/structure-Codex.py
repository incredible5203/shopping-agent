"""Verify the frozen baseline, request factorization, call surface and executable scope."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import ast
import difflib
import json
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
TOOLS = runpy.run_path(str(HERE.parent / "v31-build/structure-Codex.py"))
blocks, index, callers, dump = [TOOLS[k] for k in ("blocks", "index", "callers", "dump")]
TARGET = {"Interview.note_reply", "Interview.offer_choices"}
PIN = "1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205"
H = lambda raw: sha256(raw).hexdigest()


def inverse(body):
    expr = "' '.join(self.request.lower().split()).rstrip('.!')"
    assignment = "            brief=" + expr + "\n"
    assert body.count(assignment) == 1 and body.count("brief") == 5
    return body.replace(assignment, "").replace("brief", expr)


def method(text):
    return text[text.index("    def note_reply("):text.index("    def take_heard(")]


def check_shared(before, after):
    assert inverse(method(after)) == method(before)
    assert after.replace(method(after), method(before)) == before


def inventory(tree, node):
    return Counter(dump(n) for n in ast.walk(tree) if isinstance(n, node))


def inspect(root):
    pins = json.loads((HERE / "revised-Codex.json").read_bytes())["trials"]
    raw = {k:(root / (k+".py")).read_bytes() for k in pins}
    for key, data in raw.items():
        assert H(data) == pins[key]["sha256"] and len(data) == pins[key]["bytes"] < 900000
    base, trial = raw["base"], raw["reop"]
    for path in ("agent.py", "dist/agent.py"):
        assert base == subprocess.check_output(["git","show","5cc2794cb:forks/fork_2/"+path],cwd=HERE)
    assert base == (FORK / "agent_v32.py").read_bytes()
    assert H(trial) == PIN and len(trial) == 899995
    for name in ("", "e", "o", "p", "op"):
        check_shared(raw[name or "base"].decode(), raw["r"+name].decode())
    old, new = map(ast.parse, (base, trial))
    a, left, _ = index(old)
    b, right, _ = index(new)
    assert a == b and len(a) == 1282
    assert {k for k in left if dump(left[k]) != dump(right[k])} == TARGET
    sites = {}
    for name in ("note_reply", "offer_choices", "record_spending", "purchase_hold"):
        sites[name] = callers(right, {name})
        assert sites[name] == callers(left, {name})
    def writes(fn):
        return Counter(n.attr for n in ast.walk(fn) if isinstance(n, ast.Attribute)
                       and isinstance(n.ctx, ast.Store) and ast.unparse(n.value) == "self")
    delta = {}
    for key in sorted(TARGET):
        before, after = writes(left[key]), writes(right[key])
        assert not before - after
        delta[key] = dict(after - before)
    assert delta == {"Interview.offer_choices":{}, "Interview.note_reply":{"mandate":1}}
    request = [(name, ast.unparse(n)) for name,fn in right.items() for n in ast.walk(fn)
               if isinstance(n,ast.Assign) and any(ast.unparse(t)=="self.request" for t in n.targets)]
    assert len(request) == 1 and request[0][1] == "self.request = str(self.view.get('query') or '')"
    reply = right["Interview.note_reply"]
    delivery, = [n for n in reply.body if isinstance(n, ast.If) and ast.unparse(n.test) == "not self.reply_failed"]
    found = [n for n in ast.walk(reply) if isinstance(n,ast.Name) and n.id == "brief"]
    assert len(found) == 5 and all(n in set(ast.walk(delivery)) for n in found)
    stored, = [n for n in found if isinstance(n.ctx, ast.Store)]
    assert all(n.lineno > stored.lineno for n in found if isinstance(n.ctx, ast.Load))
    counts = {}
    for label, kind in (("imports", (ast.Import,ast.ImportFrom)), ("formatted", ast.JoinedStr)):
        source = inventory(old, kind)
        assert source == inventory(new, kind)
        counts[label] = sum(source.values())
    for key in TARGET:
        right[key].body = left[key].body
    assert dump(old) == dump(new)
    original, built = map(blocks, (base, trial))
    changed = sorted(k for k in original if original[k] != built[k])
    assert original.keys() == built.keys() and set(changed) == TARGET
    lines, revised = base.splitlines(True), trial.splitlines(True)
    edits = [r for r in difflib.SequenceMatcher(None, lines, revised, autojunk=False).get_opcodes() if r[0] != "equal"]
    changes = [dict(first=m+1, last=n, delta=len(b"".join(revised[m:n]))-len(b"".join(lines[i:j])))
               for _,i,j,m,n in edits]
    for _,i,j,m,n in reversed(edits):
        revised[m:n] = lines[i:j]
    assert b"".join(revised) == base and sum(r["delta"] for r in changes) == 178
    caught = []
    for label, old_part, new_part in (("case lost", "brief=' '.join(self.request.lower()", "brief=' '.join(self.request"),
                                    ("wrong request", "brief) and all(", "instruction) and all("),
                                    ("eager outside delivery", "            brief=", "        brief=")):
        altered = raw["r"].decode().replace(old_part, new_part, 1)
        try:
            check_shared(base.decode(), altered)
        except AssertionError:
            caught.append(label)
    assert len(caught) == 3
    return dict(control=H(base), candidate=PIN, signatures=len(a), **counts, compiled=len(built), changed=changed,
                calls=sites, writes=delta, request=request, edits=changes, rejected=caught)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(inspect(Path(sys.argv[1])), indent=1))
