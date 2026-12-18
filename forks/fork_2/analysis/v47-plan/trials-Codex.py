"""Construct byte-pinned research arms only in a new directory."""
from pathlib import Path
from itertools import combinations
from hashlib import sha256
import json,sys,runpy,subprocess,re

HERE=Path(__file__).resolve().parent
A=HERE.parent
F=A.parent
V=runpy.run_path(str(A/"v46-plan/sources-Codex.py"))
PIN="18d9bbd3689c70cf96653a2b62494e87f8b4ba25a0b13527fcf1b3bf8762843b"
REV="c1e7f8e215272699290ef4bdbcac65b013f58f2f"
once=V["once"]
KEY="pdc"


def control(working=False):
    data=(F/"agent_v46.py").read_bytes()
    assert len(data)==899525 and sha256(data).hexdigest()==PIN
    for name in ("agent.py","dist/agent.py","agent_v46.py"):
        assert subprocess.check_output(["git","show",REV+":forks/fork_2/"+name],cwd=F)==data
        if working:assert data==(F/name).read_bytes()
    return data.decode()


def edit(t,k):
    if k=="p":
        return once(t,r"[\w-]+(?: [\w-]+){0,5}, please',instruction)",r"[\w-]+(?: [\w-]+){0,5},? please',instruction)")
    if k=="d":
        start=t.index(" and re.fullmatch(",t.index("if limit=='' and self.mandate=='' and asking and self.shopper_words"))
        end=t.index(" and re.fullmatch(r'(?:please )?do not",start)
        return once(t,t[start:end]," and (direct or isinstance(answer,dict) and answer.get('reply')==words)")
    anchor="            if self.cart_lines:\n                self.note_exclusions(words)"
    if k=="c":
        return once(t,anchor,r"""            if not self.mandate and asking and self.shopper_words and isinstance(answer,dict) and answer.get('role') in ('buyer','customer','user') and isinstance(r:=answer.get('reply'),dict) and r in ({'reply':r.get('reply')},{'role':'customer','reply':r.get('reply')}) and re.fullmatch(r'(?:please )?do not (?:pay|check out|place (?:the|my) order)(?: now)?[.!]?',str(r.get('reply')).strip(),re.I):
                self.mandate='hold'
"""+anchor)
    if k=="blanket":
        return once(t,anchor,"            if limit and not asking:self.mandate=limit\n"+anchor)
    if k=="all":
        return once(t,anchor,"            if asking and 'do not pay' in str(answer).lower():self.mandate='hold'\n"+anchor)
    raise ValueError(k)


def variants(working=False):
    raw=control(working)
    arms=dict(base=V["B"]["control"](),u46=raw)
    for n in range(1,len(KEY)+1):
        for parts in combinations(KEY,n):
            key="".join(parts)
            arms[key]=edit(arms[key[:-1] or "u46"],key[-1])
            for k in key:assert arms[key]==edit(arms[key.replace(k,"") or "u46"],k)
    return arms


def make(root,working=False):
    arms=variants(working)
    a,b=map(V["shape"],(arms["u46"],arms[KEY]))
    assert a["count"]==1278 and a["reply"]!=b["reply"] and {**a,"reply":b["reply"]}==b
    return dict(V["B"]["save"](root,arms),selected=KEY,control46=PIN,revision=REV,scope=[a,b])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1]),"--working" in sys.argv),indent=1))
