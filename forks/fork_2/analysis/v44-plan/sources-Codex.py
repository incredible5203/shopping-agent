"""Disposable source variants. No writes to the working agent or any distribution."""
from hashlib import sha256
from pathlib import Path
from itertools import combinations
import ast,json,runpy,subprocess,sys

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
PREV=runpy.run_path(str(HERE.parent/"v43-plan/sources-Codex.py"))
PIN="ae1b642cab50d6e7dc8ce8bf603696500366f724c9af58d39778fc14cbf3a537"
REV="e6558695162052f849ccc8133e0fce11e7e50e96"
once=PREV["once"]
KEY="ncq"


def control(working=False):
    data=(F/"agent_v43.py").read_bytes()
    assert len(data)==898677 and sha256(data).hexdigest()==PIN
    for name in ("agent.py","dist/agent.py","agent_v43.py"):
        assert subprocess.check_output(["git","show",REV+":forks/fork_2/"+name],cwd=F)==data
        if working:assert (F/name).read_bytes()==data
    return data.decode()


def edit(t,flags):
    if "n" in flags:
        a="        if isinstance(body,dict) and (asking or self.mandate"
        b="            self.reply_failed=True\n            words=''\n"
        i=t.index(a)
        end=t.index(b,i)+len(b)
        t=once(t,t[i:end],t[i:t.index(" and any(str(b.",i)]+""":
            node=body
            for depth in range(5):
                if not isinstance(node,dict):break
                if any(str(node.get(k)).strip().lower() in ('merchant','seller','vendor','store','supplier','warehouse') for k in ('sender','role','speaker')) or depth and (
                    any(node.get(k) for k in ('error','fault','failed','failure','fault_text')) or any(node.get(k) is False for k in ('delivered','sent','success','ok')) or _words(node.get('status') or '') in ('failed','delivery failed','undelivered')):
                    self.reply_failed=True
                    words=''
                    break
                node=node.get('reply',node.get('data'))
""")
    if "c" in flags:
        before="            if simple and not active and not self.order_events and limit in ('hold','stop')"
        t=once(t,before,r"""            if direct and not asking and not self.order_events and limit in ('hold','stop'):
                pref=r'i (?:prefer|like|want) [\w-]+(?: [\w-]+){0,11}'
                cancel=r'(?:please )?(?:cancel|call off|abort) (?:my |the |this )?(?:order|purchase|checkout)'
                if self.cancelled_order and re.fullmatch(pref+r'\. '+cancel+'|'+cancel+r'\. '+pref,instruction):
                    self.cancel_pair=self.cancelled_order
                    self.mandate='stop'
                if re.fullmatch(pref+r"\. i(?: will|'ll) (?:pay(?: for it)?|handle payment) myself",instruction):
                    self.mandate=limit
                    self.pay_term=active
            if limit=='stop' and self.cancelled_order and self.cancelled_order==getattr(self,'cancel_pair',None) and instruction in ('yes','i approve','go ahead','yes, proceed','maybe','not sure','still deciding','i am still deciding'):self.mandate='stop'
"""+before)
    if "q" in flags:
        a="                self.cancelled_order = words[:300]"
        t=once(t,a,r"""                if not self.cancelled_order and direct and limit=='hold' and not active and not asking and not self.order_events and re.fullmatch(r'(?:i see [\w -]+ listed as [\w ,\-]+\. )?what (?:colou?r(?: or material)?|finish|material|size) would you like for the [\w -]+\?',text.strip(),re.I) and re.fullmatch(r'(?:please )?(?:write|print|engrave) "[^"]+" on (?:the |my )?(?:card|tag|label)',instruction):
                    self.print_turn=(self.msg_used+1,self.step+1,self.approval_context())
                self.cancelled_order = words[:300]
            elif direct and topic and asking and limit=='hold' and not active and not self.order_events and getattr(self,'print_turn',None) and self.print_turn==(self.msg_used,self.step,self.approval_context()) and re.fullmatch(r'(?:please |you may )(?:pay|check out|place (?:the|my) order)(?: now)?',instruction):
                self.cancelled_order=''""")
    if "s" in flags:
        a="        self.list_free = [str(e['property'])"
        t=once(t,a,r"""        if self.reply_failed and len(batch)==len(self.items)==number==1 and not self.order_events and not self.choice_due() and re.search(r"\bif (?:my reply fails|you cannot reach me),? (?:do not|don't|never) (?:edit|change) (?:my|the) (?:cart|basket) or pay\b",self.request,re.I):self.mandate='stop'
"""+a)
    for k in "bdf":
        if k in flags:t=PREV["edit"](t,k)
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
    B=PREV["PREV"]["B"]
    room,layout=PREV["PREV"]["compact"](raw)
    assert shape(room)==shape(raw)
    arms=dict(base=B["control"](),u43=raw,room=room)
    for n in range(1,len(KEY)+1):
        for group in combinations(KEY,n):
            k="".join(group)
            arms[k]=edit(room,k)
            for x in k:assert edit(arms[k.replace(x,"") or "room"],x)==arms[k]
    for k in ("b","d","ncqd","f","ncqf","s","ncqs"):arms[k]=edit(room,k)
    old,new=map(shape,(raw,arms[KEY]))
    assert old["count"]==1278 and old["reply"]!=new["reply"] and {**old,"reply":new["reply"]}==new
    return dict(B["save"](root,arms),selected=KEY,control43=PIN,layout=layout,revision=REV,scope=[old,new])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1]),"--working" in sys.argv),indent=1))
