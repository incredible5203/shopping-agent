"""Generate and pin factorial v32 trials on disposable copies."""
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json, runpy, sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
SOURCE=runpy.run_path(str(HERE/"offer-Codex.py"))
PIN=SOURCE["PIN"]
OPS={"d":"deny","t":"term","o":"offer","s":"stock"}


def base():
    raw=SOURCE["source"]()
    ref=json.loads((HERE.parent/"v31-plan/sources-Codex.json").read_bytes())["trials"]["dpt"]
    assert sha256(raw.encode()).hexdigest()==ref["sha256"]==PIN
    assert len(raw.encode())==ref["bytes"]
    return raw


def generate(root,screen=False):
    root.mkdir(exist_ok=False,parents=True)
    source=base()
    intake=runpy.run_path(str(HERE/"intake-Codex.py"))
    inputs={k:intake[v] if k in "dt" else runpy.run_path(str(HERE/(v+"-Codex.py")))["trial"] for k,v in OPS.items()}
    def apply(keys):
        out=source
        for key in keys:out=inputs[key](out)
        if not screen and intake["NEW"] in out:out=intake["qualify"](out)
        return out
    manifest={}
    for n in range(len(inputs)+1):
        for keys in combinations(inputs,n):
            key="".join(keys) or "base"
            text=apply(keys)
            assert text==apply(reversed(keys))
            raw=text.encode()
            assert len(raw)<900000
            compile(text,"<scratch>","exec")
            manifest[key]=dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),room=899999-len(raw))
            (root/(key+".py")).write_bytes(raw)
    assert len(set(m["sha256"] for m in manifest.values()))==len(manifest)
    return dict(control=PIN,operations=OPS,reverse_equal=True,trials=manifest)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(generate(Path(sys.argv[1]),"--screen" in sys.argv),indent=1))
