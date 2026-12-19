"""Generate disposable policy comparisons from the pinned v55 source."""
from hashlib import sha256
from pathlib import Path
import runpy,sys,json,ast

F=Path("forks/fork_2")
A=F/"analysis"
T=runpy.run_path(str(A/"v55-plan/trials-Codex.py"))
PIN="d7c23cf16fd5ff97ecb533bf12570368a5957af6419ceaaf641367215a1c441f"
once=T["once"]


def edit(text,arm):
    if arm=="p":
        # Interpret only a price prohibition verified on this exact customer turn.
        start=text.index("        if held := self.reply_holds(batch[0][2]):",text.index("    def tell_total("))
        end=text.index("        return f'Q:",start)
        before=text[start:end]
        assert before.count("self.refused_baskets")==1 and before.count("notice_limit")==1
        return text[:start]+"""        if ((rule:=getattr(self,'notice_limit',None)) and rule[:2]==(self.msg_used,self.step)
                and not self.mandate and not getattr(self,'pay_term',None) and total[1]=='US CENTS'):
            self.pay_term=rule[2]
            if total[0]>rule[2][0] or rule[2][1] and total[0]==rule[2][0]:
                self.mandate='hold'
                self.final_notice=self.total_told,self.step
        elif held := self.reply_holds(batch[0][2]):
            self.refused_baskets[self.basket_sig()]=held[:300]
            self.checkout_permission=None
"""+text[end:]
    if arm=="q":
        guard=" and total[1]=='US CENTS'):\n            self.pay_term=rule[2]"
        return once(edit(text,"p"),guard," and total[1]=='US CENTS'\n                and len(self.items)==1 and self.item_pick(1)=='any' and not self.bound and not self.needs_now()):\n            self.pay_term=rule[2]")
    if arm=="c":
        text=once(text,"        self.review_updates={}\n","        self.review_updates={}\n        self.observed_attrs={}\n")
        text=once(text,"                    old=self.rows[ident]\n","                    old=self.rows[ident]\n                    self.observed_attrs[ident]=node.get('attributes')\n")
        return once(edit(text,"n"),"            a=self.row(ident).get('attributes')","            a=self.observed_attrs.get(ident)")
    if arm=="n":
        marker="        if state=='unresolved' and not known and not self.described(owner,need):\n"
        return once(text,marker,"""        if state=='unresolved' and not known and not self.detail(ident):
            a=self.row(ident).get('attributes')
            if isinstance(a,dict) and len(a)==1 and value.strip() and a.get(prop.strip())=='not '+value.strip():state='confirmed'
"""+marker)
    if arm=="b":
        return once(text,"        unknown={k for k,r in facts.items() if r['state']=='proof_required'}","        unknown=set()")
    if arm=="f":
        return once(text,"    best=None\n    for value in node.values():\n        if isinstance(value,dict) and len(value)>=2:",
                    """    small=node.get('attributes')
    if isinstance(small,dict) and len(small)==1 and all(_scalar(v) for v in small.values()):return small
    best=None
    for value in node.values():
        if isinstance(value,dict) and len(value)>=2:""")
    if arm=="l":
        return once(text,"        if held := self.reply_holds(batch[0][2]):",
                    "        if 'if' not in str(batch[0][2]).lower() and (held := self.reply_holds(batch[0][2])):")
    raise KeyError(arm)


def build(text,arm):
    for k in arm:text=edit(text,k)
    return text


def main(folder,source):
    text=source.read_text()
    assert len(text.encode())==899449 and sha256(text.encode()).hexdigest()==PIN
    arms=dict(base=T["B"]["control"](),u55=text)
    for k in ("p","n","pn","b","f","l","c","cp","q","cq"):
        arms[k]=build(text,k)
        assert arms[k]==build(text,k[::-1])
        compile(arms[k],k,"exec")
    return dict(T["B"]["save"](folder,arms),reference=PIN,selected="c")


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else F/"agent_v55.py"),indent=1))
