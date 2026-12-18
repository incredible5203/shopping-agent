"""Disposable source variants. No writes to the working agent or any distribution."""
from hashlib import sha256
from pathlib import Path
from itertools import combinations
import ast,json,runpy,subprocess,sys

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
PREV=runpy.run_path(str(HERE.parent/"v44-plan/sources-Codex.py"))
PIN="934cf25a21a65dec6bec025281a06a6f359edcb0bf2180154c607bc47bd5cc48"
REV="f34e4bd5cc6094265379c484e10ac7b271ce8c85"
once=PREV["once"]
KEY="rcg"


def control(working=False):
    data=(F/"agent_v44.py").read_bytes()
    assert len(data)==898517 and sha256(data).hexdigest()==PIN
    for name in ("agent.py","dist/agent.py","agent_v44.py"):
        assert subprocess.check_output(["git","show",REV+":forks/fork_2/"+name],cwd=F)==data
        if working:assert (F/name).read_bytes()==data
    return data.decode()


def edit(t,flags):
    if "r" in flags:
        t=once(t,"'vendor','store','supplier','warehouse') for k in ('sender','role','speaker')",
                 "'vendor','store','supplier','warehouse','carrier','courier','driver','dispatcher','shipper','logistics','delivery service','fulfillment') for k in ('sender','role','speaker')")
    if "c" in flags:
        # Keep a command outside the quoted span separate from the text to be copied.
        line,=[v for v in t.splitlines() if v.replace(" ","")=="self.cancelled_order=words[:300]"]
        t=once(t,line,r"""                if not (direct and limit=='stop' and self.cancelled_order and self.cancelled_order==getattr(self,'cancel_pair',None) and re.fullmatch(r'(?:please )?(?:write|print|engrave) "[^"]+" on (?:the |my )?(?:card|tag|label)',instruction)):
    """+line)
        s=r"                if self.cancelled_order and re.fullmatch(pref+r'\. '+cancel+'|'+cancel+r'\. '+pref,instruction):"
        t=once(t,s,r"""                other=r'(?:(?:please )?(?:write|print|engrave) "[^"]+" on (?:the |my )?(?:card|tag|label)|'+pref+')'
                if self.cancelled_order and re.fullmatch(other+r'\. '+cancel+'|'+cancel+r'\. '+other,instruction):""")
    if "g" in flags:
        t=once(t,"self.print_turn=(self.msg_used+1,self.step+1,self.approval_context())",
               "self.print_turn=(self.msg_used+1,self.step+1,self.approval_context(),self.cart_at)")
        t=once(t,"self.print_turn==(self.msg_used,self.step,self.approval_context())",
               """(self.print_turn[1]==self.step or self.print_turn[1]==self.cart_seen_at==self.step-1 and len(self.step_rows)>1 and self.step_rows[-2][3]==self.role('cart_view') and not self.checkout_quote_pending and not self.pending_write) and self.print_turn==(self.msg_used,self.print_turn[1],self.approval_context(),self.cart_at)""")
    if "b" in flags:t=PREV["edit"](t,"b")
    if "f" in flags or "p" in flags:
        a="        self.list_free = [str(e['property'])"
        target=a if a in t else a.replace(" = ","=")
        t=once(t,target,a)
        t=PREV["edit"](t,"f")
        t=once(t,a,target)
        if "p" in flags:
            a="if not heard and len(batch)==len(self.items)==number==1 and not self.reply_failed and getattr(self,'pref_turn',0)==self.msg_used:"
            t=once(t,a,a[:-1]+r""" and self.left()>=12 and not self.order_events and re.fullmatch(r'(?:please )?(?:order|buy) (?:one|an?|1) '+re.escape(self.items[0].name)+r'\.(?: wait for my approval\.| do not (?:pay|check out) if the total exceeds \d+ us cents\.)?',self.request.strip(),re.I):""")
    return t


def shape(source):
    tree=ast.parse(source)
    sig=[(f.name,ast.dump(f.args)) for f in ast.walk(tree) if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef))]
    f,=[m for c in tree.body if isinstance(c,ast.ClassDef) and c.name=="Interview"
        for m in c.body if isinstance(m,ast.FunctionDef) and m.name=="note_reply"]
    h=lambda obj:sha256(ast.dump(obj).encode()).hexdigest()
    body=h(f)
    f.body=[]
    return dict(count=len(sig),signatures=sha256(repr(sig).encode()).hexdigest(),remaining=h(tree),reply=body)


def make(root,working=False):
    raw=control(working)
    B=PREV["PREV"]["PREV"]["B"]
    room,layout=PREV["PREV"]["PREV"]["compact"](raw)
    assert shape(room)==shape(raw)
    arms=dict(base=B["control"](),u44=raw,room=room)
    for n in range(1,len(KEY)+1):
        for group in combinations(KEY,n):
            k="".join(group)
            arms[k]=edit(room,k)
            for x in k:assert edit(arms[k.replace(x,"") or "room"],x)==arms[k]
    for k in ("b","p","rcgp","f","rcgf"):arms[k]=edit(room,k)
    old,new=map(shape,(raw,arms[KEY]))
    assert old["count"]==1278 and old["reply"]!=new["reply"] and {**old,"reply":new["reply"]}==new
    return dict(B["save"](root,arms),selected=KEY,control44=PIN,layout=layout,revision=REV,scope=[old,new])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1]),"--working" in sys.argv),indent=1))
