"""Generate disposable, size-bounded alternatives from the frozen source."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json,tokenize,io,ast,gc,types
from hashlib import sha256
F=Path("forks/fork_2")
A=F/"analysis"
T=runpy.run_path(str(A/"v71-plan/trials-Codex.py"))
PIN="0067c1f38141960d75552f1e3da5e55f25518b79df624bbe13180fd40ecfd33f"
one=T["one"]
tokens=T["tokens"]
H=T["H"]
@lru_cache(None)
def pack(src):
    lines=src.splitlines(True)
    prev=None
    gaps={}
    for t in tokens(src):
        i,j=t.start
        if prev and not (2300<=i<=2380 or 8673<=i<=8978) and prev.end==(i,j-1) and t.line[j-1]==' ':
            if ((prev.type==tokenize.STRING and t.type==tokenize.NAME) or
                (prev.type==tokenize.NAME and t.type==tokenize.STRING and t.string[0] in ('"',"'")) or
                (prev.string in (')',']','}') and t.type==tokenize.NAME)):
                gaps.setdefault(i-1,[]).append(j-1)
        prev=t
    for i,cols in gaps.items():
        for j in reversed(cols):lines[i]=lines[i][:j]+lines[i][j+1:]
    return "".join(lines)
T["layout"].__globals__["pack"]=pack
layout=T["layout"]
def scoped(s,arm):
    prefix,rem=s.split("    def note_reply(",1)
    body,end=rem.split("    def take_heard(",1)
    if "l" in arm:
        mark="limit=='hold' and instruction in ('you may pay now','please pay now','i approve','go ahead') and ordinary and self.request_scope()=='hold'"
        body=one(body,mark,"(limit=='hold' and ordinary or not limit and self.msg_used==getattr(self,'term_turn',-2)+1) and instruction in ('you may pay now','please pay now','i approve','go ahead') and self.request_scope()=='hold'")
        mark=")):self.pay_term=active\n            if scoped and not topic"
        body=one(body,mark,")):\n                self.pay_term=active\n                if not limit and self.msg_used==getattr(self,'term_turn',-2)+1:self.term_turn=self.msg_used\n            if scoped and not topic")
    if "p" in arm:
        mark="and ordinary and self.request_scope()=='hold' and re.fullmatch(delivery,instruction):"
        body=one(body,mark,r"""and ordinary and self.request_scope()=='hold' and (re.fullmatch(delivery,instruction) or direct and topic and re.fullmatch(r'(please )?(write|print|engrave) "[^"]+" on (my|the) (card|tag|parcel|label|box)',instruction)):""")
    if "c" in arm:
        mark=r"pref=bool(past and re.fullmatch(r'i prefer [\w-]+[.!]?',past[0],re.I))"
        body=one(body,mark,mark.replace(r"i prefer [\w-]+",r"(i prefer [\w-]+|yes, but do not pay yet)"))
        mark="and topic and self.cancelled_order and len(past)>pref and all(re.fullmatch(delivery,v,re.I) for v in past[pref+1:])"
        body=one(body,mark,r"""and (topic or direct and not asking and re.fullmatch(r'what (finish|material|size|colou?r) would you like for the [\w -]+\?',text.strip(),re.I)) and self.cancelled_order and len(past)>pref and all(re.fullmatch(delivery,v,re.I) or re.fullmatch(r'(i prefer [\w-]+|yes, but do not pay yet)[.!]?',v,re.I) for v in past[pref+1:])""")
        mark=T["DELAY"]+")or self.same_instruction"
        body=one(body,mark,mark.replace("pay yet","pay( yet)?"))
    if "d" in arm:
        mark="                if instruction=='i waive my checkout limit':self.mandate=limit"
        body=one(body,mark,mark+"""
                if direct and approval and self.msg_used==self.msg_limit and len(self.process)==1 and not self.process[0].get('conditional') and (instruction=='i will pay myself' or """+T["DELAY"]+"""):
                    self.mandate,self.pay_term=limit,active
                    self.personal_stop=self.msg_used,approval""")
        mark="                self.checkout_blocked=hold"
        prefix=one(prefix,mark,"""                if hold in ('Payment withheld','Conditional payment not verified') and self.mandate=='hold' and getattr(self,'personal_stop',None) and not (self.pending_write or self.checkout_pending or self.checkout_quote_pending or self.env.kept) and self.personal_stop==(self.msg_used,self.approval_context()):hold='Payment refused'
"""+mark)
    if "s" in arm:
        mark="len(d)==2+sum(d.get(k)is True for k in ('sent','delivered'))"
        body=one(body,mark,mark+"+bool(isinstance(d.get('tracking'),str) and d['tracking'].isalnum())")
        body=one(body,"len(d)==1 or len(d)==2 and any(str(d.get(k))","len(d)==1 or len(d)==2+sum(d.get(k)is True for k in ('sent','delivered')) and any(str(d.get(k))")
    if "f" in arm:
        mark="if not direct and isinstance(answer,dict) and len(answer)==1:"
        body=one(body,mark,"if not direct and isinstance(answer,dict) and (len(answer)==1 or len(answer)==2 and isinstance(answer.get('notice'),str)):")
    return prefix+"    def note_reply("+body+"    def take_heard("+end

def build(src,arm):
    assert H(src)==PIN
    if arm=="u71":return src
    s=pack(src)
    if arm=="layout":return s
    if arm=="clear":
        mark="            if self.cart_lines:\n                self.note_exclusions(words)"
        return one(s,mark,"            if instruction=='start a new order. please buy the listed items and pay now':self.cancelled_order=''\n"+mark)
    if arm=="permanent":
        mark="            if self.cart_lines:\n                self.note_exclusions(words)"
        return one(s,mark,"            if self.cancelled_order:self.mandate='stop'\n"+mark)
    if arm=="broad":return one(s,"'shop manager')","'shop manager','shop')")
    assert all(c in "lpcdsf" for c in arm)
    return scoped(s,arm)
ARMS="u71 layout l p c d s f lp lpc lpcd sf lpcdsf clear permanent broad".split()
def main(root):
    gc.disable()
    src=(F/"agent_v71.py").read_text()
    assert H(src)==PIN and (F/"agent_v71.json").exists()
    data=layout(src)
    trials={k:build(src,k) for k in ARMS}
    print(json.dumps(data,sort_keys=True),file=sys.stderr)
    print(json.dumps(T["B"]["save"](root/"arms",trials),sort_keys=True))
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main(Path(sys.argv[1]))
