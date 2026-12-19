"""Reopen the selected v63 predicate only for literal text in the customer's request."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy
P=Path("forks/fork_2/analysis/v63-plan")
T=runpy.run_path(str(P/"trials-Codex.py"))
F=P.parent.parent
PIN=T["PIN"]
H=lambda s:sha256(s.encode()).hexdigest()


def build(src,arm):
    planned=T["build"](src,"scope")
    assert H(planned)=="c9293bf9f27814fbf4d852ea93db5fd740c6f86875cfed485e16fb22ae8b66fa"
    if arm=="scope":return planned
    if arm=="start":
        return T["one"](planned,r"\bi (?:must|need to|have to) sign off",r"(?:^|[.!?] )i (?:must|need to|have to) sign off")
    assert arm=="cited"
    field=r'''re.sub(r'"[^"]*"|“[^”]*”|‘[^’]*’|\B\'[^\']*\'\B',' ',brief)'''
    return T["one"](planned,r"sign off\b',brief) and instruction not in brief",
                    "sign off\\b',"+field+") and instruction not in brief")


def main(root):
    src=(F/"agent_v62.py").read_text()
    assert H(src)==T["PIN"]
    trials=dict(base=T["B"]["control"](),u58=(F/"agent_v58.py").read_text(),u62=src)
    trials.update({k:build(src,k) for k in ("scope","start","cited")})
    return T["B"]["save"](root/"arms",trials)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
