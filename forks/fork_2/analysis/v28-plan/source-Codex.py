"""Materialize only disposable single and combined trials from the exact frozen source."""
from hashlib import sha256
from pathlib import Path
import ast
import json
import runpy
import sys


HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
FROZEN = FORK / "agent_v27.py"
PIN = "0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940"
S = runpy.run_path(str(HERE.parent/"v27-plan/space-Codex.py"))
snapshot = S["snapshot"]


def source():
    text = FROZEN.read_text()
    assert snapshot(text) == dict(sha256=PIN, bytes=899961, room=38)
    assert json.loads(FROZEN.with_suffix(".json").read_bytes())["artifact"]["sha256"] == PIN
    return text


def reserve(text, mode):
    guards = S["GUARDS"]["shapes"]
    guards.clear()
    if "d" in mode:
        guards["_is_dict"] = "dict"
    if "t" in mode:
        guards["_is_text"] = "str"
    if guards:
        return S["extract"](text, "shapes")
    return text, {}


def materialize(work, labels, initial=False):
    base = source()
    assert all((FORK / p).read_text() == base for p in ("agent.py", "dist/agent.py"))
    work.mkdir(parents=True, exist_ok=False)
    known = {}
    trial = {}
    for label in labels:
        modes, _, changes = label.partition("_")
        assert modes in ("raw","d","t","dt")
        text, sites = reserve(base, modes)
        known[modes] = sites
        ops = []
        for letter in changes:
            filename, fn = {"s":("range","flat"), "c":("choice","select"), "p":("choice","trial"), "a":("authority","trial"),
                            "b":("basket","trial"), "r":("range","trial"), "u":("range","wide")}[letter]
            op = runpy.run_path(str(HERE/(filename+"-Codex.py")))["initial" if initial and letter=="a" else fn]
            ops.append(op)
            text = op(text)
        back = reserve(base, modes)[0]
        for op in reversed(ops):
            back = op(back)
        assert text == back, label
        compile(text, label, "exec")
        assert [ast.dump(t) for t in ast.walk(ast.parse(base)) if isinstance(t, ast.JoinedStr)] == [
            ast.dump(t) for t in ast.walk(ast.parse(text)) if isinstance(t, ast.JoinedStr)]
        assert [k for k in S["SIG"](text) if k[0] not in sites] == S["SIG"](base)
        path = work/(label+".py")
        path.write_text(text)
        trial[label] = snapshot(text)
    types = None
    if "dt" in labels:
        module = runpy.run_path(str(HERE.parent/"v27-build/independent-Codex.py"))["F"]["load"](str(work/"dt.py"))[0]
        types = S["cases"](vars(module))
    return dict(control=snapshot(base),sites=known,type_probes=types,formatted_strings_equal=True,
                original_signatures=len(S["SIG"](base)),extraction_reversible=True,
                behavioral_order_independent=True,trials=trial)


if __name__ == "__main__":
    initial = "--initial" in sys.argv
    if initial:
        sys.argv.remove("--initial")
    print(json.dumps(materialize(Path(sys.argv[1]),sys.argv[2:],initial),indent=2))
