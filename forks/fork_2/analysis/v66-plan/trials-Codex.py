"""Regenerate isolated trials and prove the continuation-only capacity change."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import sys,tokenize,io,ast,types,runpy,json
A=Path("forks/fork_2/analysis")
F=A.parent
B=runpy.run_path(str(A/"v36-plan/baseline-Codex.py"))
PIN="3d3b9d4cd9d2911ea6c7d368cac646b8754c6d6c83a0d23b2493af6f931bb51a"
H=lambda x:sha256(x.encode()).hexdigest()
ARMS="packed n y ny c cn cy cny whole wholeny bare initial prefer withdraw stay prefix".split()


def one(src,old,new):
    assert src.count(old)==1,old
    return src.replace(old,new)


def tokens(src):
    return tokenize.generate_tokens(io.StringIO(src).readline)


@lru_cache(maxsize=1)
def pack(src):
    lines=src.splitlines(True)
    begin=True
    for t in tokens(src):
        if t.type in (tokenize.INDENT,tokenize.DEDENT):continue
        if t.type in (tokenize.NEWLINE,tokenize.NL):
            begin=t.type==tokenize.NEWLINE
            continue
        i,j=t.start
        if begin:base=j
        begin=False
        if j>base+2 and t.string in ("and","or") and t.line[:j].isspace():
            assert lines[i-1].startswith(" "*j)
            lines[i-1]=lines[i-1][j-base-2:]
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
    if arm=="u65":return src
    assert arm in ARMS
    s=pack(src)
    if arm=="packed":return s
    if arm=="stay":
        anchor="            if self.cart_lines:\n                self.note_exclusions(words)"
        return one(s,anchor,"            if self.cancelled_order and limit=='stop' and not self.mandate:self.mandate='stop'\n"+anchor)
    old=r"re.fullmatch(r'(?:thanks|thank you(?: very much)?|noted)(?:\?|[.! ,]+'+PAY_VETO+r')?',ack)"
    if arm=="prefix":
        return one(s,old,r"re.match(r'(?:thanks|thank you(?: very much)?|noted|yes)\b',ack)")
    if arm in ("c","cn","cy","cny","bare","initial","prefer","withdraw","whole","wholeny"):
        anchor="self.same_instruction(w) or direct and topic and self.order_events and re.fullmatch(r'i prefer "
        test="limit=='stop' and self.cancelled_order"
        if arm in ("c","cn","cy","cny","prefer","withdraw"):
            test+=r" and not re.search(r'\b(?:cart|basket|re(?:fill|stock|order|start|sum|stor|instate)|add|prepar|put|back|again|if i|when|say|mention|signal|mean|code|reply)',' '.join([brief,*self.shopper_words,instruction]),re.I)"
        elif arm!="bare":
            test+=" and instruction not in "+("brief" if arm in ("initial",) else "' '.join((brief+' '+' '.join(self.shopper_words)).lower().split())")
            if arm!="withdraw":test+=r" and not re.search(r'\b(?:cart|basket|refill\w*|restock\w*|reorder\w*|restart\w*|resum\w*|add\w*|prepar\w*)\b',instruction)"
        if arm=="prefer":test+=" and instruction.startswith('i prefer ')"
        if arm=="withdraw":test+=" and not instruction.startswith('i prefer ')"
        s=one(s,anchor,anchor.replace("self.order_events","(self.order_events or "+test+")"))
        if arm in ("bare","initial","prefer","withdraw","whole","c"):return s
    new=old
    if "y" in arm:
        new=new.replace("')?',ack)",r"')?|yes[.! ,]+(?:actually )?'+PAY_VETO,ack)")
    if "n" in arm:
        new=new.replace(r"\?|","").replace(",ack)", """,ack.rstrip('?').replace('’',"'"))""")
        s=one(s,"ack.removesuffix('?') not in brief","ack.rstrip('?') not in brief")
    return one(s,old,new)


def main(root):
    src=(F/"agent_v65.py").read_text()
    assert H(src)==PIN and len(src.encode())==899886
    trials=dict(base=B["control"](),u58=(F/"agent_v58.py").read_text(),u65=src)
    trials.update({arm:build(src,arm) for arm in ARMS})
    print(json.dumps(layout(src),sort_keys=True),file=sys.stderr)
    return B["save"](root/"arms",trials)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
