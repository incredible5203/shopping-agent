"""Generate and pin factorial v31 trials on disposable copies."""
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json, runpy, subprocess, sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PIN="ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647"
OPS={"d":"denial","p":"property","t":"terms","r":"recovery"}


def base():
    raw=(FORK/"agent_v30.py").read_bytes()
    assert len(raw)==896335 and sha256(raw).hexdigest()==PIN
    assert raw==subprocess.check_output(["git","show","2f6aaac8b:forks/fork_2/agent.py"],cwd=FORK)
    assert raw==subprocess.check_output(["git","show","2f6aaac8b:forks/fork_2/dist/agent.py"],cwd=FORK)
    return raw.decode()


def generate(root):
    root.mkdir(exist_ok=False,parents=True)
    source=base()
    inputs={k:runpy.run_path(str(HERE/(v+"-Codex.py")))["trial"] for k,v in OPS.items()}
    def apply(keys):
        out=source
        for key in keys:out=inputs[key](out)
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
    print(json.dumps(generate(Path(sys.argv[1])),indent=1))
