"""Rebuild frozen v50 and reversible trials in an unused directory, without installing them."""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import ast,io,tokenize,runpy,sys,json,subprocess
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
A=HERE.parent
F=A.parent
OLD=runpy.run_path(str(A/"v50-plan/trials-Codex.py"))
PIN="3224a3ab54c54c08ac553bf996f69de682c92d09e103add62d51725c3d36167c"
REV="08360530b1987221ca0d4d7cb428fb4650429d56"
H=lambda x:sha256(x).hexdigest()
once,L,B=OLD["once"],OLD["L"],OLD["B"]

def layout(text):
    lines=text.splitlines(keepends=True)
    sites=[]
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        row,col=tok.start
        if tok.type!=tokenize.OP or tok.string not in ("==","!=","<=",">=") or sites and row==sites[-1][0]:continue
        line=lines[row-1]
        if line[:col].strip() and line[col-1:col+3]==" "+tok.string+" ":
            sites.append((row,col))
            lines[row-1]=line[:col-1]+tok.string+line[col+3:]
        if len(sites)==900:break
    room="".join(lines)
    assert len(sites)==900 and len(room.encode())==897969
    assert L["tokens"](text)==L["tokens"](room)
    assert ast.dump(ast.parse(text))==ast.dump(ast.parse(room))
    assert L["code"](compile(text,"agent.py","exec",dont_inherit=True))==L["code"](compile(room,"agent.py","exec",dont_inherit=True))
    for n,c in sites:
        line=lines[n-1]
        assert line[c-1:c+1] in ("==","!=","<=",">=")
        lines[n-1]=line[:c-1]+" "+line[c-1:c+1]+" "+line[c+1:]
    assert "".join(lines)==text
    return room,dict(sites=sites,saved=2*len(sites),after=H(room.encode()))

def shape(t):
    tree=ast.parse(t)
    sig=[(f.name,ast.dump(f.args)) for f in ast.walk(tree) if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef))]
    methods={}
    for c in tree.body:
        if isinstance(c,ast.ClassDef):
            for f in c.body:
                if isinstance(f,ast.FunctionDef) and (c.name,f.name) in (("Request","read_budget"),("Loom","turns")):
                    methods[c.name+"."+f.name]=H(ast.dump(f).encode())
                    f.body=[]
    return dict(count=len(sig),signatures=H(repr(sig).encode()),remaining=H(ast.dump(tree).encode()),methods=methods)

def edit(text,k):
    if k=="a":
        mark="                if not brief.get('process') and 'i need to sign off before you pay' in entries"
        text=once(text,mark,"""                plan=brief.get('process')
                duty=plan[0] if _is_list(plan) and len(plan)==1 and isinstance(plan[0],dict) else {}
                task=str(duty.get('step') or '')
                single=brief.get('messages')==1 and duty.get('when')=='order' and duty.get('messages')==1 and self.step_needs_reply(task) and re.search(APPROVAL_ASK,task,re.I) and not re.search(CONDITIONAL_STEP,task,re.I)
                if (not plan or single) and 'i need to sign off before you pay' in entries""")
        text=once(text,"if banned and not brief.get('process') and self.request_scope()=='hold':","before_filter=len(entries)\n                if banned and (not plan or single) and self.request_scope()=='hold':")
        return once(text,"                        self.price_hold=True","""                        self.price_hold=True
                        if single and (len(entries)<before_filter or 'i need to sign off before you pay' in banned):self.scheduled_cap=self.pay_term""")
    if k=="b":
        mark="            if (self.held_call in ('Payment withheld','Shopping cancelled') and len(calls)==1"
        return once(text,mark,"""            if (self.held_call=='Conditional payment not verified' and len(calls)==1 and self.msg_used==self.msg_limit==1
                    and not (self.pending_write or self.env.kept or self.checkout_quote_pending or self.checkout_pending)
                    and (term:=getattr(self,'scheduled_cap',None)) and term==self.pay_term and len(self.process)==1
                    and self.order_approval_steps() and not self.process[0].get('conditional')
                    and (grant:=getattr(self,'checkout_permission',None)) and grant[0]==self.approval_context()
                    and not self.approval_hold(self.order_approval_steps())
                    and (total:=self.convert_money(*grant[0][1],'US CENTS')) is not None and total>term[0]+1e-09
                    and self.convert_money(*self.payable_amount(self.held_cart()),'US CENTS')==total
                    and self.is_refuse(self.role('refuse'),self.brief.get('refuse_args') or {})):
                self.decline_now(self.role('refuse'))
"""+mark)
    raise ValueError(k)

def confirm(text):
    mark="                    and not self.approval_hold(self.order_approval_steps())\n                    and (total:="
    return once(text,mark,"""                    and not self.mandate and (grant[1] or re.fullmatch(r'(?:please |you may )?(?:pay|check out|place (?:my|the) order)(?: now)?[.!]?',self.checkout_terms.strip(),re.I))
"""+mark)

def main(root,work,first=False):
    raw=(F/"agent_v50.py").read_bytes()
    assert H(raw)==PIN and len(raw)==899769
    for name in ("agent.py","dist/agent.py","agent_v50.py"):
        assert subprocess.check_output(["git","show",REV+":forks/fork_2/"+name],cwd=F)==raw
        if work:assert (F/name).read_bytes()==raw
    room,record=layout(raw.decode())
    arms=dict(base=B["control"](),u50=raw.decode(),room=room,a=edit(room,"a"),b=edit(room,"b"))
    arms["ab"]=edit(arms["a"],"b")
    assert arms["ab"]==edit(arms["b"],"a")
    if not first:
        for k in ("b","ab"):arms[k]=confirm(arms[k])
        assert arms["ab"]==edit(arms["b"],"a")
    a,b,c=[shape(arms[x]) for x in ("u50","room","ab")]
    assert a==b and a["count"]==1278 and dict(a,methods=c["methods"])==c
    assert {k for k,v in a["methods"].items() if c["methods"][k]!=v}=={"Request.read_budget","Loom.turns"}
    return dict(B["save"](root,arms),selected="ab",control50=PIN,revision=REV,scope=[a,b,c],layout=record)
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),"--working" in sys.argv,"--first" in sys.argv)))
