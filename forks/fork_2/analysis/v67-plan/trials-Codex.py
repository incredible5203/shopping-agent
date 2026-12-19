"""Regenerate isolated trials and prove the continuation-only capacity change."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import sys,tokenize,io,ast,types,runpy,json
A=Path("forks/fork_2/analysis")
F=A.parent
B=runpy.run_path(str(A/"v36-plan/baseline-Codex.py"))
PIN="a65012ac61ee8fff5baa1b49c31a1f9d2d6db4c6b370d8d10c4583ee92f74c5d"
H=lambda x:sha256(x.encode()).hexdigest()
ARMS="compact b f p bf bp fp bfp prefix broad stay question".split()


def one(src,old,new):
    assert src.count(old)==1,old
    return src.replace(old,new)


def tokens(src):
    return tokenize.generate_tokens(io.StringIO(src).readline)


@lru_cache(maxsize=1)
def pack(src):
    lines=src.splitlines(True)
    depth=0
    begin=True
    for t in tokens(src):
        if t.type in (tokenize.INDENT,tokenize.DEDENT):continue
        if t.type in (tokenize.NEWLINE,tokenize.NL):
            begin=t.type==tokenize.NEWLINE
            continue
        i,j=t.start
        if begin:base=j
        begin=False
        if depth and j>base+1 and t.type in (tokenize.NAME,tokenize.OP,tokenize.STRING,tokenize.NUMBER) and t.line[:j].isspace():
            assert lines[i-1].startswith(" "*j)
            lines[i-1]=lines[i-1][j-base-1:]
        if t.type==tokenize.OP:depth+=(t.string in '([{')-(t.string in ')]}')
    assert depth==0
    return "".join(lines)


def layout(src):
    compact=pack(src)
    changes={}
    for i,(before,after) in enumerate(zip(src.splitlines(True),compact.splitlines(True),strict=True),1):
        if before==after:continue
        n=len(before)-len(after)
        assert n>0 and before==" "*n+after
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
    if arm=="u66":return src
    assert arm in ARMS
    s=pack(src)
    if arm=="compact":return s
    if arm=="stay":
        anchor="            if self.cart_lines:\n                self.note_exclusions(words)"
        return one(s,anchor,"            if self.cancelled_order and limit=='stop' and not self.mandate:self.mandate='stop'\n"+anchor)
    if arm=="question":
        old="and re.fullmatch(r'i prefer "
        new=r"and re.fullmatch(r'how much is (?:shipping|delivery)\??|i prefer "
        return one(s,old,new)
    old=next(x for x in s.splitlines() if "PAY_VETO,ack.rstrip" in x)
    left,rest=old.split(" and not self.mandate")
    condition=left.split("elif ")[1]
    if arm=="prefix":
        new=r"re.match(r'(?:thanks|thank you(?: very much)?|noted|yes)\b',ack)"
    elif arm=="broad":
        new="("+condition+r" or re.match(r'yes,? only\b',ack))"
    else:
        new=condition
        if "b" in arm:
            new=new.replace("(?:actually )?","(?:(?:actually|but) )?")
        if "f" in arm:
            new=new.replace("+PAY_VETO",r"+PAY_VETO+r'(?:(?<![.!]) for (?:this|the) order)?'")
        if "p" in arm:
            new="("+new+r" or (bound:=re.fullmatch(r'yes,? only (below|under|less than|at most|up to) ([0-9]{1,9}|[a-z]+) (?:us )?cents',ack)) and bound[2] not in ('dozen','hundred') and (cap:=int(bound[2]) if bound[2].isdigit() else GROUND_NUMBERS.get(bound[2])) is not None and approval[1][1]=='US CENTS' and (due:=approval[1][0]) is not None and (due>cap or due==cap and bound[1] in ('below','under','less than')))"
    return one(s,old,old.replace(condition,new))


def programs(src):
    earlier=runpy.run_path(str(A/"v66-plan/trials-Codex.py"))
    v65=(F/"agent_v65.py").read_text()
    assert H(src)==PIN and H(v65)==earlier["PIN"]
    trials=dict(base=B["control"](),u58=(F/"agent_v58.py").read_text(),u65=v65,ny=earlier["build"](v65,"ny"),u66=src)
    trials.update({arm:build(src,arm) for arm in ARMS})
    return trials


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    src=(F/"agent_v66.py").read_text()
    print(json.dumps(layout(src),sort_keys=True),file=sys.stderr)
    print(json.dumps(B["save"](Path(sys.argv[1])/"arms",programs(src)),sort_keys=True))
