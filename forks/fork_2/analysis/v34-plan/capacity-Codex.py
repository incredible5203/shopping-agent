"""Pin frozen v33, test a whitespace-only capacity option and isolate store channels."""
import ast
from hashlib import sha256
from pathlib import Path
import io, json, re, runpy, subprocess, sys, tokenize

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = "1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205"
T = runpy.run_path(str(HERE.parent/"v33-plan/structure-Codex.py"))
BUILD = "23776c6ab0c1da04be538db8d4f946cb25ea03ba"
OLD = "if getattr(self,'pay_term',None) and channel!='brief':"
SAME = "channel=='shopper reply' and self.same_instruction("
H = lambda data: sha256(data).hexdigest()


def control(working=False):
    data = (FORK/"agent_v33.py").read_bytes()
    record = json.loads((FORK/"agent_v33.json").read_bytes())
    assert len(data) == 899995 and H(data) == PIN
    assert record["artifact"] == dict(bytes=len(data), sha256=PIN) and record["build_commit"] == BUILD
    for name in ("agent.py", "dist/agent.py"):
        assert subprocess.check_output(["git", "show", BUILD+":forks/fork_2/"+name], cwd=HERE) == data
        if working:
            assert (FORK/name).read_bytes() == data
    return data.decode()


def compact(text, threshold=9):
    lines = text.splitlines(True)
    for i, line in enumerate(lines):
        if line.lstrip().startswith("def ") and line.endswith(":\n") and not re.search(r"""['"#]""", line):
            new = line.replace(" -> ","->").replace(": ",":").replace(", ",",").replace(" | ","|")
            if len(line) - len(new) >= threshold:
                lines[i] = new
    return "".join(lines)


def store(text, mode="both"):
    assert text.count(OLD) == text.count(SAME) == 1
    if mode == "both":
        return text.replace(OLD, OLD.replace("!='brief'", "=='shopper reply'")).replace(SAME,"self.same_instruction(")
    if mode == "refusal":
        return text.replace(OLD, OLD.replace("!='brief'", " not in ('brief','checkout refusal')"))
    if mode == "sticky":
        return text.replace(OLD, "if False:")
    if mode == "clear":
        return text.replace(OLD, OLD+"\n            self.pay_term=None")
    raise ValueError(mode)


def inspect(a, b):
    def tokens(t):
        return [(x.type,x.string) for x in tokenize.generate_tokens(io.StringIO(t).readline)]
    assert tokens(a) == tokens(b)
    assert T["dump"](ast.parse(a)) == T["dump"](ast.parse(b))
    left, right = T["blocks"](a), T["blocks"](b)
    assert left == right and len(left) == 2095
    lines = b.splitlines(True)
    changed = {}
    for i,(old,new) in enumerate(zip(a.splitlines(True),lines,strict=True)):
        if old != new:
            assert old.lstrip().startswith("def ") and new.replace(" ","") == old.replace(" ","")
            changed[i+1] = len(old)-len(new)
            lines[i] = old
    assert "".join(lines) == a
    return dict(blocks=len(left), headers=len(changed), saved=sum(changed.values()), sites=changed)


if __name__ == "__main__":
    if not __debug__: raise SystemExit("Require assertions")
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=False)
    a = control("--working" in sys.argv)
    b = compact(a)
    out = dict(control=PIN, capacity=inspect(a,b), sources={})
    for name,text in dict(base=a, room=b, store=store(b), refusal=store(b,"refusal"),
                          sticky=store(b,"sticky"), clear=store(b,"clear")).items():
        raw = text.encode()
        assert len(raw) < 900000
        compile(raw, "agent.py", "exec")
        out["sources"][name] = dict(sha256=H(raw), bytes=len(raw))
        (root/(name+".py")).write_bytes(raw)
    print(json.dumps(out,indent=1))
