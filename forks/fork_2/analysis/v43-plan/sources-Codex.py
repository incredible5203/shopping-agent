"""Disposable source variants. No writes to the working agent or any distribution."""
from hashlib import sha256
from pathlib import Path
from itertools import combinations
import ast,json,runpy,subprocess,sys

HERE=Path(__file__).resolve().parent
F=HERE.parents[1]
PREV=runpy.run_path(str(HERE.parent/"v42-plan/sources-Codex.py"))
PIN="cb501173494ff4cd5293c4498b5718c61126d2fc5c97c58e353ad04683c5843d"
REV="589e9f464d727f6922a0dd8602c75a16b61dffdf"
once=PREV["once"]
KEY="acw"


def control(working=False):
    data=(F/"agent_v42.py").read_bytes()
    assert len(data)==897766 and sha256(data).hexdigest()==PIN
    for name in ("agent.py","dist/agent.py","agent_v42.py"):
        assert subprocess.check_output(["git","show",REV+":forks/fork_2/"+name],cwd=F)==data
        if working:assert (F/name).read_bytes()==data
    return data.decode()


def edit(t,flags):
    if "a" in flags:
        t=once(t,"any(str(body.get(k)).strip().lower() in ('merchant','seller','vendor','store') for k in ('sender','role','speaker'))",
                  "any(str(b.get(k)).strip().lower() in ('merchant','seller','vendor','store','supplier') for b in (body,body.get('reply')) if isinstance(b,dict) for k in ('sender','role','speaker'))")
    if "c" in flags:
        before="            if simple and not active and not self.order_events and limit in ('hold','stop')"
        t=once(t,before,r"""            if direct and limit in ('stop','hold') and not asking and not self.order_events and re.fullmatch(r'(?:i see [\w -]+ listed as [\w ,\-]+\. )?what (?:colou?r(?: or material)?|finish|material|size) would you like for the [\w -]+\?',text.strip(),re.I) and re.fullmatch(r'''i (?:prefer|like|want) [\w-]+(?: [\w-]+){0,11}\. (?:i(?: will|'ll) (?:pay(?: for it)?|handle payment) myself|(?:please )?(?:cancel|call off|abort) (?:my |the |this )?(?:order|purchase|checkout))|(?:please )?(?:write|print|engrave) "[^"]+" on (?:the |my )?(?:card|tag|label)''',instruction):
                self.mandate=limit
                self.pay_term=active
"""+before)
    if "w" in flags:
        a="and re.fullmatch(r'(?:should|can|may|shall|could) (?:the |your )?(?:(?:outer |gift )?(?:box|wrapper|wrapping|ribbon|packaging|envelope|bag|paper) be"
        t=once(t,a,r"and re.fullmatch(r'(?:(?:should|can|may|shall|could) i (?:gift[ -])?wrap (?:the|this|your) (?:order|gift|purchase|item)|(?:do you like|would you prefer) (?:[a-z-]+ ){0,3}(?:tissue paper|wrapping paper|gift wrap|ribbon))\?|"+a.split("r'",1)[1])
    if "d" in flags:
        a="        self.list_free = [str(e['property'])"
        t=once(t,a,"        if self.reply_failed and len(batch)==len(self.items)==number==1 and not self.order_events and not self.choice_due():self.mandate='stop'\n"+a)
    if "b" in flags:
        a="            if self.cart_lines:\n                self.note_exclusions(words)"
        t=once(t,a,"            if limit:self.mandate=limit\n"+a)
    if "f" in flags:t=PREV["edit"](t,"f")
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
    arms=dict(base=PREV["B"]["control"](),u42=raw)
    for n in range(1,len(KEY)+1):
        for group in combinations(KEY,n):
            k="".join(group)
            arms[k]=edit(raw,k)
            for x in k:assert edit(arms[k.replace(x,"") or "u42"],x)==arms[k]
    for k in ("b","d","acwd","f","acwf"):arms[k]=edit(raw,k)
    old,new=map(shape,(raw,arms[KEY]))
    assert old["count"]==1278 and old["reply"]!=new["reply"] and {**old,"reply":new["reply"]}==new
    return dict(PREV["B"]["save"](root,arms),selected=KEY,control42=PIN,revision=REV,scope=[old,new])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1]),"--working" in sys.argv),indent=1))
