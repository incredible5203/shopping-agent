"""Build only disposable inputs and require identity in both independent composition orders."""
from pathlib import Path
import ast,sys,json,runpy

HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"revision-Codex.py"))
M,V,S=R["M"],R["V"],R["S"]
B=M["B"]
T=M["T"]["change"]
old=S["read"](S["HERE"]/"selection-Codex.json")["trials"]


def inputs():
    base=S["base"]()
    for name in ("agent.py","dist/agent.py"):
        assert (S["FORK"]/name).read_bytes()==base.encode()
    assert S["snapshot"]((S["FORK"]/"agent_v27.py").read_text())["sha256"]=="0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940"
    return base


def format_trial(text):
    compact,guards=B["layout"](text)
    # Limit the second pass to simple return expressions, away from all tested edits.
    lines=compact.splitlines(keepends=True)
    tree=ast.parse(compact)
    exclude=B["UNCHANGED"]|{"replacement_id","replacement_step","note_cart","run_cart","held_cart","cart_calls"}
    skip=set()
    for fn in ast.walk(tree):
        if isinstance(fn,ast.FunctionDef) and fn.name in exclude:skip.update(range(fn.lineno,fn.end_lineno+1))
    count=0
    for cmd in ast.walk(tree):
        if (not isinstance(cmd,ast.If) or cmd.lineno in skip or len(cmd.body)!=1 or cmd.orelse
                or cmd.end_lineno!=cmd.lineno+1 or not isinstance(cmd.body[0],ast.Return)
                or cmd.body[0].lineno!=cmd.end_lineno):continue
        pos=cmd.lineno-1
        left,right=lines[pos:pos+2]
        result=left[:-1]+" "+right.lstrip()
        if (not left.lstrip().startswith("if ") or not left.endswith(":\n") or "#" in result
                or len(result.rstrip())>104 or len(right.strip())>48):continue
        lines[pos:pos+2]=[result,""]
        count+=1
    return "".join(lines),[len(guards),count]


def stages(base):
    return dict(base=base,reserve=T(base),veto=V["change"](base),sticky=V["primary"](base),narrow=T(V["primary"](base)))


def apply(text,edit,price,reserve,reverse=False):
    if reverse and reserve:text=T(text)
    if not reverse and price:text=R["amount"](text)
    if edit is not None:text=M["change"](text,edit)
    if reverse and price:text=R["amount"](text)
    if price and edit:
        # Both packages snapshot state at record_spending. Choose one explicit order before parsing.
        pair="            prior_stop=self.mandate=='stop'\n            prior_mandate=self.mandate\n"
        ceiling="            ceiling = getattr(self,'pay_term',None)\n"
        assert text.count(pair+ceiling)+text.count(ceiling+pair)==1
        text=text.replace(pair+ceiling,ceiling+pair)
    if not reverse and reserve:text=T(text)
    return text


def run(root):
    root.mkdir(exist_ok=False,parents=True)
    base=inputs()
    parts=stages(base)
    assert parts["narrow"]==V["primary"](T(base))
    compact,layout=format_trial(base)
    parts["lean"]=compact
    parts["rights"]=B["layout"](T(M["earlier"](base)))[0]
    assert S["snapshot"](parts["rights"])["sha256"]==old["rights"]["sha256"]
    proof={"lean":B["proof"](base,compact)}
    size={}
    recipes={"schema":"s","waiver":"r","cancel":"c","pay":"m","write":"w","pair":"mw",
             "first":"srmwc","second":"srmwc","aligned":"srmwc","bound":"srmwc","together":"srmwc",
             "price":None,"amounts":None}
    for key,edit in recipes.items():
        price=key in ("price","amounts","aligned","bound","together")
        reserve=key in ("amounts","together")
        def compose(text,reverse):
            code=apply(text,edit,price,reserve,reverse)
            if key in ("second","aligned","bound","together"):code=R["refine"](code)
            if key in ("aligned","bound","together"):code=R["replies"](code)
            if key in ("bound","together"):code=R["separate"](code)
            return code
        before=compose(base,False)
        text=compose(compact,True)
        assert before==compose(base,True),key
        assert text==compose(compact,False),key
        if key in ("price","second","together"):
            assert (text,layout)==format_trial(before),key
            proof[key]=B["proof"](before,text)
        parts[key]=text
        size[key]=len(before.encode())
        print(key,len(text.encode()),file=sys.stderr,flush=True)
    orig,_=S["describe"](base)
    trials={}
    for name,src in parts.items():
        compile(src,"<trial>","exec")
        pin=S["snapshot"](src)
        assert pin["room"]>0,(name,pin)
        if name in ("price","second","together","narrow"):
            desc,_=S["describe"](src)
            assert all(v[0]==desc[k][0] for k,v in orig.items())
            pin["methods"]=sorted(k for k in desc if desc[k]!=orig.get(k))
        trials[name]=pin
        (root/(name+".py")).write_text(src)
    return dict(control=S["PIN"],guards=layout,pre_layout_bytes=size,proof=proof,trials=trials)


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=1))
