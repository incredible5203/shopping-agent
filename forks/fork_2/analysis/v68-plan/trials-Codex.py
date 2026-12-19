"""Regenerate isolated trials and prove the token-preserving capacity change."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import sys,tokenize,io,ast,types,runpy,json
A=Path("forks/fork_2/analysis")
F=A.parent
B=runpy.run_path(str(A/"v36-plan/baseline-Codex.py"))
PIN="ea18f9d8d4d3cda3421e09a39f9c1f54308e2c4600edec5c0efed0463be3577b"
H=lambda x:sha256(x.encode()).hexdigest()
ARMS="layout d q qd cost timing wide stay broad".split()


def one(src,old,new):
    assert src.count(old)==1,old
    return src.replace(old,new)


def tokens(src):
    return tokenize.generate_tokens(io.StringIO(src).readline)


@lru_cache(maxsize=1)
def pack(src):
    lines=src.splitlines(True)
    gaps={}
    prev=None
    for t in tokens(src):
        i,j=t.start
        if prev and prev.string==')' and t.string=='for' and prev.end==(i,j-1) and t.line[j-1]==' ':
            gaps.setdefault(i-1,[]).append(j-1)
        prev=t
    for i,cols in gaps.items():
        for j in reversed(cols):
            lines[i]=lines[i][:j]+lines[i][j+1:]
    return "".join(lines)


def layout(src):
    compact=pack(src)
    changes={}
    for i,(before,after) in enumerate(zip(src.splitlines(True),compact.splitlines(True),strict=True),1):
        if before==after:continue
        n=len(before)-len(after)
        assert n>0 and before.replace(") for ",")for ")==after
        changes[i]=n
    lex=lambda s:[(t.type,t.string,t.start[0],t.end[0]) for t in tokens(s)]
    assert lex(src)==lex(compact) and ast.dump(ast.parse(src))==ast.dump(ast.parse(compact))
    def code(c):
        return (c.co_name,c.co_qualname,c.co_code,c.co_flags,c.co_argcount,c.co_posonlyargcount,c.co_kwonlyargcount,
                c.co_names,c.co_varnames,c.co_freevars,c.co_cellvars,c.co_stacksize,c.co_exceptiontable,
                c.co_firstlineno,tuple(c.co_lines()),tuple(code(v) if isinstance(v,types.CodeType) else v for v in c.co_consts))
    left,right=[compile(s,"agent.py","exec") for s in (src,compact)]
    assert code(left)==code(right)
    def count(c):return 1+sum(count(v) for v in c.co_consts if isinstance(v,types.CodeType))
    return dict(blocks=count(left),lines=len(changes),saved=sum(changes.values()),sites=changes)


def build(src,arm):
    if arm=="u67":return src
    assert arm in ARMS
    s=pack(src)
    if arm=="layout":return s
    if arm=="stay":
        anchor="            if self.cart_lines:\n                self.note_exclusions(words)"
        return one(s,anchor,"            if self.cancelled_order and limit=='stop' and not self.mandate:self.mandate='stop'\n"+anchor)
    if arm=="wide":
        old="and re.fullmatch(r'i prefer "
        new=r"and re.fullmatch(r'how much is (?:shipping|delivery)\??|i prefer "
        return one(s,old,new)
    if arm in ("d","qd","broad"):
        old=next(x for x in s.splitlines() if "PAY_VETO" in x and "ack.rstrip" in x)
        suffix=r"(?:(?<![.!]) for (?:this|the) order)?"
        assert old.count(suffix)==2
        new=old.replace(suffix,r"(?:(?<![.!]) (?:for (?:this|the) order|(?<!now )yet))?")
        if arm=="broad":
            new=new.replace("elif (",r"elif (re.search(r'\bpay yet\b',ack) or ")
        s=one(s,old,new)
    if arm in ("q","qd","cost","timing"):
        service="(shipping|delivery|postage)"
        cost=f"how much is {service}|what (will|does) {service} cost"
        timing=f"how long is {service}"
        question={"cost":cost,"timing":timing}.get(arm,cost+"|"+timing)
        prefix="elif limit in ('hold','stop') and ("
        condition="limit=='stop' and direct and topic and self.cancelled_order and len(self.shopper_words)==1 and self.request_scope() and re.fullmatch(r'cancel (my |the )?(order|purchase)[.!]?',self.shopper_words[0],re.I) and re.fullmatch(r'("+question+r")\?',instruction)"
        s=one(s,prefix+"self.same_instruction(w)",prefix+condition+" or self.same_instruction(w)")
    return s


def programs(src):
    earlier=runpy.run_path(str(A/"v66-plan/trials-Codex.py"))
    v65=(F/"agent_v65.py").read_text()
    assert H(src)==PIN and H(v65)==earlier["PIN"]
    trials=dict(base=B["control"](),u58=(F/"agent_v58.py").read_text(),u65=v65,ny=earlier["build"](v65,"ny"),u67=src)
    trials.update({arm:build(src,arm) for arm in ARMS})
    return trials


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    src=(F/"agent_v67.py").read_text()
    print(json.dumps(layout(src),sort_keys=True),file=sys.stderr)
    print(json.dumps(B["save"](Path(sys.argv[1])/"arms",programs(src)),sort_keys=True))
