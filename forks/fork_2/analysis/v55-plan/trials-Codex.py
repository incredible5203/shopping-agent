"""Temporary comparisons for the immutable v54. Install none of these sources."""
import json,sys,runpy,ast,re
from pathlib import Path
from hashlib import sha256
F=Path("forks/fork_2")
A=F/"analysis"
OLD=runpy.run_path(str(A/"v54-plan/trials-Codex.py"))
B=OLD["OLD"]["B"]
once=OLD["once"]
PIN="da9084a5f15107803eb33532a49a82473374249eee36d72f0fb6ac91161b1b99"
ARMS=("d","u","s","t","n","r","g","a","stn","ds","dstn","dstnr","ustn","ustnr","un","b","h","j")


def change(src,key):
    if key in ("d","u","a","b"):
        # Keep the original refusal and pending-write branches. Do not classify a shared tool as a cart.
        marker="        if name==self.role('cart') and (self.chosen or self.choice_due()):\n"
        cond="self.opening_block(True)"
        if key in ("d","u"):cond+=" and self.opening_block(False)"
        if key=="b":cond="re.search(r'(?i)leave my cart alone|do not edit (?:my|the) (?:cart|basket)',self.request)"
        forward="self.held_call=" if key!="u" else ""
        insert=f"""        if name and name==self.role('cart') and list(self.roles.values()).count(name)==1 and {cond}:
            self.edit_hold={forward}'Shopping cancelled'
            return
"""
        return once(src,marker,insert+marker)
    if key=="s":
        return once(src,r"pay(?: for (?:it|this|the order))? myself",r"(?:pay(?: for (?:it|this|the order))?|settle the bill|cover the (?:bill|cost)) myself")
    if key in ("t","j"):
        when="(?: after lunch|next week)?" if key=="j" else "(?: (?:after (?:breakfast|lunch|dinner|work)|next (?:week|month)|tomorrow|tonight))?"
        return once(src,' myself)",s):\n                if not edit:found=True',
                    ' myself'+when+')",s):\n                if not edit:found=True')
    if key=="n":
        return once(src,"elif s not in ('it is a gift','use my default address'):return False",
                    '''elif s not in ('it is a gift','it is for a gift',"it's a present",'it is a present','use my default address'):return False''')
    if key=="h":
        return once(src,"        if not tail or any(not re.fullmatch(r'[\\w -]+',i.name) for i in self.items):return False",
                    """        if re.search(r"pay .*myself|settle the bill|cover the cost|do not pay",self.request,re.I):return not edit
        if not tail or any(not re.fullmatch(r'[\\w -]+',i.name) for i in self.items):return False""")
    if key=="g":
        return once(src,"Sorry, nothing in the store meets all of your requirements, so I am not buying anything.","No order placed.")
    if key=="r":
        marker="            self.plain_decline(value,out,key,spec)\n"
        return once(src,marker,marker+'''            if (key=='reason' and name==self.role('refuse') and list(self.roles.values()).count(name)==1
                    and name!=self.role('buy') and spec.get('type')=='string' and set(spec)<={'type','description','maxLength'}
                    and spec.get('maxLength',200)>=16 and self.brief.get('quiet_decline') is not False
                    and (getattr(self,'checkout_blocked','')=='Payment withheld' or getattr(self,'edit_hold','')=='Shopping cancelled')
                    and self.opening_block(False)):out[key]='No order placed.'
''')
    raise ValueError(key)


def build(text,key):
    for action in key:text=change(text,action)
    return text


def main(folder):
    raw=(F/"agent_v54.py").read_bytes()
    assert len(raw)==898500 and sha256(raw).hexdigest()==PIN
    text=raw.decode()
    arms=dict(base=B["control"](),u54=text)
    for k in ARMS:
        trial=build(text,k)
        assert trial==build(text,k[::-1])
        block=trial[trial.index("    def opening_block("):trial.index("    def act(")]
        for node in ast.walk(ast.parse("class Methods:\n"+block)):
            if isinstance(node,ast.Call) and getattr(node.func,"attr","")=="fullmatch" and isinstance(node.args[0],ast.Constant):
                re.compile(node.args[0].value)
        arms[k]=trial
    return dict(B["save"](folder,arms),reference=PIN)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
