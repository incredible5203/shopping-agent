"""Generate admitted subsets using the frozen v34 input and no production edits."""
from hashlib import sha256
from pathlib import Path
from itertools import combinations
import json,runpy,sys

HERE=Path(__file__).resolve().parent
load=lambda n:runpy.run_path(str(HERE/(n+"-Codex.py")))
A,E,C,S=map(load,("conditions","entry","choice","stock-veto"))
PLAN=HERE.parent/"v34-plan"
SELECTED="qasec"
OPS=dict(q=A["quote"],a=lambda t:A["retain"](t,"turns"),s=S["apply"],e=E["pending"],c=C["apply"])


def apply(text,keys):
    for k in keys:
        if k=="a" and E["AT"] in text and "if scoped and not topic and len(self.items)==1 and (m:=" in text:
            # Adjacent insertion point. Compose the two edits in a fixed source order.
            anchor=next(line for line in text.splitlines(True) if line.startswith("            if scoped and not topic and len(self.items)==1 and (m:="))
            text=A["retain"](text,"turns",anchor)
        else:
            text=OPS[k](text)
    return text


def make(path,root):
    raw=A["control"](path)
    room=A["CAPACITY"]["compact"](raw,5)
    assert len(room.encode())==897556
    trial={"base":raw}
    for size in range(6):
        for names in combinations(SELECTED,size):
            src=apply(room,names)
            assert src==apply(room,reversed(names))
            trial["".join(names) or "room"]=src
    out=A["save"](root,trial)
    assert out[SELECTED]["sha256"]=="23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e"
    (root/"v34.py").write_text(raw)
    return dict(control=A["PIN"],selected=SELECTED,trials=out,components={})


if __name__=="__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(make(*map(Path,sys.argv[1:])),indent=1))
