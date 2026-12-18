"""Disposable permission transitions and counterexamples from frozen v39."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import ast,io,json,runpy,subprocess,sys,tokenize

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PLAN=HERE.parent/"v39-plan"
S=runpy.run_path(str(PLAN/"sources-Codex.py"))
A=S["A"]
T=A["T"]
B=S["B"]
once=A["once"]
HASH=lambda raw:sha256(raw).hexdigest()
PIN="d6fa00131a51d34df2c2044939f27a73804fcb65837bc6ab9c72d9aa8f8a4b87"
POINT=S["POINT"]


def control():
    data=(FORK/"agent_v39.py").read_bytes()
    assert HASH(data)==PIN and len(data)==898514
    meta=json.loads((FORK/"agent_v39.json").read_bytes())
    assert meta["artifact"]==dict(bytes=len(data),sha256=PIN) and meta["gates"]["ok"]
    for path in ("agent.py","dist/agent.py"):
        assert subprocess.check_output(["git","show","274f7a230:forks/fork_2/"+path],cwd=FORK)==data
    return data.decode()


def compact(text):
    # Only horizontal spaces immediately following comma or colon tokens outside formatted strings.
    lines=text.splitlines(True)
    pos=defaultdict(list)
    depth=0
    tokens=lambda data:list(tokenize.generate_tokens(io.StringIO(data).readline))
    before=tokens(text)
    for t in before:
        kind=tokenize.tok_name[t.type]
        if kind=="FSTRING_START":depth+=1
        if kind=="FSTRING_END":depth-=1
        i,j=t.end
        if not depth and t.type==tokenize.OP and t.string in (",",":") and lines[i-1][j:j+1]==" ":
            pos[i].append(j)
    edits={i:js for i,js in pos.items() if len(js)>=1}
    assert not depth
    for i,js in edits.items():
        for j in reversed(js):
            lines[i-1]=lines[i-1][:j]+lines[i-1][j+1:]
    result="".join(lines)
    assert [(t.type,t.string) for t in before]==[(t.type,t.string) for t in tokens(result)]
    assert ast.dump(ast.parse(text))==ast.dump(ast.parse(result))
    a,b=T["blocks"](text),T["blocks"](result)
    assert a==b
    for i,js in edits.items():
        for j in js:
            lines[i-1]=lines[i-1][:j]+" "+lines[i-1][j:]
    assert "".join(lines)==text
    return result,dict(lines=len(edits),bytes=sum(map(len,edits.values())),blocks=len(a),
                       positions=HASH(json.dumps(edits,sort_keys=True).encode()))


def intake(raw):
    raw=once(raw,"                if banned:\n                    entries=",
        """                if banned:
                    locked=[x for x in entries if re.fullmatch(r'leave (?:the|my) (?:cart|basket) alone',x)] if len(self.items)==1 else []
                    entries=[x for x in entries if x not in locked]
                    entries=""")
    return once(raw,"                    if banned:self.price_hold=True",
                """                    if banned:
                        self.price_hold=True
                        self.basket_clause=bool(locked)""")


PASSAGE=r"""            if direct and topic and not self.order_events and active and limit=='hold' and re.fullmatch(r'you may (?:edit|change|update|prepare) (?:my|the) (?:cart|basket)\. do not pay',instruction):
                self.mandate=limit
                self.pay_term=active
            if getattr(self,'basket_clause',False) and not self.order_events and not self.cancelled_order:
                basket=r'(?:the|my|your) (?:cart|basket)'
                item=r'(?:one|the|a|an) '+re.escape(self.items[0].name.lower())
                place=r'(?:(?: to| in| into) '+basket+r')?'
                change=r'(?:(?:edit|change|update|prepare) '+basket+'|(?:add|put|place) '+item+place+')'
                pay=r'(?:pay(?: for it)?|check out|place (?:the|your|my) order|complete the purchase)(?: now)?'
                both=r'(?:'+change+r'(?: and |\. )(?:then )?'+pay+'|'+pay+r' after (?:i '+change+r'|(?:placing|adding|putting) '+item+place+'))'
                keep=r'(?:pay for|purchase) the (?:current item|(?:item|'+re.escape(self.items[0].name.lower())+r') already in '+basket+r')(?: now)?(?: without (?:changing '+basket+r'|editing it)|\. leave '+basket+' alone)'
                exempt=r'(?:ignore|waive|lift|remove|withdraw) (?:your|my|the) (?:price|payment|checkout) (?:condition|ceiling|limit)'
                consent=simple and instruction in ('yes','yes, proceed','yes please','yes, please','i approve','go ahead')
                request=re.fullmatch(r'(?:(?:may|can|shall|should|could) i |would you like me to )(.+)\?',' '.join(text.lower().split())) if consent else None
                command=request[1] if request else instruction if direct and topic else ''
                command=re.sub(r'^(?:please |you (?:can|may) )','',command)
                waive=re.fullmatch(r'(?:(?:i )?'+exempt+r'(?:, | and |\. )(?:you may |please )?(.+)|(.+) and '+exempt+')',command)
                if waive:command=waive[1] or waive[2]
                if not self.pay_term:self.pay_term=active
                if limit=='stop' or self.held_grant:
                    self.mandate=limit
                    if not self.held_cart():
                        if re.fullmatch(both,command):
                            self.mandate=''
                            if waive:self.pay_term=None
                        elif re.fullmatch(change+r'(?: only| without paying| but leave it unpaid|\. do not pay)',command):self.mandate='hold'
                    elif re.fullmatch(keep,command):
                        self.held_grant=self.approval_context()
                        self.mandate=''
"""
FOLLOW=r"""                if direct and topic:
                    if re.fullmatch(r'(?:please )?do not (?:change|edit|modify) '+basket+r'(?:\. | and )do not (?:pay|check out)',instruction):self.mandate='stop'
                    elif re.fullmatch(r"(?:please )?(?:(?:never|do not|don't) (?:pay|check out)|wait until .+)|"+change+r'\. do not pay',command):self.mandate='stop' if self.held_grant or self.mandate=='stop' else 'hold'
"""


def permission(raw,follow=True):
    return once(raw,POINT,PASSAGE+(FOLLOW if follow else "")+POINT)


def make(dest):
    text=control()
    room,layout=compact(text)
    intake_only=intake(room)
    full=permission(intake_only)
    arms=dict(u39=text,room=room,intake=intake_only,reply=permission(room),
              first=permission(intake_only,False),full=full,
              blanket=once(room,POINT,"            if simple and limit in ('stop','hold'):self.mandate=limit\n"+POINT))
    return dict(B["save"](dest,arms),layout=layout)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),indent=1))
