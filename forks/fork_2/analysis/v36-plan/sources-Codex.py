"""Create every subset of the v36 planning proposal without altering the installed source."""
from itertools import combinations
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
load = lambda name: runpy.run_path(str(HERE/(name+"-Codex.py")))
B, A, S, E, C = map(load, ("baseline","authority","stock","entry","choice"))
OPS = dict(q=A["bounded"], r=A["restart"], s=S["apply"], e=E["apply"], c=C["apply"])
FINAL = "".join(OPS)


def apply(text, operations):
    for key in operations:
        text = OPS[key](text)
    return text


def make(root):
    base = B["control"]()
    room = B["compact"](base)
    trials = dict(base=base)
    for count in range(len(OPS)+1):
        for names in combinations(OPS, count):
            text = apply(room,names)
            assert text == apply(room,reversed(names)), names
            trials["".join(names) or "room"] = text
    data = B["save"](root, trials)
    (root/"v35.py").write_text(base)
    return dict(data, components={}, selected=FINAL)


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),indent=1))
