"""Reopen the nested answer check on malformed printed copy, preserving the direct path."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy
P=Path("forks/fork_2/analysis/v64-plan")
T=runpy.run_path(str(P/"trials-Codex.py"))
F=P.parent.parent
PIN=T["PIN"]
H=lambda s:sha256(s.encode()).hexdigest()


def build(src,arm):
    planned=T["build"](src,"ack64")
    assert H(planned)=="b8cf64938a437885761336cf260ab92a6706d2462b4e2602446894f12bfce901"
    if arm=="ack64":return planned
    assert arm in ("tail","clause")
    end=r"""\'\B',' ',brief)) and ack not in brief"""
    extra=r"""'+('' if direct else r'|(?:["“‘]|\B\')""" + (".*" if arm=="tail" else "[^.!?]*") + "')"
    return T["one"](planned,end,r"""\'\B"""+extra+",' ',brief)) and ack not in brief")


def main(root):
    src=(F/"agent_v63.py").read_text()
    assert H(src)==PIN
    trials=dict(base=T["B"]["control"](),u58=(F/"agent_v58.py").read_text(),u63=src,packed=T["pack"](src))
    trials.update({k:build(src,k) for k in ("ack64","tail","clause")})
    return T["B"]["save"](root/"arms",trials)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
