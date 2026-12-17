"""Rebuild experimental sources from frozen inputs without touching the distribution."""
from hashlib import sha256
from pathlib import Path
from itertools import combinations
import json, runpy, subprocess, sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PIN="d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014"
TRIALS=dict(a="authority", c="choice", b="basket")


def load(name):
    return runpy.run_path(str(HERE/(name+"-Codex.py")))


def base():
    raw=(FORK/"agent_v29.py").read_bytes()
    assert len(raw)==895921 and sha256(raw).hexdigest()==PIN
    assert raw==subprocess.check_output(["git","show","da4a2e5dd:forks/fork_2/agent.py"],cwd=FORK)
    assert raw==subprocess.check_output(["git","show","512eb1a3b:forks/fork_2/agent_v29.py"],cwd=FORK)
    return raw.decode()


def generate(root):
    root.mkdir(exist_ok=False,parents=True)
    src=base()
    inputs={k:load(v)["trial"] for k,v in TRIALS.items()}
    def apply(seq):
        code=src
        for tag in seq:code=inputs[tag](code)
        return code
    out={}
    for n in range(len(inputs)+1):
        for tags in combinations(inputs,n):
            key="".join(tags) or "base"
            text=apply(tags)
            assert text==apply(reversed(tags))
            compile(text,"<scratch>","exec")
            raw=text.encode()
            out[key]=dict(sha256=sha256(raw).hexdigest(),bytes=len(raw),room=899999-len(raw))
            assert len(raw)<900000
            (root/(key+".py")).write_bytes(raw)
    assert len(set(m["sha256"] for m in out.values()))==len(out)
    return dict(control=PIN,operations=TRIALS,reverse_equal=True,trials=out)


if __name__=="__main__":
    print(json.dumps(generate(Path(sys.argv[1])),indent=1))
