"""Build disposable alternatives from pinned bytes and prove all rollback paths."""
from pathlib import Path
from itertools import combinations
from hashlib import sha256
import ast,json,runpy,sys,subprocess

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
PIN="4f88b9cc3323f88fcb54e79c85dcd0531872e1904c5a992438fe5d77d6f52ffc"
REV="6597e9c1fea697e62631e06c8265ca86869177f8"
BASE=runpy.run_path(str(HERE.parent/"v36-plan/baseline-Codex.py"))
KEY="rwdpc"


def once(t,a,b):
    assert t.count(a)==1,a
    return t.replace(a,b)


def edit(t,letters):
    if "r" in letters:
        t=once(t,"        self.cart_lines = target\n","""        if target!=self.cart_lines:self.checkout_permission=None
        self.cart_lines = target
""")
    if "w" in letters:
        a=r"(?:outer |gift )?(?:box|wrapper|wrapping|ribbon|packaging|envelope|bag|paper|card) be "
        t=once(t,a,r"(?:(?:outer |gift )?(?:box|wrapper|wrapping|ribbon|packaging|envelope|bag|paper) be [a-z]+(?:[ -][a-z]+){0,2}|"+a)
        t=once(t,r"orange|teal)\?',text.strip(),re.I):self.mandate=limit",r"orange|teal))\?',text.strip(),re.I):self.mandate=limit")
    if "d" in letters:
        t=once(t,"and instruction in ('yes','yes, proceed','go ahead','i approve','maybe'",r"""and (re.fullmatch(r"(?:(?:i am|i'm) )?(?:still )?deciding",instruction) or instruction in ('yes','yes, proceed','go ahead','i approve','maybe'""")
        t=once(t,"'give me a moment'):self.mandate='stop'","'give me a moment')):self.mandate='stop'")
    if "p" in letters:
        a=r"i (?:will|would prefer to|would rather) (?:pay|handle payment|settle the bill) myself"
        t=once(t,a+'",instruction):\n                self.mandate=',r'i (?:can|will|would prefer to|would rather) (?:pay(?: the bill)?|handle payment|settle the bill) myself",instruction):'+'\n                self.mandate=')
    if "c" in letters:
        a="            order_turn=direct and getattr(self,'order_dialogue',True) and topic"
        t=once(t,a,r"""            if direct and limit=='stop' and self.cancelled_order and re.fullmatch(r'(?:please )?(?:cancel|call off|abort) (?:my |the |this )?(?:order|purchase|checkout)',instruction):self.mandate='stop'
"""+a)
    if "a" in letters or "x" in letters:
        a="        approval = self.approval_context() if asking and self.order_approval_steps() else None"
        draft=r"""        if not asking and re.search(r'\bapprove\b',text,re.I):asking=True
"""
        guarded=r"""        if not asking and not self.mandate and not self.cancelled_order and self.cart_lines and answer in (words,{'value':words},{'reply':words}) and re.fullmatch(r'(?:yes[,.!]? )?i approve (?:this|the) (?:basket|cart|order)(?:[.!] (?:go ahead and )?place the order)?[.!]?',words.strip(),re.I) and re.fullmatch(r'(?:your (?:cart|basket) is (?:ready|complete)\. do you approve it|do you approve (?:the|this) (?:(?:full|complete) )?(?:cart|basket))(?: for purchase| so i can (?:purchase(?: it)?|place the order))\?(?: (?:please )?(?:answer|reply) yes (?:or no|to (?:buy|approve|confirm|proceed|purchase|place the order))\.?)?',text.strip(),re.I):asking=True
"""
        t=once(t,a,(draft if "x" in letters else guarded)+a)
    return t


def make(dest):
    raw=(F/"agent_v40.py").read_bytes()
    assert len(raw)==898449 and sha256(raw).hexdigest()==PIN
    for name in ("agent.py","dist/agent.py"):
        assert subprocess.check_output(["git","show",REV+":forks/fork_2/"+name],cwd=F)==raw
    src=raw.decode()
    arms=dict(base=BASE["control"](),u40=src)
    for n in range(1,len(KEY)+1):
        for letters in combinations(KEY,n):
            key="".join(letters)
            arms[key]=edit(src,key)
            assert all(edit(arms[key.replace(k,"") or "u40"],k)==arms[key] for k in key)
    for key in ("x","a","ra",KEY+"a"):
        arms[key]=edit(src,key)
    def scope(t):
        root=ast.parse(t)
        out={}
        for c in root.body:
            if isinstance(c,ast.ClassDef):
                for f in c.body:
                    if isinstance(f,ast.FunctionDef) and (c.name,f.name) in (("Interview","note_reply"),("CartLines","note_cart")):
                        out[c.name+"."+f.name]=sha256(ast.dump(f).encode()).hexdigest()
                        f.body=[]
        return ast.dump(root),out
    before,one=scope(src)
    after,two=scope(arms[KEY])
    assert before==after and len(one)==2 and all(one[k]!=two[k] for k in one)
    result=BASE["save"](dest,arms)
    return dict(result,selected=KEY,control40=PIN,revision=REV,methods=[one,two])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),indent=1))
