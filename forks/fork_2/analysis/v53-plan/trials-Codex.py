"""Test scoped payment terms and scalar dimensions outside the working agent."""
from pathlib import Path
import ast, io, json, runpy, subprocess, sys, tokenize
from hashlib import sha256

F = Path("forks/fork_2")
A = F / "analysis"
OLD = runpy.run_path(str(A / "v51-plan/trials-Codex.py"))
PIN = "6b740174b35e234b89927021e1f383bae91fbc212053003d7befc6ecb4a0e163"
H = lambda x: sha256(x).hexdigest()
once = OLD["once"]


def layout(original):
    lines = original.splitlines(keepends=True)
    sites = {}
    for tok in tokenize.generate_tokens(io.StringIO(original).readline):
        row, c = tok.start
        if row in sites or tok.type != tokenize.OP or tok.string not in ("==", "!=", "<=", ">=", "<", ">", "=", "+", "-"):
            continue
        x, op = lines[row-1], tok.string
        if x[:c].strip() and x[c-1:c+len(op)+1] == " " + op + " ":
            sites[row] = (c, op)
            lines[row-1] = x[:c-1] + op + x[c+len(op)+1:]
        if len(sites) == 560:
            break
    text = "".join(lines)
    assert len(sites) == 560
    assert OLD["L"]["tokens"](original) == OLD["L"]["tokens"](text)
    assert ast.dump(ast.parse(text)) == ast.dump(ast.parse(original))
    def code(x):
        return OLD["L"]["code"](compile(x, "agent.py", "exec", dont_inherit=True))
    assert code(original) == code(text)
    for row, (c, op) in sites.items():
        x = lines[row-1]
        assert x[c-1:c-1+len(op)] == op
        lines[row-1] = x[:c-1] + " " + op + " " + x[c-1+len(op):]
    assert "".join(lines) == original
    return text, dict(count=len(sites), saved=len(original.encode())-len(text.encode()),
                      positions=H(json.dumps(sites).encode()))


def edit(text,part):
    if part in ("s","p"):
        draft=edit(text,"r" if part=="s" else "b")
        for marker in ("and not active and not self.pay_term and (m:=re.fullmatch", "and not self.mandate and not self.pay_term and total[1]=='US CENTS'"):
            draft=once(draft,marker,marker.replace("self.pay_term","getattr(self,'pay_term',None)"))
        return draft
    if part=="a":
        return once(text,"i(?: will|['’]ll) (?:pay|handle payment) myself)",
                         "i(?: will|['’]ll) (?:pay(?: for (?:it|this|the order))?|handle payment) myself)")
    if part in ("b","r"):
        mark="                    self.notice_veto=self.msg_used,self.step\n"
        text=once(text,mark,mark+r"""                elif isinstance(node,str) and not active and not self.pay_term and (m:=re.fullmatch(r"(?:please )?(?:do not|don['’]t) (?:pay|check out) if (?:it|the (?:order )?total) (exceeds|is over|is above|is at least) ([0-9]{1,9}) us cents",' '.join(node.lower().split()).rstrip('.!'))):
                    self.notice_limit=self.msg_used,self.step,(int(m[2]),m[1]=='is at least')
""")
        mark="        if held := self.reply_holds(batch[0][2]):\n"
        if part=="r":
            mark="            self.refused_baskets[self.basket_sig()]=held[:300]\n            self.checkout_permission=None\n"
            return once(text,mark,mark+"""        elif ((rule:=getattr(self,'notice_limit',None)) and rule[:2]==(self.msg_used,self.step)
                and not self.mandate and not self.pay_term and total[1]=='US CENTS'
                and (total[0]>rule[2][0] or rule[2][1] and total[0]==rule[2][0])):
            self.mandate='hold'
            self.final_notice=self.total_told,self.step
""")
        assert text.count(mark)==1
        return once(text,mark,"""        rule=getattr(self,'notice_limit',None)
        if rule and rule[:2]==(self.msg_used,self.step) and not self.mandate and not self.pay_term and total[1]=='US CENTS':
            self.pay_term=rule[2]
            if total[0]>rule[2][0] or rule[2][1] and total[0]==rule[2][0]:
                self.mandate='hold'
                self.final_notice=self.total_told,self.step
        elif held := self.reply_holds(batch[0][2]):
""")
    if part=="c":
        mark="        if not pairs or not value:return False\n"
        return once(text,mark,mark+r"""        if len(pairs)==1 and prop.lower()==pairs[0][0].lower() and prop.lower() in ('length','height','width','depth','diameter','thickness'):
            def mm(x):
                m=re.fullmatch(r'([1-9][0-9]{0,5}) *(mm|cm)',x.strip(),re.I)
                return m and int(m[1])*(10 if m[2].lower()=='cm' else 1)
            if (v:=mm(value)) and v==mm(pairs[0][1]):return True
""")
    raise ValueError(part)


def make(text):
    room,record=layout(text)
    arms=dict(base=OLD["B"]["control"](),u52=text,room=room)
    for key in ("a","b","ab","c","ac","bc","abc","r","ar","cr","acr","s","as","p","ap","cp","acp","cs","acs"):
        forward=reverse=room
        for part in key:forward=edit(forward,part)
        for part in key[::-1]:reverse=edit(reverse,part)
        assert forward==reverse
        arms[key]=forward
    return arms,record


def main(root,file):
    data=file.read_bytes()
    assert H(data)==PIN and len(data)==898931
    arms,record=make(data.decode())
    for k,v in arms.items():
        assert len(v.encode())<900000,(k,len(v.encode()))
    return dict(OLD["B"]["save"](root,arms),layout=record,reference=PIN,selected="as")


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else F/"agent_v52.py"),indent=1))
