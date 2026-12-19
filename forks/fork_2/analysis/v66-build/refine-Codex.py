"""Reopen the cancellation decision only. Derive and check each trial against the pinned source."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,json
A=Path("forks/fork_2/analysis")
P=A/"v66-plan"
T=runpy.run_path(str(P/"trials-Codex.py"))
PIN=T["PIN"]
read=lambda k:json.loads((P/(k+"-Codex.json")).read_bytes())
RIGHTS="""self.request_scope() and re.fullmatch(r'cancel (my |the )?(order|purchase)[.!]?',''.join(self.shopper_words[:1]),re.I) and not re.search(r'\\b(cart|basket|re(fill|sum|st|order)|add|prepar|put|back|again|stag)',instruction)"""
OLD=r"""not re.search(r'\b(?:cart|basket|re(?:fill|stock|order|start|sum|stor|instate)|add|prepar|put|back|again|if i|when|say|mention|signal|mean|code|reply)',' '.join([brief,*self.shopper_words,instruction]),re.I)"""
ARMS=("c","cn","cy","cny","prefer","withdraw")


def build(src,arm):
    if arm in ("old","joint"):return T["build"](src,"c" if arm=="old" else "cny")
    body=T["build"](src,arm)
    return T["one"](body,OLD,RIGHTS) if arm in ARMS else body


def main(root):
    src=(A.parent/"agent_v65.py").read_text()
    assert sha256(src.encode()).hexdigest()==PIN
    programs=dict(base=T["B"]["control"](),u58=(A.parent/"agent_v58.py").read_text(),u65=src)
    for k in (*T["ARMS"],"old","joint"):programs[k]=build(src,k)
    ref=read("sources")["trials"]
    for k,v in programs.items():
        if k not in ARMS:assert sha256(v.encode()).hexdigest()==ref[{"old":"c","joint":"cny"}.get(k,k)]["sha256"]
    return T["B"]["save"](root/"arms",programs)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
