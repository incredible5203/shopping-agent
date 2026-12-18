"""Temporary alternatives for v45. Never modify a frozen or installed source."""
from hashlib import sha256
from pathlib import Path
import ast,json,runpy,subprocess,sys

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
PIN="123d20b480a77cc2dd409e49c2d26b7386f54f9e8fa270ab9e211b685e27d8d0"
REV="82eeadf8f16c7a768233af5563b55583ae31a073"
KEY="bc"
B=runpy.run_path(str(HERE.parent/"v36-plan/baseline-Codex.py"))
H=lambda b:sha256(b).hexdigest()


def control(working=False):
    data=(F/"agent_v45.py").read_bytes()
    assert H(data)==PIN and len(data)==896848
    for name in ("agent.py","dist/agent.py","agent_v45.py"):
        assert subprocess.check_output(["git","show",REV+":forks/fork_2/"+name],cwd=F)==data
        if working:assert (F/name).read_bytes()==data
    return data.decode()


def once(text,a,b):
    assert text.count(a)==1,a
    return text.replace(a,b)


def edit(t,flags):
    if "b" in flags:
        t=edit(t,flags.replace("b","a"))
        t=once(t,"stack=[(answer,0,False)]","stack=[(answer,0,False,False)]")
        t=once(t,"node,depth,bad=stack.pop()","node,depth,bad,field=stack.pop()")
        t=once(t,"if bad and len(node.split())>=2:","if bad and field and node.strip():")
        return once(t,"""                            node=node.values()
                        stack.extend((v,depth+1,bad) for v in node)""","""                            stack.extend((v,depth+1,bad,k in ('text','value','content','message','messages','data','reply','response','answer','payload')) for k,v in node.items())
                        else:stack.extend((v,depth+1,bad,field) for v in node)""")
    if "a" in flags or "x" in flags:
        start=t.index("            node=body\n",t.index("    def note_reply("))
        end=t.index("        approval=self.approval_context()",start)
        before=t[start:end]
        actors=before.split(" in ('merchant',",1)[1].split(") for k",1)[0]
        body=before.replace("            node=body", "            vendors=('merchant',"+actors+",'broker','reseller','shop manager')\n            node=body")
        body=body.replace(" in ('merchant',"+actors+") for k in ('sender','role','speaker')",
                          " in vendors for k in ('sender','role','speaker','author','from_role')")
        if "a" in flags:
            body+=r"""            if not self.reply_failed and isinstance(answer,dict) and not isinstance(answer.get('reply'),str) and (self.mandate in ('hold','stop') or self.order_approval_steps()):
                stack=[(answer,0,False)]
                while stack:
                    node,depth,bad=stack.pop()
                    if isinstance(node,str):
                        if bad and len(node.split())>=2:
                            words=''
                            self.reply_failed=True
                            break
                    elif depth<4 and (isinstance(node,dict) or _is_list(node)):
                        if isinstance(node,dict):
                            bad=bad or any(str(node.get(k)).strip().lower() in vendors for k in ('sender','role','speaker','author','from_role')) or any(node.get(k) for k in ('error','fault','failed','failure','fault_text')) or any(node.get(k) is False for k in ('delivered','sent','success','ok')) or any(_words(node.get(k) or '') in ('failed','delivery failed','undelivered') for k in ('status','delivery_status'))
                            node=node.values()
                        stack.extend((v,depth+1,bad) for v in node)
"""
        t=once(t,before,body)
    if "c" in flags or "y" in flags:
        a="            if direct and not asking and not self.order_events and limit in ('hold','stop'):\n                pref="
        if "c" in flags:
            t=once(t,a,a.replace(" and limit in ('hold','stop')",""))
            t=once(t,'                if re.fullmatch(pref+r"\\. i', '                if limit in ("hold","stop") and re.fullmatch(pref+r"\\. i')
        start=t.index("                other=r'(?:(?:please )?(?:write|print|engrave)")
        end=t.index("                    self.cancel_pair=",start)
        t=once(t,t[start:end],r"""                other=r'''(?:(?:please )?(?:write|print|engrave) (?:"[^"]+"|'[^']+'|“[^”]+”) on (?:the |my )?(?:card|tag|label)|'''+pref+')'
                join=r'(?:[.!] |, then )'
                if self.cancelled_order and re.fullmatch(other+join+cancel+'|'+cancel+join+other,instruction):
""")
    if "z" in flags:
        anchor="            if self.cart_lines:\n                self.note_exclusions(words)"
        t=once(t,anchor,"            if self.cancelled_order:self.mandate='stop'\n"+anchor)
    return t


def shape(source):
    tree=ast.parse(source)
    sig=[(f.name,ast.dump(f.args)) for f in ast.walk(tree) if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef))]
    f,=[m for c in tree.body if isinstance(c,ast.ClassDef) and c.name=="Interview"
        for m in c.body if isinstance(m,ast.FunctionDef) and m.name=="note_reply"]
    body=H(ast.dump(f).encode())
    f.body=[]
    return dict(count=len(sig),signatures=H(repr(sig).encode()),remaining=H(ast.dump(tree).encode()),reply=body)


def make(root,working=False):
    raw=control(working)
    arms=dict(base=B["control"](),u45=raw)
    for k in ("a","c","ac","x","y","z","b","bc"):arms[k]=edit(raw,k)
    assert arms["bc"]==edit(arms["b"],"c")==edit(arms["c"],"b")
    assert arms["ac"]==edit(arms["a"],"c")==edit(arms["c"],"a")
    a,b=map(shape,(raw,arms[KEY]))
    assert a["count"]==1278 and a["reply"]!=b["reply"] and {**a,"reply":b["reply"]}==b
    return dict(B["save"](root,arms),selected=KEY,control45=PIN,revision=REV,scope=[a,b])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1]),"--working" in sys.argv),indent=1))
