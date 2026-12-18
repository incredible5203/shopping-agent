"""Construct disposable source variants for the v36 residual study, with a reversible layout pass."""
import ast
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import io, json, runpy, sys, tokenize

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"v36-plan"
SOURCE=runpy.run_path(str(OLD/"sources-Codex.py"))
PIN="7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2"
HASH=lambda data:sha256(data).hexdigest()
T=SOURCE["B"]["LAYOUT"]["T"]


def original():
    text=SOURCE["apply"](SOURCE["B"]["compact"](SOURCE["B"]["control"]()),"qrsec")
    assert HASH(text.encode())==PIN
    return text


def compact(text, minimum=4):
    # Only horizontal spaces immediately following comma tokens outside formatted strings.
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
        if not depth and t.type==tokenize.OP and t.string=="," and lines[i-1][j:j+1]==" ":
            pos[i].append(j)
    edits={i:js for i,js in pos.items() if len(js)>=minimum}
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


def once(text,old,new):
    assert old!=new and text.count(old)==1,old
    return text.replace(old,new)


def intake(text,broad=False):
    anchor="                terms = [re.fullmatch("
    if broad:
        guard="""                entries=[x for x in entries if x.startswith(('do not check out if','do not pay if'))]
"""
    else:
        guard=r"""                banned=[x for x in entries if re.fullmatch(r"(?:please )?(?:never|do not|don't) (?:pay|check out|place the order)",x)]
                if banned:
                    entries=[x for x in entries if x not in banned and not re.fullmatch(r'(?:i prefer|the recipient likes) [\w-]+(?: [\w-]+){0,2}',x)]
"""
        record="                    self.pay_term = min(int(t[1]) for t in terms),False"
        text=once(text,record,record+"\n                    if banned:self.price_hold=True")
        set_scope="        self.mandate = self.request_scope()"
        text=once(text,set_scope,set_scope+" or ('hold' if getattr(self,'price_hold',False) else '')")
    return once(text,anchor,guard+anchor)


def replies(text,scope=True,strict=False):
    # Let the existing conditional reader and the spending ledger own explicit replacements.
    anchor="            if revise or scoped or limit!='' and w and q and ("
    if scope:
        patch=r"""            simple=direct or answer=={'reply':words,'sent':True}
            current=active and simple and not self.order_events
            revise=revise or current and not limit and re.fullmatch(r'what is your (?:latest |new )?(?:total )?price limit\?',text.strip(),re.I)
"""
        text=once(text,anchor,patch+anchor)
    point="            if self.held_grant and direct and topic and ("
    rule=r"""            if current and not self.pay_term:
                yes=instruction in ('yes','i approve','yes, proceed','go ahead')
                keep=re.fullmatch(r"(?:i prefer [\w-]+(?: [\w-]+){0,2}|size [\w-]+|[\w-]+(?: is fine|, please| would be nice))",instruction)
                veto=re.fullmatch(r"(?:no,? |please )?(?:never|do not|don't) (?:check out|pay|place (?:the|my) order)(?: now)?",instruction)
                grant=re.fullmatch(r'(?:please |you may )?(?:check out|pay|buy|place (?:the|my) order)(?: now)?',instruction)
                if topic and (yes or keep or veto or grant) or yes and limit and not re.fullmatch(r'(?:may|can|shall|should) i (?:check out|place (?:the|your) order) and (?:ignore|waive) (?:your|the previous) (?:ceiling|price limit)\?',text.strip(),re.I):
                    self.pay_term=active
                    if self.msg_used==getattr(self,'term_turn',0)+1:self.term_turn=self.msg_used
                    if limit=='stop' or keep or yes and (not topic or text.lower().startswith('any ')):self.mandate=limit
                    if veto and self.mandate!='stop':self.mandate='hold'
"""
    if not scope:
        rule="            current=active and direct and topic and not self.order_events\n"+rule
    if strict:
        rule="""            if active and not self.pay_term:self.pay_term=active
"""
    return once(text,point,rule+point)


def make(dest):
    text=original()
    room,layout=compact(text)
    trial=replies(intake(room))
    assert trial==intake(replies(room))
    arms=dict(base=SOURCE["B"]["control"](),qrsec=text,layout=room,intake=intake(room),
              replies=replies(room),joint=trial,blanket=replies(intake(room,True),strict=True))
    data=SOURCE["B"]["save"](dest,arms)
    return dict(data,selected="joint",layout=layout,components={})


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),indent=1))
