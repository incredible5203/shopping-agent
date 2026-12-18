"""Variants for distinguishing refusal echoes from explicit relayed budget revisions."""
from pathlib import Path
from hashlib import sha256
import runpy, json, sys

HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE/"capacity-Codex.py"))


def event(text):
    return text.replace(C["OLD"], C["OLD"][:-1] + " and (channel=='shopper reply' or self.refused_at!=self.step):")


def relay(text):
    raw = C["OLD"]
    new = ("if getattr(self,'pay_term',None) and (channel=='shopper reply' or channel=='store note' and re.fullmatch(\n"
           r"                r'my (new |revised |updated )?total budget is [0-9]{1,9} us cents[.!] (this|that|it) (replaces|supersedes) (the|my) (prior|earlier|original|previous) (price |payment |checkout )?(limit|condition|ceiling)[.!]?',text.strip(),re.I)):")
    return text.replace(raw,new).replace(C["SAME"], "self.same_instruction(")


def scoped(text):
    # A store observation can carry a separate budget update. Do not generalize to unrelated notes.
    raw = C["OLD"]
    new = raw[:-1] + " and (channel=='shopper reply' or self.refused_at!=self.step or re.search(r'\\b(replaces?|supersedes?|waive|withdraw)\\b',text,re.I)):"
    return text.replace(raw,new)


def make(dest):
    dest.mkdir(exist_ok=False)
    base = C["control"]()
    room = C["compact"](base)
    out = {}
    for name,src in dict(base=base,room=room,event=event(room),relay=relay(room),scoped=scoped(room),
                         both=C["store"](room)).items():
        raw = src.encode()
        assert len(raw) < 900000
        compile(raw,"agent.py","exec")
        out[name] = dict(bytes=len(raw), sha256=sha256(raw).hexdigest(),room=899999-len(raw))
        (dest/(name+".py")).write_bytes(raw)
    (dest/"v33.py").write_bytes(base.encode())
    return dict(control=C["PIN"],trials=out)


if __name__ == "__main__":
    print(json.dumps(make(Path(sys.argv[1])),indent=1))
