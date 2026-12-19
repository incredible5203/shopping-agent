"""Regenerate isolated trials and prove the token-preserving capacity change."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import sys,tokenize,io,ast,types,runpy,json
A=Path("forks/fork_2/analysis")
F=A.parent
B=runpy.run_path(str(A/"v36-plan/baseline-Codex.py"))
PIN="19364103da998354b8904427e93f8c55e4b1879243f4b54b2cbced0962b87b7b"
H=lambda x:sha256(x.encode()).hexdigest()
ARMS="layout shared c g q v p cg cgq cgqv cgqvp r d rd t rdt cgqrdt cgqvrdt cgqvprdt allshop sticky wide anydelay".split()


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
        if prev and prev.string in (')',']') and t.string in ('and','else','in','if','or') and not 8673<=i<=8966 and prev.end==(i,j-1) and t.line[j-1]==' ':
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
        assert n>0 and len(after)<len(before)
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


QUEST=r'(how much is (shipping|delivery|postage)|what (will|does) (shipping|delivery|postage) cost|how long is (shipping|delivery|postage)|how many days does (shipping|delivery|postage) take)\??'

def share(src):
    needle="re.fullmatch(r'"+QUEST+"',instruction)"
    assert src.count(needle)==2
    src=src.replace(needle,"re.fullmatch(delivery,instruction)")
    mark="            limit=self.mandate\n            w=words.strip().lower().rstrip('.!')"
    return one(src,mark,"            delivery=r'"+QUEST+"'\n"+mark)

def build(src,arm):
    if arm=="u69":return src
    assert arm in ARMS
    s=pack(src)
    if arm=="layout":return s
    s=share(s)
    if arm=="shared":return s
    if arm=="allshop":return one(s,"'shop manager')","'shop manager','shop')")
    if arm=="wide":return one(s,"current=active and simple and not self.order_events","current=active and simple")
    if arm=="sticky":
        mark="            if self.cart_lines:\n                self.note_exclusions(words)"
        return one(s,mark,"            if self.cancelled_order:self.mandate='stop'\n"+mark)
    if arm=="anydelay":
        return one(s,"elif (re.fullmatch(r'yes[,.! ]+", "elif (('tomorrow' in ack or 'next week' in ack) or re.fullmatch(r'yes[,.! ]+")
    if "c" in arm:
        mark="if direct and not asking and not self.order_events and re.fullmatch(r'what (?:colou?r(?: or material)?|finish|material|size)"
        new=mark.replace("not self.order_events",r"(not self.order_events or limit=='hold' and not self.shopper_words and self.request_scope()=='hold' and re.fullmatch(r'cancel (my |the )?(order|purchase)',instruction))")
        s=one(s,mark,new)
    if "g" in arm:
        mark="and direct and topic and self.order_events and (self.held_grant and re.match"
        s=one(s,mark,mark.replace("(self.held_grant","(limit=='hold' and instruction in ('you may pay now','please pay now','i approve','go ahead') and (not self.shopper_words or len(self.shopper_words)==1 and (re.fullmatch(delivery,self.shopper_words[0],re.I) or re.fullmatch(r'i prefer [\\w-]+[.!]?',self.shopper_words[0],re.I))) and self.request_scope()=='hold' or self.held_grant"))
    if "q" in arm:
        mark="self.cancelled_order and len(self.shopper_words)==1 and self.request_scope() and re.fullmatch(r'cancel "
        s=one(s,mark,mark.replace("len(self.shopper_words)==1","(len(self.shopper_words)==1 or len(self.shopper_words)==2 and re.fullmatch(delivery,self.shopper_words[1],re.I))"))
        mark=r"and re.fullmatch(r'i prefer [\w-]+[.!]?',self.shopper_words[0],re.I)) and self.request_scope()=='hold' and re.fullmatch(delivery,instruction)"
        s=one(s,mark,mark.replace("and re.fullmatch(r'i prefer","and (re.fullmatch(delivery,self.shopper_words[0],re.I) or re.fullmatch(r'i prefer").replace("re.I)) and","re.I))) and"))
    if "v" in arm:
        mark="and re.fullmatch(delivery,instruction)or self.same_instruction(w)"
        s=one(s,mark,r"and (re.fullmatch(delivery,instruction) or direct and re.fullmatch(r'''(yes[,.! ]+(but )?)?(please )?(do not|don't|never) pay yet''',instruction))or self.same_instruction(w)")
    if "p" in arm:
        mark=r"if direct and not asking and not self.order_events and (active or limit in ('hold','stop')) and re.fullmatch"
        s=one(s,mark,mark.replace("not self.order_events",r"(not self.order_events or limit=='hold' and not self.shopper_words and self.request_scope()=='hold' and re.fullmatch(r'i prefer [\w-]+',instruction))"))
    if "r" in arm:
        mark="re.fullmatch(r'go ahead|i approve|yes',instruction) and (set(answer)=={'reply'} and isinstance(d:=answer['reply'],dict) and set(d)=={'sender','reply'} and str(d['sender']).strip().lower()=='shop' and isinstance(d['reply'],str) or set(answer)=={'reply','data'}"
        s=one(s,mark,"(set(answer)=={'reply'} and isinstance(d:=answer['reply'],dict) and len(d)==2 and isinstance(d.get('reply'),str) and any(str(d.get(k)).strip().lower()=='shop' for k in ('sender','role','author','speaker','from_role')) and re.fullmatch(r'go ahead|i approve|yes',' '.join(d['reply'].lower().split()).rstrip('.!')) or re.fullmatch(r'go ahead|i approve|yes',instruction) and set(answer)=={'reply','data'}")
    if "d" in arm:
        mark="and set(d)=={'reply'} and isinstance(d['reply'],str) and re.fullmatch(PAY_VETO,d['reply'].strip(),re.I)"
        s=one(s,mark,"and set(d)=={'reply'} and (isinstance(v:=d['reply'],str) or isinstance(v,dict) and set(v)=={'reply'} and isinstance(v:=v['reply'],str)) and re.fullmatch(r'(?:yes, but )?'+PAY_VETO,v.strip(),re.I)")
    if "t" in arm:
        mark=r"yes[,.! ]+(?:but )?not now|(?:please )?(?:do not|never|don\x27t) pay yet"
        s=one(s,mark,r"yes[,.! ]+(?:but )?(?:not now|only after (?:tomorrow|next week))|i can pay tomorrow\. do not pay now|(?:please )?(?:do not|never|don\x27t) pay yet")
    return s

def programs(src):
    assert H(src)==PIN
    result=dict(base=B["control"](),u58=(F/"agent_v58.py").read_text(),u69=src)
    result.update({a:build(src,a) for a in ARMS})
    return result

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    import gc
    gc.disable()
    src=(F/"agent_v69.py").read_text()
    trials=programs(src)
    print(json.dumps(layout(src),sort_keys=True),file=sys.stderr)
    print(json.dumps(B["save"](Path(sys.argv[1])/"arms",trials),sort_keys=True))
