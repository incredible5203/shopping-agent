"""Preserve the scheduled approval veto when an optional message remains."""
from pathlib import Path
import runpy,sys,json
A=Path("forks/fork_2/analysis")
S=runpy.run_path(str(A/"v59-plan/selection-Codex.py"))
T=S["T"]
once=T["once"]
PIN=S["PIN"]
ARMS=("gf","gfm","gfj","gfmj")


def build(src,arm):
    assert arm in ARMS
    body=S["build"](src,"gf")
    for op in arm[2:]:
        if op=="m":
            body=once(body,"and self.msg_used==self.msg_limit:self.held_call='Payment refused'",
                "and (self.msg_used==self.msg_limit or self.process[0]['messages']==1 and not self.process[0].get('conditional')):self.held_call='Payment refused'")
        if op=="j":
            body=once(body,"self.held_call in ('Payment withheld','Shopping cancelled','Payment refused') and len(calls)==1\n                    and self.msg_used>=self.msg_limit",
              "(self.held_call=='Payment refused' or self.held_call in ('Payment withheld','Shopping cancelled') and self.msg_used>=self.msg_limit) and len(calls)==1\n                   ")
    return body


def make(root):
    src=(A.parent/"agent_v58.py").read_text()
    assert T["H"](src)==PIN
    bodies=dict(base=T["B"]["control"](),u58=src,**{arm:build(src,arm) for arm in ARMS})
    assert T["H"](bodies["gf"])==json.loads((A/"v59-plan/selection-sources-Codex.json").read_bytes())["trials"]["gf"]["sha256"]
    return T["B"]["save"](root/"arms",bodies)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),sort_keys=True))
