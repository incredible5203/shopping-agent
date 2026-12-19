"""Pin frozen v49, prove a reversible layout and generate isolated decision trials."""
from pathlib import Path
from itertools import combinations
from hashlib import sha256
import ast,io,tokenize,runpy,sys,json,subprocess
HERE=Path(__file__).resolve().parent
A=HERE.parent
F=A.parent
load=lambda n:runpy.run_path(str(n))
L=load(A/"v47-plan/layout-Codex.py")
B=load(A/"v36-plan/baseline-Codex.py")
U=load(A/"v49-plan/trials-Codex.py")
PIN="97f23527da74332b0e51100edf87129f914c0bfe8fab08ca07ebced640f40dfc"
REV="f9b4a7b7e8805c94b35483107bece79f5340ef7a"
H=lambda x:sha256(x).hexdigest()
once=U["once"]
def layout(text):
    lines=text.splitlines(keepends=True)
    sites=[]
    seen=set()
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        row,col=tok.start
        if tok.type!=tokenize.OP or tok.string!="+=" or row in seen:continue
        line=lines[row-1]
        if line[col-1:col+3]==" += ":
            sites.append((row,col))
            lines[row-1]=line[:col-1]+"+="+line[col+3:]
            seen.add(row)
        if len(sites)==256:break
    room="".join(lines)
    assert len(sites)==256 and len(room.encode())==899345
    assert L["tokens"](text)==L["tokens"](room)
    assert ast.dump(ast.parse(text))==ast.dump(ast.parse(room))
    assert L["code"](compile(text,"agent.py","exec",dont_inherit=True))==L["code"](compile(room,"agent.py","exec",dont_inherit=True))
    for n,c in sites:
        line=lines[n-1]
        assert line[c-1:c+1]=="+="
        lines[n-1]=line[:c-1]+" += "+line[c+1:]
    assert "".join(lines)==text
    return room,dict(sites=sites,saved=2*len(sites),after=H(room.encode()))

def shape(t):
    tree=ast.parse(t)
    sig=[(f.name,ast.dump(f.args)) for f in ast.walk(tree) if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef))]
    methods={}
    for c in tree.body:
        if isinstance(c,ast.ClassDef):
            for f in c.body:
                if isinstance(f,ast.FunctionDef) and (c.name,f.name) in (("Request","read_budget"),("Runtime","act"),("Interview","note_reply")):
                    methods[c.name+"."+f.name]=H(ast.dump(f).encode())
                    f.body=[]
    return dict(count=len(sig),signatures=H(repr(sig).encode()),remaining=H(ast.dump(tree).encode()),methods=methods)

def edit(text,k):
    anchor="                terms=[re.fullmatch(r'do not (?:check out|pay)"
    if k=="n":
        return once(text,anchor,r"""                entries=[x for x in entries if not re.fullmatch(r'prepare my (?:cart|basket)|use my default address|ask which (?:colou?r|finish|material|size) i prefer',x)]
"""+anchor)
    if k=="g":
        return once(edit(text,"d"),"if banned and self.request_scope()=='hold':entries=",
                    "if banned and not brief.get('process') and self.request_scope()=='hold':entries=")
    if k=="p":
        return once(edit(text,"h"),"if 'i need to sign off before you pay' in entries and self.request_scope()=='hold':",
                    "if not brief.get('process') and 'i need to sign off before you pay' in entries and self.request_scope()=='hold':")
    if k=="d":
        return once(edit(text,"b"),"if banned:entries=","if banned and self.request_scope()=='hold':entries=")
    if k=="h":
        mark="                if banned:\n                    locked="
        return once(text,mark,"                if 'i need to sign off before you pay' in entries and self.request_scope()=='hold':banned.append('i need to sign off before you pay')\n"+mark)
    if k=="b":
        return once(text,anchor,r"""                if banned:entries=[x for x in entries if not re.fullmatch(r'prepare my (?:cart|basket)|use my default address|ask which (?:colou?r|finish|material|size) i prefer',x)]
"""+anchor)
    if k=="s":
        return once(text,"wait for my approval|i must sign off first|(?:please )?", "wait for my approval|i must sign off first|i need to sign off before you pay|(?:please )?")
    if k=="drop":
        return once(text,anchor,"                entries=[x for x in entries if x.startswith('do not check out if') or x.startswith('do not pay if')]\n"+anchor)
    if k=="flat":
        return once(text,"self.pay_term=min(int(t[1]) for t in terms),False","self.pay_term=int(terms[-1][1]),False")
    if k=="stop":return once(text,"return 'stop' if no_edit and scope=='hold' else scope","return 'stop' if no_edit else scope")
    if k=="sticky":
        a="            if self.cart_lines:\n                self.note_exclusions(words)"
        return once(text,a,"            if self.cancelled_order and limit=='stop':self.mandate='stop'\n"+a)
    if k=="reset":return U["edit"](text,"reset")
    if k=="standalone":
        a="        if name == self.role('cart') and self.pending_write:"
        return once(text,a,r"""        if name==self.role('cart') and name not in (self.role('buy'),self.role('refuse')) and re.fullmatch(r'(?:buy|order) [\w -]+\.\s+leave (?:the|my) (?:cart|basket) alone[.!]?',self.request.strip(),re.I):
            return
"""+a)
    raise ValueError(k)

def main(root,key,work,study):
    raw=(F/"agent_v49.py").read_bytes()
    assert H(raw)==PIN and len(raw)==899857
    for name in ("agent.py","dist/agent.py","agent_v49.py"):
        assert subprocess.check_output(["git","show",REV+":forks/fork_2/"+name],cwd=F)==raw
        if work:assert (F/name).read_bytes()==raw
    room,record=layout(raw.decode())
    arms=dict(base=B["control"](),u49=raw.decode(),room=room)
    for count in range(1,len(key)+1):
        for parts in combinations(key,count):
            name="".join(parts)
            arms[name]=edit(arms[name[:-1] or "room"],name[-1])
    if study:
        for alt in ("drop","flat","stop","sticky","reset","standalone"):
            arms[alt]=edit(arms[key] if alt in ("flat","reset","sticky","standalone","stop") else room,alt)
    a,b,c=[shape(arms[x]) for x in ("u49","room",key)]
    assert a==b and a["count"]==1278 and dict(a,methods=c["methods"])==c
    assert {k for k,v in a["methods"].items() if c["methods"][k]!=v}=={"Request.read_budget"}
    return dict(B["save"](root,arms),selected=key,control49=PIN,revision=REV,scope=[a,b,c],layout=record)
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2],"--working" in sys.argv,"--study" in sys.argv)))
