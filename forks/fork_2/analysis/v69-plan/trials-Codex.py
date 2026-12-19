"""Regenerate isolated trials and prove the token-preserving capacity change."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import sys,tokenize,io,ast,types,runpy,json
A=Path("forks/fork_2/analysis")
F=A.parent
B=runpy.run_path(str(A/"v36-plan/baseline-Codex.py"))
PIN="f76f342ab42dff36c2517c9a7cee2a2fe1d59eba86450628776daaeb138e5a83"
H=lambda x:sha256(x.encode()).hexdigest()
ARMS="layout h t ht c htc s x sx v sxv htcsxv wide allshop blanket b y by byv htcbyv n byn htcbyn".split()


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
        if prev and prev.string==')' and t.string in ('or','if') and prev.end==(i,j-1) and t.line[j-1]==' ':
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
CLEAR="(direct or answer in ({'data':{'reply':words}},{'reply':{'reply':words}}))"
CANCEL=r"limit=='stop' and direct and topic and self.cancelled_order and len(self.shopper_words)==1 and self.request_scope() and re.fullmatch(r'cancel (my |the )?(order|purchase)[.!]?',self.shopper_words[0],re.I) and re.fullmatch(r'(how much is (shipping|delivery|postage)|what (will|does) (shipping|delivery|postage) cost|how long is (shipping|delivery|postage))\?',instruction)"
HISTORY=r"(not self.shopper_words or len(self.shopper_words)==1 and re.fullmatch(r'i prefer [\w-]+[.!]?',self.shopper_words[0],re.I))"


def build(src,arm,*,packed=False):
    if arm=="u68":return src
    assert arm in ARMS
    s=src if packed else pack(src)
    if arm=="layout":return s
    if arm=="wide":
        return one(s,"            if self.cart_lines:\n                self.note_exclusions(words)",r"""            if limit and '?' in instruction:self.mandate,self.pay_term=limit,active
            if self.cart_lines:
                self.note_exclusions(words)""")
    if arm=="blanket":
        return one(s,"elif (re.fullmatch(r'(?:thanks|thank you",r"elif (re.search(r'\b(?:not now|pay yet)\b',ack) or re.fullmatch(r'(?:thanks|thank you")
    if arm=="allshop":
        return one(s,"'shop manager')","'shop manager','shop')")
    if "c" in arm:
        s=one(s,CANCEL,CANCEL.replace("and direct and topic","and "+CLEAR+" and topic").split(" and re.fullmatch(r'(how much")[0]+" and re.fullmatch(r'"+QUEST+"',instruction)")
    if 'h' in arm or 't' in arm:
        anchor="            if self.cart_lines:\n                self.note_exclusions(words)"
        action=("self.mandate=limit" if 'h' in arm else "")+("\n                " if "ht" in arm else "")+("self.pay_term=active" if 't' in arm else "")
        s=one(s,anchor,"            if limit=='hold' and topic and "+CLEAR+" and "+HISTORY+" and self.request_scope()=='hold' and re.fullmatch(r'"+QUEST+"',instruction):\n                "+action+"\n"+anchor)
    if 's' in arm:
        anchor="                if any(str(node.get(k)).strip().lower() in vendors"
        s=one(s,anchor,"                if isinstance(node.get('reply'),str) and str(node.get('sender')).strip().lower()=='shop' or any(str(node.get(k)).strip().lower() in vendors")
    if 'x' in arm:
        anchor="            elif self.total_agrees(text,approval[1]):"
        s=one(s,anchor,"""            elif self.msg_used==self.msg_limit and isinstance(answer,dict) and set(answer)=={'reply','data'} and isinstance(answer['reply'],str) and re.fullmatch(r'(go ahead|yes|i approve)[.!]?',instruction) and isinstance(d:=answer['data'],dict) and set(d)=={'reply'} and isinstance(d['reply'],str) and re.fullmatch(PAY_VETO,d['reply'].strip(),re.I) and d['reply'].strip().lower().rstrip('.!') not in brief:self.held_call='Payment refused'
"""+anchor)
    if 'b' in arm or 'y' in arm:
        anchor="            elif self.total_agrees(text,approval[1]):"
        tests=[]
        if 'b' in arm:
            tests.append("set(answer)=={'reply'} and isinstance(d:=answer['reply'],dict) and set(d)=={'sender','reply'} and str(d['sender']).strip().lower()=='shop' and isinstance(d['reply'],str)")
        if 'y' in arm:
            tests.append("set(answer)=={'reply','data'} and isinstance(answer['reply'],str) and isinstance(d:=answer['data'],dict) and set(d)=={'reply'} and isinstance(d['reply'],str) and re.fullmatch(PAY_VETO,d['reply'].strip(),re.I)")
        guard=r"self.msg_used==self.msg_limit and not self.mandate and not active and isinstance(answer,dict) and re.fullmatch(r'go ahead|i approve|yes',instruction) and ("+" or ".join(tests)+r") and self.inactive_notice() and re.search(r'\bi (must|need to|have to) sign off\b',brief) and not re.search(r'\b(code|signal|phrase|example|previous|field|means|ignore|print|write|engrave)\b',brief)"
        s=one(s,anchor,"            elif "+guard+":self.held_call='Payment refused'\n"+anchor)
    if arm in ('n','byn','htcbyn'):
        s=one(s,"elif (re.fullmatch(r'(?:thanks|thank you",r"""elif (re.fullmatch(r'yes[,.! ]+(?:but )?not now|(?:please )?(?:do not|never|don\x27t) pay yet',ack.rstrip('?').replace('’',"'")) and re.sub("[,.! ’']+",' ',ack.rstrip('?')) not in re.sub("[,.! ’']+",' ',brief) or re.fullmatch(r'(?:thanks|thank you""")
    if 'v' in arm:
        s=one(s,"elif (re.fullmatch(r'(?:thanks|thank you",r"elif (re.fullmatch(r'(?:yes[,.! ]+(?:but )?not now|(?:please )?(?:do not|never|don\x27t) pay yet)|(?:thanks|thank you")
    return s


def programs(src):
    assert H(src)==PIN
    result=dict(base=B["control"](),u58=(F/"agent_v58.py").read_text(),u68=src)
    result.update({a:build(src,a) for a in ARMS})
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    src=(F/"agent_v68.py").read_text()
    print(json.dumps(layout(src),sort_keys=True),file=sys.stderr)
    print(json.dumps(B["save"](Path(sys.argv[1])/"arms",programs(src)),sort_keys=True))
