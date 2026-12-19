"""Generate disposable v60 controls on the frozen v59. Never rewrite a release file."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
A=Path("forks/fork_2/analysis")
L=runpy.run_path(str(Path(__file__).with_name("layout-Codex.py")))
S=runpy.run_path(str(A/"v59-plan/trials-Codex.py"))
PIN=L["PIN"]
once=S["once"]
ARMS=("flat","n","e","ne","b","p","pr","nep","nepr")
NOTICE="""    def after_total(self):
        return len(self.process)==self.msg_limit==self.msg_used==2 and all(p['when']=='order' and p['messages']==1 and not p.get('conditional') for p in self.process) and len(self.order_approval_steps())==1 and self.total_done(self.total_steps(self.process))

"""
PRICE="""            revised=isinstance(answer,dict) and _numeric(answer.get('total')) and _numeric(answer.get('shipping_fee')) and approval[1][0] is not None and answer['total']>approval[1][0]
            if revised and not held:held='Bill changed'
"""


def build(src,arm):
    if arm=="u59":return src
    assert arm in ARMS
    s=L["layout"](src)[0]
    if arm=="flat":return s
    if "n" in arm or "e" in arm:
        s=once(s,"    def reply_holds(self,reply)->str:",NOTICE+"    def reply_holds(self,reply)->str:")
    if "n" in arm or "b" in arm:
        left="PAY_VETO,text.strip(),re.I) and len(self.process)==1 and not self.mandate"
        right="PAY_VETO,text.strip(),re.I) and "+("(len(self.process)==1 or self.after_total()) and " if "n" in arm else "")+"not self.mandate"
        s=once(s,left,right)
    if "e" in arm or "b" in arm:
        left="PAY_VETO,held.strip(),re.I) and len(self.process)==1 and (self.msg_used==self.msg_limit"
        right="PAY_VETO,held.strip(),re.I) and "+("(len(self.process)==1 or self.after_total())" if "e" in arm else "self.process")+" and (self.msg_used==self.msg_limit"
        s=once(s,left,right)
    if "p" in arm:
        key="            held=self.reply_holds(words)\n"
        s=once(s,key,key+PRICE)
    if "r" in arm:
        key="                if re.fullmatch(PAY_VETO,held.strip(),re.I)"
        s=once(s,key,"                if (revised and held=='Bill changed' or re.fullmatch(PAY_VETO,held.strip(),re.I))")
    return s


def make(root):
    raw=(A.parent/"agent_v59.py").read_text()
    assert L["H"](raw)==PIN
    inputs=dict(base=S["B"]["control"](),u58=(A.parent/"agent_v58.py").read_text(),u59=raw)
    for k in ARMS:
        inputs[k]=build(raw,k)
        assert len(inputs[k].encode())<900000
    return dict(S["B"]["save"](root/"arms",inputs),layout=L["layout"](raw)[1])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),sort_keys=True))
