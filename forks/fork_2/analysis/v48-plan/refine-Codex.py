"""Qualify bounded attributes, actor provenance, withdrawal and failed-delivery rules."""
from pathlib import Path
from itertools import combinations
import ast,json,runpy,sys
HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"sources-Codex.py"))
once,H=S["once"],S["H"]
KEY="btvf"


def edit(t,k):
    if k=="v":
        initial=r"re.fullmatch(r'(?:please )?do not (?:pay|check out|place (?:the|my) order)(?: now)?',instruction)"
        expanded=edit(t,"w").split("if limit=='' and self.mandate=='' and asking and self.shopper_words and (direct or isinstance(answer,dict) and answer.get('reply')==words) and ")[1].split(":\n")[0]
        return once(t,"==words) and "+initial+":","==words) and ("+initial+" or direct and "+expanded+"):")
    if k=="t":
        roles="('buyer','customer','user')"
        marker=" and isinstance(r:=answer.get('reply'),dict) and "
        inner="r in ({'reply':r.get('reply')},{'role':'customer','reply':r.get('reply')})"
        extra=inner[:-1]+",{'author':'customer','reply':r.get('reply')})"
        nested="answer.get('role') in "+roles
        actor="str(answer.get('role',answer.get('sender',answer.get('author')))).strip().lower() in "+roles
        return once(t," and "+nested+marker+inner,marker+"("+nested+" and "+inner+
            " or not answer.keys()-{'role','sender','author','reply','data'} and "+actor+" and "+extra+")")
    if k=="b":
        return once(S["edit"](t,"a"),r"(?!(?:yes|sure|ok|okay|go ahead|do it|confirmed?|i agree|start|continue|stop|abort|no|wait)\b)",
             r"(?!(?:[\w-]+ ){0,5}(?:yes|sure|ok|okay|ahead|do|confirm\w*|agree\w*|approved|allow\w*|authori[sz]\w*|charge\w*|charging|start|continue|stop|abort|no|wait|withdraw\w*|revoke\w*)\b)")
    if k=="n":
        return once(S["edit"](t,k),"answer.get('role',answer.get('sender'))","answer.get('role',answer.get('sender',answer.get('author')))")
    if k=="w":return S["edit"](t,k)
    if k in ("f","slow"):
        t=once(S["edit"](t,"f"),"reach me|contact fails","reach me|i cannot be reached|contact fails")
        if k=="slow":return t
        t=once(t,"            self.mandate='stop'\n        if approval is not None:",
            "            self.mandate='stop'\n            self.failed_scope=self.msg_used\n        if approval is not None:")
        return once(t,"        self.lane_spent[number]=self.lane_spent.get(number,0) + 1\n        self.count_ask()",
             """        if self.reply_failed and getattr(self,'failed_scope',None)==self.msg_used and not self.process and not self.held_cart() and self.role('refuse') and self.role('refuse')!=self.role('buy'):
            self.decline_now(self.role('refuse'))
            return
        self.lane_spent[number]=self.lane_spent.get(number,0) + 1
        self.count_ask()""")
    if k=="o":return S["edit"](t,"opening")
    raise KeyError(k)


def shape(t):
    tree=ast.parse(t)
    sig=[(f.name,ast.dump(f.args)) for f in ast.walk(tree) if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef))]
    methods={}
    for c in tree.body:
        if isinstance(c,ast.ClassDef):
            for f in c.body:
                if isinstance(f,ast.FunctionDef) and (c.name,f.name) in (("Request","request_scope"),("Interview","note_reply"),("Interview","finish_ask")):
                    methods[c.name+"."+f.name]=H(ast.dump(f).encode())
                    f.body=[]
    return dict(count=len(sig),signatures=H(repr(sig).encode()),remaining=H(ast.dump(tree).encode()),methods=methods)


def variants(key=KEY,working=False,check=False,extra=False):
    raw=S["control"](working)
    space=S["room"](raw,check)
    arms=dict(base=S["V"]["V"]["B"]["control"](),u47=raw,room=space)
    for n in range(1,len(key)+1):
        for parts in combinations(key,n):
            k="".join(parts)
            arms[k]=edit(arms[k[:-1] or "room"],k[-1])
            for i in k:assert arms[k]==edit(arms[k.replace(i,"") or "room"],i)
    if extra:
        arms["slow"]=edit(space,"slow")
        arms["o"]=edit(space,"o")
        arms["plus"]=edit(arms[key],"o")
    return arms


def make(root,key=KEY,working=False,extra=False):
    arms=variants(key,working,True,extra)
    a,b,c=[shape(arms[k]) for k in ("u47","room",key)]
    assert a==b and a["count"]==1278 and dict(a,methods=c["methods"])==c
    scope=[n for n in a["methods"] if a["methods"][n]!=c["methods"][n]]
    return dict(S["V"]["V"]["B"]["save"](root,arms),selected=key,control47=S["PIN"],revision=S["REV"],scope=[a,b,c],changed=scope)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1]),sys.argv[2], "--working" in sys.argv,"--extra" in sys.argv),indent=1))
