"""Regenerate isolated trials and prove the continuation-only capacity change."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import sys,tokenize,io,ast,types,runpy,json
A=Path("forks/fork_2/analysis")
F=A.parent
B=runpy.run_path(str(A/"v36-plan/baseline-Codex.py"))
PIN="f3777f6439fe4204138d4d187952df7a705c5b8097af126c6f19ebc26280a047"
H=lambda x:sha256(x.encode()).hexdigest()
ARMS="packed data reply ack64 wide early active keepstop cart both clear".split()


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
        if j>base+4 and t.line[:j].isspace():
            assert lines[i-1].startswith(" "*j)
            lines[i-1]=lines[i-1][j-base-4:]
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
    if arm=="u63":return src
    assert arm in ARMS
    s=pack(src)
    if arm=="packed":return s
    if arm in ("cart","both","keepstop","clear"):
        if arm in ("cart","both"):
            s=one(s,"if (self.mandate=='stop' or self.held_grant or getattr(self,'cart_cancelled',False))",
                  "if (self.cancelled_order or self.mandate=='stop' or self.held_grant or getattr(self,'cart_cancelled',False))")
        if arm!="cart":
            anchor="            if self.cart_lines:\n                self.note_exclusions(words)"
            change="self.cancelled_order=''" if arm=="clear" else "self.mandate='stop'"
            s=one(s,anchor,"            if self.cancelled_order and limit=='stop' and not self.mandate:"+change+"\n"+anchor)
        return s
    node={"data":"answer.get('data')","reply":"answer.get('reply')"}.get(arm,"answer.get('data',answer.get('reply'))")
    start="            held=self.reply_holds(words)\n            if held:\n                key=self.basket_sig()"
    s=one(s,start,f"""            ack=instruction if direct else ''
            if not direct and isinstance(answer,dict) and len(answer)==1:
                node={node}
                if isinstance(node,dict) and len(node)==1 and isinstance(node.get('reply'),str):ack=' '.join(node['reply'].lower().split()).rstrip('.!')
"""+start)
    s=one(s,"elif direct and instruction in ('thanks','thank you','noted','thank you very much')","elif ack in ('thanks','thank you','noted','thank you very much')")
    s=one(s," and instruction not in brief:self.held_call='Payment refused'",
            (" and (not direct or ack not in brief)" if arm=="wide" else " and ack not in brief")+":self.held_call='Payment refused'")
    if arm=="early":s=one(s,"not active and self.msg_used==self.msg_limit and self.inactive_notice() and re.search","not active and self.inactive_notice() and re.search")
    if arm=="active":s=one(s,"self.msg_used==self.msg_limit and self.inactive_notice() and re.search","self.msg_used==self.msg_limit and re.search")
    return s


def main(root):
    src=(F/"agent_v63.py").read_text()
    assert H(src)==PIN and len(src.encode())==899969
    print(json.dumps(layout(src),sort_keys=True),file=sys.stderr)
    trials=dict(base=B["control"](),u58=(F/"agent_v58.py").read_text(),u63=src)
    trials.update({k:build(src,k) for k in ARMS})
    return B["save"](root/"arms",trials)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
