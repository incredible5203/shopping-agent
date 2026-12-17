"""Pin the narrower post-cancellation reader and factor a repeated immutable input."""
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE / "sources-Codex.py"))
C = S["CART"]
PIN = S["PIN"]
EXPR = "' '.join(self.request.lower().split()).rstrip('.!')"
ANCHOR = "            instruction=' '.join(words.lower().split()).rstrip('.!')"


def share(text):
    start = text.index("    def note_reply(")
    end = text.index("    def take_heard(", start)
    body = text[start:end]
    assert body.count(EXPR) == 4 and "brief" not in body and body.count(ANCHOR) == 1
    revised = body.replace(EXPR, "brief").replace(ANCHOR, ANCHOR + "\n            brief=" + EXPR)
    assert len(body) - len(revised) == 114
    return text[:start] + revised + text[end:]


def carry(text):
    old = "elif limit=='stop':self.mandate=limit"
    return C["replace"](C["carry"](text), old, old.replace("':", "' and ('stock',1) in self.order_events:"))


OPS = dict(r=share, e=carry, o=S["CHOICE"]["trial"], p=C["preference"])


def generate(root):
    root.mkdir(exist_ok=False, parents=True)
    raw = C["source"]()
    assert raw == (HERE.parents[1] / "agent_v32.py").read_text()
    def apply(steps):
        text = raw
        for key in steps:
            text = OPS[key](text)
        return text.encode("utf8")
    trials, excluded = {}, {}
    for n in range(5):
        for keys in combinations(OPS, n):
            code = apply(keys)
            assert code == apply(reversed(keys))
            name = "".join(keys) or "base"
            pin = dict(sha256=sha256(code).hexdigest(), bytes=len(code), room=899999-len(code))
            if len(code) >= 900000:
                excluded[name] = pin
                continue
            compile(code, "<test>", "exec")
            (root / (name + ".py")).write_bytes(code)
            trials[name] = pin
    return dict(control=PIN, reverse_equal=True, trials=trials, over_limit=excluded)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(generate(Path(sys.argv[1])), indent=1))
