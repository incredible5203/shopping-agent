"""Create every disposable v61 proposal from the verified v60, in scratch storage."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy
A=Path("forks/fork_2/analysis")
V=runpy.run_path(str(A/"v60-plan/trials-Codex.py"))
PIN="a86a2ca20ca0ad947b711135d43070d5871153de70eeb2eba72c74c736c0c91a"
once=V["once"]
ARMS="s c e ce sc sce wide wce all q qr risk".split()
CONDITIONAL="""    def inactive_notice(self):
        notices=self.total_steps(self.process)
        return len(self.process)==2 and len(notices)==1 and self.total_told is None and all(p['messages']==1 and p['when']=='order' for p in self.process) and notices[0].get('conditional') and not self.duty_event(notices[0]) and any(p.get('reply',True) and not p.get('conditional') for p in self.process)

"""
READ="""            if not held and SIGNAL:
                view=self.role('cart_view')
                if view and list(self.roles.values()).count(view)==1 and not self.pending_write and not self.schemas[view].get('required') and self.left()>self.tail() and not self.rushed():
                    self.checkout_quote_start=self.cart_at,self.held_cart()
                    self.checkout_quote_pending=True
                    self.checkout_quote_checked=None
                    self.act(view,{})
                if approval!=self.approval_context() or self.checkout_quote_pending:held='Bill changed'
"""
SIGNAL="""isinstance(answer,dict) and _numeric(answer.get('total')) and _numeric(answer.get('shipping_fee')) and approval[1][0] is not None and answer['total']>approval[1][0]"""


def build(src,arm):
    if arm=="u60":return src
    assert arm in ARMS
    s=src
    if arm in ("s","sc","sce","wide","wce"):
        s=once(s,"len(self.process)==self.msg_limit==self.msg_used==2",
               "len(self.process)==2<=self.msg_used"+("<=self.msg_limit" if arm in ("wide","wce") else "==self.msg_limit"))
    if arm in ("c","ce","e","sc","sce","wce"):
        s=once(s,"    def reply_holds(self,reply)->str:",CONDITIONAL+"    def reply_holds(self,reply)->str:")
        if "c" in arm:
            s=once(s,"or self.after_total()) and not self.mandate","or self.after_total() or self.inactive_notice()) and not self.mandate")
        if "e" in arm:
            line=next(x for x in s.splitlines() if "PAY_VETO,held.strip()" in x)
            first,rest=line.split(" and (len(self.process)")
            cond,end=rest.split(":self.held_call")
            s=once(s,line,first+" and (self.inactive_notice() or (len(self.process)"+cond+"):self.held_call"+end)
    if arm in ("all","q","qr","risk"):
        loc="            held=self.reply_holds(words)\n"
        change=V["PRICE"] if arm=="risk" else READ.replace("SIGNAL","True" if arm=="all" else SIGNAL)
        s=once(s,loc,loc+change)
        if arm in ("qr","risk"):
            cond="                if re.fullmatch(PAY_VETO,held.strip(),re.I)"
            s=once(s,cond,"                if (held=='Bill changed' or re.fullmatch(PAY_VETO,held.strip(),re.I))")
    assert len(s.encode())<900000,(arm,len(s.encode()))
    return s


def make(root):
    raw=(A.parent/"agent_v60.py").read_text()
    assert sha256(raw.encode()).hexdigest()==PIN
    inputs=dict(base=V["S"]["B"]["control"](),u58=(A.parent/"agent_v58.py").read_text(),u60=raw)
    for k in ARMS:inputs[k]=build(raw,k)
    return V["S"]["B"]["save"](root/"arms",inputs)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),sort_keys=True))
