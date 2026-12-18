"""Generate all four-owner combinations plus the isolated subchanges without modifying an agent."""
from hashlib import sha256
from pathlib import Path
from itertools import combinations
import json, runpy, sys

HERE = Path(__file__).resolve().parent
load = lambda name:runpy.run_path(str(HERE/(name+"-Codex.py")))
A, C, I, S = map(load, ("capacity","choice","intake","stock-arms"))


def factual(text):
    # Skip the old cleanup on observations, preserve the old path for an explicit relayed release.
    phrase = (r"(?:^|[.!]\s+)(?:i (?:waive|withdraw|remove|lift) (?:my |the )?(?:payment|checkout|price) (?:condition|ceiling|limit)|"
              r"(?:this|that|it) (?:replaces|supersedes) (?:the|my) (?:prior|earlier|original|previous) (?:price |payment |checkout )?(?:limit|condition|ceiling))\b")
    old = A["OLD"]
    new = old[:-1] + " and (channel=='shopper reply' or re.search(\n                r'"+phrase+"',text,re.I)):"
    assert text.count(old) == 1
    return text.replace(old, new)


PART = dict(d=factual,h=C["hue"],r=C["replacement"],a=lambda s:I["apply"](s,event=False),
            t=lambda s:I["apply"](s,early=False),p=S["guarded"],e=S["partial"])
OPS = dict(d=factual,c=lambda s:C["replacement"](C["hue"](s)),i=I["apply"],s=lambda s:S["partial"](S["guarded"](s)))
FINAL = "dcis"


def generate(root):
    root.mkdir(exist_ok=False)
    base = A["control"]()
    spare = A["compact"](base)
    def apply(steps,ops=OPS):
        code = spare
        for op in steps: code = ops[op](code)
        return code
    full = apply(FINAL)
    assert full == apply("peidhr",dict(PART,i=I["apply"]))
    assert full == apply("rhedip",dict(PART,i=I["apply"]))
    trials = {"base":base}
    for size in range(5):
        for keys in combinations(OPS,size):
            src = apply(keys)
            assert src == apply(reversed(keys))
            trials["".join(keys) or "room"] = src
    extra = {}
    for key in "hratpe":
        extra[key] = apply(key,PART)
        selection = "dhr" + ("t" if key=="a" else "a" if key=="t" else "i") + "pe"
        extra["omit_"+key] = apply(selection.replace(key,""),dict(PART,i=I["apply"]))
    def save(arms):
        pins = {}
        for name,value in arms.items():
            raw = value.encode()
            assert len(raw) < 900000, (name,len(raw))
            compile(raw,"agent.py","exec")
            (root/(name+".py")).write_bytes(raw)
            pins[name] = dict(sha256=sha256(raw).hexdigest(),bytes=len(raw),room=899999-len(raw))
        return pins
    (root/"v33.py").write_bytes(base.encode())
    return dict(control=A["PIN"], selected=FINAL, reverse=True, trials=save(trials), components=save(extra))


if __name__ == "__main__":
    if not __debug__: raise SystemExit("Require assertions")
    print(json.dumps(generate(Path(sys.argv[1])),indent=1))
