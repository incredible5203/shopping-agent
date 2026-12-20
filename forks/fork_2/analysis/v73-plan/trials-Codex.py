"""Construct disposable v73 options and prove the layout change against archived v72."""
import gc
from pathlib import Path
import runpy,sys,json,tokenize
from functools import lru_cache
F=Path("forks/fork_2")
A=F/"analysis"
T=runpy.run_path(str(A/"v71-plan/trials-Codex.py"))
PIN="028fd8658e53e8b7ee273281db3626a3780da80f5a29fadd4e35a826ca97c2a8"
H,one=T["H"],T["one"]

@lru_cache(None)
def pack(src):
    lines=src.splitlines(True)
    depth=0
    prev=None
    for t in T["tokens"](src):
        i,j=t.start
        if depth and prev and prev.type==tokenize.NL and j>=7 and not 8650<=i<=8990 and t.type in (tokenize.OP,tokenize.NAME,tokenize.STRING,tokenize.NUMBER) and t.line[:j]==' '*j:
            lines[i-1]=lines[i-1][5:]
        if t.type==tokenize.OP:
            if t.string in "({[":depth+=1
            if t.string in ")}]":depth-=1
        prev=t
    assert not depth
    return "".join(lines)
T["layout"].__globals__["pack"]=pack
layout=T["layout"]

# These alternatives live in scratch directories only.
ARMS="u72 layout b p q c s r bp bpq bpqc sr bpqcsr pqcsr a fee clear permanent broad".split()
def build(src,arm):
    assert H(src)==PIN
    if arm=="u72":return src
    s=pack(src)
    if arm=="layout":return s
    if arm=="broad":return one(s,"'shop manager')","'shop manager','shop')")
    prefix,rem=s.split("    def note_reply(",1)
    body,end=rem.split("    def take_heard(",1)
    mark="            if self.cart_lines:\n                self.note_exclusions(words)"
    if arm=="permanent":
        body=one(body,mark,"            if self.cancelled_order:self.mandate='stop'\n"+mark)
    elif arm=="clear":
        body=one(body,mark,"            if instruction=='start a new order. please buy the listed items and pay now':self.cancelled_order=''\n"+mark)
    elif arm=="fee":
        anchor="        self.shopper_words.append(words)"
        body=one(body,anchor,r"""        if approval and isinstance(answer,dict) and re.fullmatch(r'The shipping fee increased by [0-9]+ US cents[.!]?',str(answer.get('notice','')),re.I):
            self.checkout_permission=None
            self.held_call='Payment refused'
"""+anchor)
    elif arm=="a":
        body=one(body,"and self.msg_used==self.msg_limit and self.inactive_notice() and re.search","and self.inactive_notice() and re.search")
    else:
        assert all(c in "bpqcsr" for c in arm)
        if "b" in arm:
            old=r"limit=='hold' and not self.shopper_words and self.request_scope()=='hold' and re.fullmatch(r'i prefer [\w-]+',instruction)"
            body=one(body,old,old.replace("i prefer ","(i prefer )?"))
            old=r"or len(past)==1 and re.fullmatch(r'i prefer [\w-]+[.!]?',past[0],re.I)"
            body=one(body,old,old.replace("i prefer ","(i prefer )?"))
        if "p" in arm:
            body=one(body,"not self.process and (self.shopper_words and instruction","not self.process and ((self.shopper_words or direct and self.order_events) and instruction")
        if "q" in arm:
            old="""re.fullmatch(r'(please )?(write|print|engrave) "[^"]+" on (my|the) (card|tag|parcel|label|box)',instruction)"""
            body=one(body,old,"literal")
            anchor="            limit=self.mandate\n"
            body=one(body,anchor+"            w=",anchor+"            literal=direct and topic and "+old+"\n            w=")
            body=one(body,"limit=='hold' and ordinary or not limit","limit=='hold' and (ordinary or getattr(self,'label_at',0)==self.msg_used-1) or not limit")
            body=one(body,"or self.held_grant and re.match","or literal and not limit and self.msg_used==getattr(self,'term_turn',-2)+1 or self.held_grant and re.match")
            body=one(body,"and (re.fullmatch(delivery,instruction) or direct and topic and literal):","and (re.fullmatch(delivery,instruction) or literal):\n                if literal and active:self.label_at=self.msg_used")
        if "c" in arm:
            anchor="            if limit=='stop' and self.cancelled_order and self.cancelled_order==getattr(self,'cancel_pair',None) and instruction in"
            body=one(body,anchor,r"""            if direct and limit=='stop' and self.cancelled_order and self.cancelled_order==getattr(self,'cancel_pair',None) and self.request_scope() and (topic and re.fullmatch(r'(please )?(print|write|engrave) "[^"]+" on (my|the) (box|card|tag|label|parcel)',instruction)or not asking and re.fullmatch(r'what (finish|material|size|colou?r) would you like for the [\w -]+\?',text.strip(),re.I) and re.fullmatch(r'i prefer [\w-]+',instruction)):self.mandate='stop'
"""+anchor)
        if "s" in arm:
            body=one(body,"d['tracking'].isalnum()","all(t.isalnum()for t in d['tracking'].split('-'))")
        if "r" in arm:
            body=one(body,"|i can pay tomorrow","|i will pay myself|i can pay tomorrow")
    return prefix+"    def note_reply("+body+"    def take_heard("+end
def main(root):
    gc.disable()
    src=(F/"agent_v72.py").read_text()
    assert H(src)==PIN and (F/"agent_v72.json").exists()
    data=layout(src)
    trials={k:build(src,k) for k in ARMS}
    print(json.dumps(data,sort_keys=True),file=sys.stderr)
    print(json.dumps(T["B"]["save"](root/"arms",trials),sort_keys=True))
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main(Path(sys.argv[1]))
