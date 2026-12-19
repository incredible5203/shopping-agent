"""Generate disposable programs on the frozen source, with an independent formatting control."""
from pathlib import Path
from hashlib import sha256
import ast,json,runpy,sys,tokenize,io
from functools import lru_cache
if hasattr(runpy,"_get_code_from_file"):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
F=Path("forks/fork_2")
A=F/"analysis"
B=runpy.run_path(str(A/"v36-plan/baseline-Codex.py"))
C=runpy.run_path(str(A/"v58-plan/capacity-Codex.py"))
PIN="115d264989bd3038d3aefc7e86f1906845b4e0a841b5066637c5dcf62f1986b8"
PLAIN="9dbb22f01cac60f409d6c58181312ac8d809061a665bab12485d0540e855d43f"
H=lambda x:sha256(x.encode()).hexdigest()
ARMS=("v","d","p","vd","vp","dp","vdp","a","avd","z","w","wp","n","pn","vdpn")
def once(body,left,right):
    assert body.count(left)==1,left
    return body.replace(left,right)


@lru_cache(1)
def layout(text):
    assert H(text)==PIN
    lines=text.splitlines(keepends=True)
    used=set()
    for t in tokenize.generate_tokens(io.StringIO(text).readline):
        row,col=t.start
        op=t.string
        if row in used or t.type!=tokenize.OP or op not in ("=","==","!=","+=","-=","<=",">=","+","-","*","/","|","&","<",">"):continue
        line=lines[row-1]
        if not line[:col].strip() or line[col-1:col+len(op)+1]!=" "+op+" ":continue
        lines[row-1]=line[:col-1]+op+line[col+len(op)+1:]
        used.add(row)
    flat="".join(lines)
    assert H(flat)==PLAIN and len(used)==300
    return flat


def change(s,op):
    if op=='a':
        return once(s,"elif re.fullmatch(r'do not check out if the (cost|total) exceeds",
                    "elif re.fullmatch(r'do not (?:check out|pay) if the (cost|total) exceeds")
    if op=='p':
        s=once(s,"def request_scope(self):","def request_scope(self,price=False):")
        s=once(s,"elif re.fullmatch(r'do not check out if the (cost|total) exceeds",
               "elif (price or 'pay' not in s) and re.fullmatch(r'do not (?:check out|pay) if the (cost|total) exceeds")
        assert s.count("self.request_scope()=='hold'")==2
        return s.replace("self.request_scope()=='hold'","self.request_scope(single)=='hold'")
    if op=='v':
        k="        if re.search(HOLD_REPLY,text,re.I)"
        return once(s,k,"        if re.fullmatch(PAY_VETO,text.strip(),re.I) and self.order_approval_steps():return text\n"+k)
    if op=='d':
        k="                    self.log({'kind':'gate_reply_holds'"
        s=once(s,k,"                    if re.fullmatch(PAY_VETO,held.strip(),re.I) and len(self.process)==1 and self.order_approval_steps() and self.msg_used==self.msg_limit==1:self.held_call='Payment refused'\n"+k)
        s=once(s,"and (getattr(self,'checkout_blocked','')=='Payment withheld'","and (self.held_call=='Payment refused' or (getattr(self,'checkout_blocked','')=='Payment withheld'")
        s=once(s,"and self.opening_block(False)):out[key]","and self.opening_block(False))):out[key]")
        k="not (self.pending_write or self.env.kept or self.process)"
        s=once(s,k,"not (self.pending_write or self.env.kept or self.process and self.held_call!='Payment refused')")
        return once(s,"self.held_call in ('Payment withheld','Shopping cancelled')","self.held_call in ('Payment withheld','Shopping cancelled','Payment refused')")
    if op=="z":
        return once(s,"refuse|decline|withdraw|revoke|changed my mind","refuse|decline|revoke|changed my mind")
    if op=="w":
        k="            held=self.reply_holds(words)"
        s=once(s,k,"            self.price_reply=words if current and direct and topic and limit=='hold' and not self.cancelled_order and not self.mandate and instruction=='i withdraw my price limit. please pay now' and not self.pay_term else None\n"+k)
        k="        if re.search(HOLD_REPLY,text,re.I)"
        return once(s,k,"        if text and text==getattr(self,'price_reply',None) and not self.cancelled_order:return ''\n"+k)
    raise ValueError(op)


def build(text,key):
    s=layout(text)
    if "v" in key or "d" in key:
        s=once(s,"HOLD_REPLY=r", """PAY_VETO=r"(?:please )?(?:do not|don't|never) pay(?: now)?[.!]?"
HOLD_REPLY=r""")
    for op in key.replace("n",""):s=change(s,op)
    if "n" in key:
        k="and (getattr(self,'checkout_blocked','')=='Payment withheld'" if "d" not in key else "and (self.held_call=='Payment refused'"
        s=once(s,k,"and (self.held_call=='Conditional payment not verified' and getattr(self,'scheduled_cap',None) or "+k[5 if "d" in key else 4:])
        if "d" not in key:s=once(s,"and self.opening_block(False)):out[key]","and self.opening_block(False))):out[key]")
    return s


def main(folder):
    path=F/"agent_v58.py"
    text=path.read_text()
    assert H(text)==PIN
    if "--working" in sys.argv:assert path.read_bytes()==(F/"agent.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    check=C["inspect"](path)
    assert check==json.loads((A/"v58-plan/capacity-Codex.json").read_bytes())["bct"]
    arms=dict(base=B["control"](),u58=text,flat=layout(text))
    for k in ARMS:
        arms[k]=build(text,k)
        assert arms[k]==build(text,k[::-1])
    return dict(B["save"](folder,arms),layout=check)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
