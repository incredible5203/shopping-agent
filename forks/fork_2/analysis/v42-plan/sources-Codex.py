"""Reconstruct local experiments from the immutable v41. No production writes."""
from hashlib import sha256
from pathlib import Path
from itertools import combinations
import ast,io,json,runpy,subprocess,sys,tokenize

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
P=HERE.parent/"v41-plan"
OLD=runpy.run_path(str(P/"sources-Codex.py"))
B,once=OLD["BASE"],OLD["once"]
PIN="64ab54a6fc5a4acf949cd2d8e30265c16298084276bb39e87909822cee435b8b"
REV="daac1a997d4bb7460f4ebf225c5e3a12647f4399"
KEY="svp"
H=lambda x:sha256(x).hexdigest()


def control(working=False):
    data=(F/"agent_v41.py").read_bytes()
    assert H(data)==PIN and len(data)==898918
    for name in ("agent.py","dist/agent.py","agent_v41.py"):
        assert subprocess.check_output(["git","show",REV+":forks/fork_2/"+name],cwd=F)==data
        if working:assert (F/name).read_bytes()==data
    return data.decode()


def compact(text):
    # A reversible 2,400-byte layout trial. Do not enter formatted strings.
    lines=text.splitlines(True)
    pos=[]
    def tokens(t):return list(tokenize.generate_tokens(io.StringIO(t).readline))
    depth=0
    before=tokens(text)
    for t in before:
        tag=tokenize.tok_name[t.type]
        depth+=(tag=="FSTRING_START")-(tag=="FSTRING_END")
        i,j=t.start
        if len(pos)<1200 and not depth and t.type==tokenize.OP and t.string=="=" and lines[i-1][j-1:j+2]==" = ":
            pos.append((i-1,j))
    assert len(pos)==1200 and not depth
    for i,j in reversed(pos):lines[i]=lines[i][:j-1]+"="+lines[i][j+2:]
    result="".join(lines)
    assert [(t.type,t.string) for t in before]==[(t.type,t.string) for t in tokens(result)]
    assert ast.dump(ast.parse(text))==ast.dump(ast.parse(result))
    blocks=B["LAYOUT"]["T"]["blocks"]
    a,b=blocks(text),blocks(result)
    assert a==b
    for i,j in pos:lines[i]=lines[i][:j-1]+" = "+lines[i][j:]
    assert "".join(lines)==text
    return result,dict(bytes=2400,blocks=len(a),lines=len({i for i,j in pos}),sites=H(json.dumps(pos).encode()))


def edit(t,key):
    if "s" in key:
        t=once(t,"        words = self.spoken(answer)\n        asking = self.order_question(text)\n",r"""        words = self.spoken(answer)
        asking = self.order_question(text)
        if isinstance(body,dict) and (asking or self.mandate or self.held_grant or getattr(self,'pay_term',None) or self.order_approval_steps()) and any(str(body.get(k)).strip().lower() in ('merchant','seller','vendor','store') for k in ('sender','role','speaker')):
            self.reply_failed=True
            words=''
""")
    if "v" in key:
        a="            if simple and not active and not self.order_events and limit in ('hold','stop')"
        t=once(t,a,r"""            if direct and not asking and not self.order_events and (active or limit in ('hold','stop')) and re.fullmatch(r'(?:i see [\w -]+ listed as [\w ,\-]+\. )?what (?:colou?r(?: or material)?|finish|material|size) would you like for the [\w -]+\?',text.strip(),re.I) and re.fullmatch(r'i (?:prefer|like|want) [\w-]+(?: [\w-]+){0,11}(?:,? please)?|[\w-]+(?: [\w-]+){0,5}, please',instruction) and not re.search(r'\b(?:approve|grant|pay|buy|order|checkout|check out|edit|change|waive|proceed|release|lift|authorize|permission|consent|purchase|payment|cancel|instead|if|unless)\b',instruction):
                self.mandate=limit
                self.pay_term=active
                if active and self.msg_used==getattr(self,'term_turn',0)+1:self.term_turn=self.msg_used
"""+a)
    if "p" in key:
        t=once(t,'and (m[1] or self.choice_due()):',r"""and (m[1] or self.choice_due() or not self.order_events and re.fullmatch(r'what (?:colou?r(?: or material)?|size|material|finish) would you like for the [\w -]+\?',text.strip(),re.I)):""")
    if "f" in key:
        # Diagnostic only. Try recovering a single grounded optional attribute.
        a="        self.list_free = [str(e['property'])"
        t=once(t,a,r"""        if not heard and len(batch)==len(self.items)==number==1 and not self.reply_failed and getattr(self,'pref_turn',0)==self.msg_used:
            if x:=re.fullmatch(r"i (?:prefer|like|want) ([\w-]+(?: [\w-]+){0,7})(?:\. i(?: will|'ll) (?:pay|handle payment) myself)?[.!]?",batch[0][2].strip(),re.I):
                matches={(k,v) for i in self.rows for label in labels for k,v in self.prop_pairs(i,label,True) if v.lower()==x[1].lower()}
                if len(matches)==1:
                    k,v=matches.pop()
                    heard=dict(needs=[dict(item=1,need=k+': '+v)])
"""+a)
        a="            self.payment_context=bool(scoped)"
        t=once(t,a,a+r"""
            if direct and not self.order_events and re.fullmatch(r'what (?:colou?r(?: or material)?|size|material|finish) would you like for the [\w -]+\?',text.strip(),re.I):self.pref_turn=self.msg_used""")
    if "b" in key:
        a="            if self.cart_lines:\n                self.note_exclusions(words)"
        t=once(t,a,"            if limit:self.mandate=limit\n"+a)
    if "m" in key:
        a="        if approval is not None and not self.reply_failed:"
        t=once(t,a,a[:-1]+" and not (isinstance(body,dict) and body.get('sender')=='merchant'):")
    return t


def make(root,working=False):
    raw=control(working)
    layout,proof=compact(raw)
    arms=dict(base=B["control"](),u41=raw,room=layout)
    for n in range(1,5):
        for chars in combinations("svpf",n):
            k="".join(chars)
            arms[k]=edit(layout,k)
            for x in k:assert edit(arms[k.replace(x,"") or "room"],x)==arms[k]
    for k in ("b","m"):arms[k]=edit(layout,k)
    def scope(t):
        tree=ast.parse(t)
        methods={}
        for c in tree.body:
            if isinstance(c,ast.ClassDef) and c.name=="Interview":
                for m in c.body:
                    if isinstance(m,ast.FunctionDef) and m.name=="note_reply":
                        methods[m.name]=H(ast.dump(m).encode())
                        m.body=[]
        return H(ast.dump(tree).encode()),methods
    old,new=map(scope,(raw,arms[KEY]))
    assert old[0]==new[0] and old[1]!=new[1]
    result=B["save"](root,arms)
    return dict(result,selected=KEY,control41=PIN,revision=REV,layout=proof,scope=[old,new])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1]),"--working" in sys.argv),indent=1))
