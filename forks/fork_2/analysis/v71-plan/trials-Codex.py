"""Regenerate isolated trials and prove the token-preserving capacity change."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import sys,tokenize,io,ast,types,runpy,json
A=Path("forks/fork_2/analysis")
F=A.parent
B=runpy.run_path(str(A/"v36-plan/baseline-Codex.py"))
PIN="96027452b922df32c61cd25b8a23a86acdc390f8b454da5007aad6cef24acb5b"
H=lambda x:sha256(x.encode()).hexdigest()
ARMS="layout shared h c w n a hc hcw hcwn hcwna s b t sb sbt hcwnasbt narrow first quick duty loose stale blanket".split()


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
        if prev and prev.string in ('in','if','else','and','or','not') and t.string in ('(','[','{') and not 8673<=i<=8967 and prev.end==(i,j-1) and t.line[j-1]==' ':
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


PRIOR=r"(not self.shopper_words or len(self.shopper_words)==1 and (re.fullmatch(delivery,self.shopper_words[0],re.I) or re.fullmatch(r'i prefer [\w-]+[.!]?',self.shopper_words[0],re.I)))"
HISTORY="(len(self.shopper_words)==1 or len(self.shopper_words)==2 and re.fullmatch(delivery,self.shopper_words[1],re.I))"
DELAY="""re.fullmatch(r'''(yes[,.! ]+(but )?)?(please )?(do not|don't|never) pay yet''',instruction)"""
SCOPE="self.request_scope()=='hold'"
def build(src,arm):
    if arm=="u70":return src
    assert arm in ARMS
    narrow=arm=="narrow"
    initial=arm
    if arm in ("narrow","first","quick","duty"):arm="hcwnasbt"
    s=pack(src)
    if arm=="layout":return s
    if arm=="blanket":return one(s,"'shop manager')","'shop manager','shop')")
    if arm=="stale":
        mark="            if self.cart_lines:\n                self.note_exclusions(words)"
        return one(s,mark,"            if self.cancelled_order:self.mandate='stop'\n"+mark)
    if arm=="loose":
        return one(s,"if self.cancelled_order:\n            return self.cancelled_order","if self.cancelled_order and self.mandate=='stop':\n            return self.cancelled_order")
    assert s.count(PRIOR)==2
    s=s.replace(PRIOR,"ordinary")
    mark="            limit=self.mandate\n            w=words.strip()"
    pred=PRIOR
    setup=""
    if arm!="shared" and ("h" in arm or "c" in arm):
        setup="            past=self.shopper_words\n"
        if "h" in arm:
            pred=r"all(re.fullmatch(delivery,v,re.I) for v in past) or len(past)==1 and re.fullmatch(r'i prefer [\w-]+[.!]?',past[0],re.I)"
        if "c" in arm:
            setup+=r"            pref=bool(past and re.fullmatch(r'i prefer [\w-]+[.!]?',past[0],re.I))"+"\n"
            s=one(s,"limit=='hold' and not self.shopper_words and "+SCOPE+" and re.fullmatch(r'cancel ","limit=='hold' and len(past)==pref and "+SCOPE+" and re.fullmatch(r'cancel ")
        start="pref" if "c" in arm else "0"
        suffix="past["+start+"+1:]"
        hist="len(past)>"+start+" and "+("" if "h" in arm else "len(past)<="+start+"+2 and ")+"all(re.fullmatch(delivery,v,re.I) for v in "+suffix+")"
        s=one(s,HISTORY,hist)
        s=one(s,"self.shopper_words[0],re.I) and (re.fullmatch(delivery,instruction)","past["+start+"],re.I) and (re.fullmatch(delivery,instruction)")
    s=one(s,mark,setup+"            ordinary="+pred+"\n"+mark)
    if arm=="shared":return s
    if "w" in arm or "n" in arm:
        mark="            if self.cart_lines:\n                self.note_exclusions(words)"
        block="            if limit=='hold' and topic and direct and ordinary and "+SCOPE+":\n"
        if "w" in arm:
            block+="                if instruction=='i waive my checkout limit':self.mandate=limit\n                if "+DELAY+":self.mandate,self.pay_term=limit,active\n"
        if "n" in arm:
            block+=r"""                if active and self.shopper_words and (m:=re.fullmatch(r'yes,? if the total is (under|less than|at most|up to) ([0-9]{1,9}) us cents',instruction)):
                    self.pay_term=min(active,(int(m[2]),m[1] in ('under','less than')),key=lambda z:(z[0],not z[1]))
                    self.term_turn=self.msg_used
"""
        if not narrow:
            direct="(direct or answer in ({'data':{'reply':words}},{'reply':{'reply':words}}))"
            eligible="(ordinary or len(self.shopper_words)==2 and re.fullmatch(delivery,self.shopper_words[0],re.I) and self.shopper_words[1].lower().rstrip('.!')=='i waive my checkout limit')"
            block=block.replace("and direct and ordinary","and "+direct+" and "+eligible)
            block=block.replace("if "+DELAY+":","if instruction=='i will pay myself' or "+DELAY+":")
            if initial=="quick":
                block=block.replace("if instruction=='i will pay myself' or", "if instruction=='i will pay myself':self.held_call='Payment refused'\n                if instruction=='i will pay myself' or")
            elif initial!="first":
                block=block.replace("if instruction=='i will pay myself' or","if self.shopper_words and instruction=='i will pay myself' or")
                if initial!="duty":
                    block=block.replace("if self.shopper_words and instruction=='i will pay myself' or","if not self.process and (self.shopper_words and instruction=='i will pay myself' or")
                    block=block.replace(DELAY+":self.mandate",DELAY+"):self.mandate")
            block=block.replace("if active and self.shopper_words","if self.shopper_words")
            block=block.replace("self.pay_term=min(active,(","cap=(").replace("')),key=lambda z","'))\n                    self.pay_term=min(active or cap,cap,key=lambda z")
        s=one(s,mark,block+mark)
    if "a" in arm:
        mark="if limit=='hold' and topic and (direct or answer in ({'data':{'reply':words}},{'reply':{'reply':words}})) and ordinary and"
        s=one(s,mark,mark.replace("and topic",r"and (topic or direct and not asking and re.fullmatch(r'what (finish|material|size|colou?r) would you like for the [\w -]+\?',text.strip(),re.I))"))
    if "s" in arm:
        mark="set(answer)=={'reply'} and isinstance(d:=answer['reply'],dict) and len(d)==2"
        s=one(s,mark,"len(answer)==1 and isinstance(d:=answer.get('reply',answer.get('data')),dict) and len(d)==2+sum(d.get(k)is True for k in ('sent','delivered'))")
    if "b" in arm:
        mark="and set(d)=={'reply'} and (isinstance(v:=d['reply'],str)"
        s=one(s,mark,"and 'reply' in d and (len(d)==1 or len(d)==2 and any(str(d.get(k)).strip().lower() in ('buyer','customer','user')for k in ('sender','role','speaker','author','from_role'))) and (isinstance(v:=d['reply'],str)")
    if "t" in arm:
        s=one(s,"only after (?:tomorrow|next week))","only after (?:tomorrow|next (?:week|weekend|month)))")
    return s

def programs(src):
    assert H(src)==PIN
    result=dict(base=B["control"](),u58=(F/"agent_v58.py").read_text(),u69=(F/"agent_v69.py").read_text(),u70=src)
    result.update({a:build(src,a) for a in ARMS})
    return result

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    import gc
    gc.disable()
    src=(F/"agent_v70.py").read_text()
    trials=programs(src)
    print(json.dumps(layout(src),sort_keys=True),file=sys.stderr)
    print(json.dumps(B["save"](Path(sys.argv[1])/"arms",trials),sort_keys=True))
