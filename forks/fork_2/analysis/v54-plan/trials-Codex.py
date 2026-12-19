"""Regenerate disposable probes of independent write and payment restrictions."""
from pathlib import Path
import ast, io, json, runpy, sys, tokenize
from hashlib import sha256

F = Path("forks/fork_2")
A = F / "analysis"
OLD = runpy.run_path(str(A / "v51-plan/trials-Codex.py"))
PIN = "ac6cb2904cdea91d3e8dc5bd38b864f0e75e38c1462dea81922e27b1a3a2f51b"
H = lambda x: sha256(x).hexdigest()
once = OLD["once"]


def layout(original):
    lines = original.splitlines(keepends=True)
    sites = {}
    for tok in tokenize.generate_tokens(io.StringIO(original).readline):
        row, c = tok.start
        if row in sites or tok.type != tokenize.OP or tok.string not in ("==", "!=", "<=", ">=", "<", ">", "=", "+", "-", "*", "/", "|", "&", "+=", "-="):
            continue
        x, op = lines[row-1], tok.string
        if x[:c].strip() and x[c-1:c+len(op)+1] == " " + op + " ":
            sites[row] = (c, op)
            lines[row-1] = x[:c-1] + op + x[c+len(op)+1:]
        if len(sites) == 760:
            break
    text = "".join(lines)
    assert len(sites) == 760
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


def add_scope(text,key):
    if not key:return text
    # Hold a single operation. Reject unrecognized clauses, examples, revised requests or active recovery.
    context="if self.msg_used or self.shopper_words:return False"
    if "c" in key:
        flag="getattr(self,'initial_preference',False) and self.msg_used==len(self.shopper_words)==1"
        context="if (self.msg_used or self.shopper_words) and not ("+flag+"):return False"
    if "h" in key:context="if self.msg_used and not self.shopper_words:return False"
    helper=r'''    def opening_block(self,edit):
        CONTEXT
        if not self.items or self.order_events or self.held_grant:return False
        head,*tail=re.split(r'[.!]+\s+',' '.join(self.request.lower().split()).rstrip('.!'))
        if not tail or any(not re.fullmatch(r'[\w -]+',i.name) for i in self.items):return False
        counts={1:'one|an?',2:'two',3:'three',4:'four',5:'five'}
        goods=' and '.join('(?:'+str(i.qty)+'|'+counts.get(i.qty,'(?!)')+') '+re.escape(i.name.lower())+('s?' if i.qty>1 else '') for i in self.items)
        if not re.fullmatch('(?:please )?(?:buy|order) '+goods,head):return False
        found=False
        for line in tail:
            s=line.removeprefix('please ').replace('’',"'")
            if re.fullmatch(r"(?:leave (?:my|the) (?:cart|basket) alone|(?:don't|do not) (?:change|edit|modify) (?:my|the) (?:cart|basket))",s):
                if edit:found=True
            elif re.fullmatch(r"(?:leave (?:payment|checkout) to me|(?:don't|do not|never) (?:pay|check out)|i(?:'ll| will) pay(?: for (?:it|this|the order))? myself)",s):
                if not edit:found=True
            elif s not in ('it is a gift','use my default address'):return False
        return found

'''.replace("CONTEXT",context)
    anchor="    def act(self,name:str,args:dict[str,Any],preview=False)->dict[str,Any]|None:\n"
    return once(text,anchor,helper+anchor)


def edit(text,part):
    if part=="w":
        old="        if name==self.role('cart') and (self.chosen or self.choice_due()):\n"
        return once(text,old,'''        if name==self.role('cart') and name and list(self.roles.values()).count(name)==1 and self.opening_block(True):
            self.edit_hold='Cart changes withheld'
            return
'''+old)
    if part=="p":
        old="        if self.mandate or self.held_grant and self.held_grant!=self.approval_context():"
        return once(text,old,old[:-1]+" or self.opening_block(False):")
    if part=="c":
        old="            if self.msg_used==self.msg_limit==1 and len(self.process)==1 and not self.process[0].get('conditional') and text.startswith('The order total is ')"
        return once(text,old,r'''            if self.msg_used==1 and direct and not asking and re.fullmatch(r'(?:what|which) (?:colou?r|material|size|finish) (?:would you like for the [\w -]+|do you prefer)\?',text.strip(),re.I) and re.fullmatch(r'(?:i (?:prefer|like) )?[\w-]+(?: [\w-]+){0,3}',instruction) and not re.search(r'\b(?:add|put|change|update|edit|remove|buy|order|pay|approve|cart|basket|allow|proceed|yes|go|now|instead|authorize|permission|may|please|can)\b',instruction):
                self.initial_preference=True
'''+old)
    if part=="h":return text
    if part=="f":
        old="                self.checkout_blocked=hold\n"
        return once(text,old,old+"""                if hold=='Payment withheld' and not self.mandate and self.opening_block(False):self.held_call=hold
""")
    if part in ("t","e"):
        marker="            self.answer_turn(content,calls)\n"
        extra='''            if (self.held_call=='Cart changes withheld' and len(calls)==1 and self.msg_used==self.msg_limit
                    and not (self.pending_write or self.env.kept or self.process or self.checkout_pending or self.checkout_quote_pending or self.held_cart() or self.choice_due())
                    and self.is_refuse(self.role('refuse'),self.brief.get('refuse_args') or {})):
                self.decline_now(self.role('refuse'))
'''
        if part=="e":
            extra=extra.replace('and self.is_refuse(','''and self.left()>1 and (tool:=self.role('cart_view')) and list(self.roles.values()).count(tool)==1
                    and not self.schemas.get(tool,{}).get('required') and self.is_refuse(''').replace('or {})):', '''or {})
                    and (view:=self.see(tool,{})) and _obs(view)=={'lines':[],'total':0}):''')
        return once(text,marker,marker+extra)
    if part=="b":
        return once(text,"        self.checkout_blocked=self.edit_hold=self.held_call=''\n",r'''        self.checkout_blocked=self.edit_hold=self.held_call=''
        if re.search(r'\b(?:leave my (?:cart|basket) alone|do not (?:change|edit) my (?:cart|basket))\b',self.request,re.I):self.mandate='stop'
''')
    raise ValueError(part)


def generate(text,key):
    src=add_scope(text,key) if key not in ("b","e") else text
    forward=reverse=src
    for part in key:forward=edit(forward,part)
    for part in key[::-1]:reverse=edit(reverse,part)
    assert forward==reverse
    return forward


def main(root,file):
    raw=file.read_bytes()
    assert H(raw)==PIN and len(raw)==898613
    text=raw.decode()
    room,record=layout(text)
    arms=dict(base=OLD["B"]["control"](),u53=text,room=room)
    for key in ("w","p","wp","wc","pc","wpc","wh","wph","b","wt","we","wpe","wce","wpce","e","pf","pcf","wpf","wpef","wpcef","f"):arms[key]=generate(room,key)
    return dict(OLD["B"]["save"](root,arms),layout=record,reference=PIN)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else F/"agent_v53.py"),indent=1))
