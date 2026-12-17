"""Generate single-owner and combined temporary variants from the pinned v32 source."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
CART, CHOICE = [runpy.run_path(str(HERE / (stem + "-Codex.py"))) for stem in ("cart", "choice")]
PIN = CART["PIN"]
OPS = {"c": CART["trial"], "o": CHOICE["trial"]}


def generate(root, extended=False):
    root.mkdir(exist_ok=False, parents=True)
    raw = CART["source"]()
    assert raw == CHOICE["source"]()
    ops = dict(OPS, p=CART["preference"])
    def apply(steps):
        text = raw
        for key in steps:
            text = ops[key](text)
        return text.encode("utf8")
    trials = {}
    keys = ("", "c", "o", "co")
    for key in keys + (tuple(k + "p" for k in keys) if extended else ()):
        code = apply(key)
        assert code == apply(reversed(key)) and len(code) < 900000
        name = key or "base"
        compile(code, "<trial>", "exec")
        (root / (name + ".py")).write_bytes(code)
        trials[name] = dict(sha256=sha256(code).hexdigest(), bytes=len(code), room=899999-len(code))
    assert trials["base"]["sha256"] == PIN
    return dict(control=PIN, reverse_equal=True, trials=trials)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(generate(Path(sys.argv[1]), "--extended" in sys.argv), indent=1))
