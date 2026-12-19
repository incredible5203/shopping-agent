"""Recreate independent and interacting changes on frozen v64. No working agent is written."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,json
A=Path("forks/fork_2/analysis")
F=A.parent
B=runpy.run_path(str(A/"v36-plan/baseline-Codex.py"))
PIN="27e6285c0860c1533524479c543dc5e2125a305c93a1f60525fbcc9b6b00b2e0"
ARMS="v q vq prefix literal r vr qr vqr broad stay".split()
OLD="ack in ('thanks','thank you','noted','thank you very much')"
WORD=r"(?:thanks|thank you(?: very much)?|noted)"


def one(src,old,new):
    assert src.count(old)==1,old
    return src.replace(old,new)


def build(src,arm):
    if arm=="u64":return src
    assert arm in ARMS
    if arm in ("r","vr","qr","vqr","broad"):
        before="self.same_instruction(w) or direct and topic and self.order_events and re.fullmatch(r'i prefer "
        src=one(src,before,before.replace("self.order_events","(self.order_events or limit=='stop' and self.cancelled_order)"))
        if arm=="broad":
            src=one(src,"self.cancelled_order) and re.fullmatch(r'i prefer ","self.cancelled_order) and re.fullmatch(r'(?:i prefer )?")
    if arm=="stay":
        anchor="            if self.cart_lines:\n                self.note_exclusions(words)"
        return one(src,anchor,"            if self.cancelled_order and limit=='stop' and not self.mandate:self.mandate='stop'\n"+anchor)
    if arm in ("r","broad"):return src
    if arm=="prefix":return one(src,OLD,"re.match(r'"+WORD+r"\b',ack)")
    branches=[]
    if "q" in arm or arm=="literal":branches.append(r"\?")
    if "v" in arm:branches.append("[.! ,]+'+PAY_VETO+r'")
    expr="re.fullmatch(r'"+WORD+"(?:"+"|".join(branches)+")?',ack)"
    src=one(src,OLD,expr)
    if "q" in arm:src=one(src," and ack not in brief:self.held_call"," and ack.removesuffix('?') not in brief:self.held_call")
    return src


def main(root):
    src=(F/"agent_v64.py").read_text()
    assert len(src.encode())==899837 and sha256(src.encode()).hexdigest()==PIN
    trials=dict(base=B["control"](),u58=(F/"agent_v58.py").read_text(),u64=src)
    trials.update({k:build(src,k) for k in ARMS})
    return B["save"](root/"arms",trials)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
