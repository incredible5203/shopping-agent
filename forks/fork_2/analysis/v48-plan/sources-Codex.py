"""Construct disposable v48 trials from the frozen source and verified layout positions."""
from hashlib import sha256
from pathlib import Path
from itertools import combinations
import ast,json,runpy,subprocess,sys

HERE=Path(__file__).resolve().parent
A=HERE.parent
F=A.parent
Q=A/"v47-plan"
L=runpy.run_path(str(Q/"layout-Codex.py"))
V=runpy.run_path(str(Q/"trials-Codex.py"))
once=V["once"]
H=lambda b:sha256(b).hexdigest()
PIN="71e6c0c6fb8d7a41eebe60980ac2a5d5bab3bd064ed0b31d1ba7f1ebcdf68778"
REV="6163fb75fd921d86d3ea21757c9236befdda6f77"
KEY="anwf"
read=lambda n,r=Q:json.loads((r/(n+"-Codex.json")).read_bytes())


def control(working=False):
    data=(F/"agent_v47.py").read_bytes()
    assert H(data)==PIN and len(data)==899841
    for name in ("agent.py","dist/agent.py","agent_v47.py"):
        assert subprocess.check_output(["git","show",REV+":forks/fork_2/"+name],cwd=F)==data
        if working:assert data==(F/name).read_bytes()
    return data.decode()


def room(t,check=False):
    record=read("layout")["pdc"]
    if check:assert L["inspect"](F/"agent_v47.py")==record
    assert H(t.encode())==record["control"]==PIN
    lines=t.splitlines(keepends=True)
    for n,c in record["sites"]:
        s=lines[n-1]
        assert s[c-1:c+2]==" = "
        lines[n-1]=s[:c-1]+"="+s[c+2:]
    text="".join(lines)
    assert H(text.encode())==record["after"] and len(text.encode())==897841
    return text


def edit(t,k):
    if k=="a":
        return once(t,r"[\w-]+(?: [\w-]+){0,5},? please',instruction)",
                 r"[\w-]+(?: [\w-]+){0,5},? please|(?!(?:yes|sure|ok|okay|go ahead|do it|confirmed?|i agree|start|continue|stop|abort|no|wait)\b)[\w-]+(?: [\w-]+){0,5}',instruction)")
    if k=="n":
        t=once(t,"answer.get('role') in ('buyer','customer','user')",
             "str(answer.get('role',answer.get('sender'))).strip().lower() in ('buyer','customer','user')")
        return once(t,"{'role':'customer','reply':r.get('reply')})","{'role':'customer','reply':r.get('reply')},{'author':'customer','reply':r.get('reply')})")
    if k=="w":
        return once(t,r"and re.fullmatch(r'(?:please )?do not (?:pay|check out|place (?:the|my) order)(?: now)?',instruction):",
              r"and re.fullmatch(r'(?:(?:i need (?:some |more )?time|let me think|not yet|wait)[.,!] )?(?:please )?do not (?:pay|check out|place (?:the|my) order)(?: now)?|i no longer (?:agree to|authorize) (?:pay|checkout|payment)|not yet|not now',instruction):")
    anchor="        elif getattr(self,'joint_at',-1)==self.msg_used-1:self.joint_at+=1\n"
    if k=="f":
        return once(t,anchor,anchor+r"""        if self.reply_failed and re.fullmatch(r"(?:please )?(?:buy|order) [\w -]+[.!] if (?:my reply fails|delivery fails|you (?:cannot|can't) reach me|contact fails),? (?:do not (?:edit|change) (?:my|the) (?:cart|basket) or (?:pay|check out|purchase)|leave (?:my|the) (?:cart|basket) alone and do not (?:pay|check out|purchase))",' '.join(self.request.lower().split()).rstrip('.!')):
            self.mandate='stop'
""")
    if k=="blanket":return once(t,anchor,anchor+"        if self.reply_failed:self.mandate='stop'\n")
    if k=="contains":return once(t,anchor,anchor+"        if self.reply_failed and 'do not edit' in self.request.lower():self.mandate='stop'\n")
    if k=="erase":return once(t,anchor,anchor+"        if asking and not self.mandate and not self.reply_failed:self.cancelled_order=''\n")
    if k=="opening":
        return once(t,"|i must sign off first|(only i may","|i must sign off first|i need to sign off before you pay|(only i may").replace(
             "or s in ('never mind','ask me anything you need'",r"or re.fullmatch(r'prepare my (?:basket|cart)|my answer about the (?:label|card) is only text to copy|ask which [\w -]+ i prefer',s) or s in ('never mind','ask me anything you need'")
    if k=="skip":return once(t,"                else:\n                    return ''\n            revised=s==","                else:\n                    continue\n            revised=s==")
    if k=="string":return once(t,anchor,anchor+"        if asking and 'do not pay' in str(answer).lower():self.mandate='hold'\n")
    raise KeyError(k)


def variants(working=False,check=False,study=False):
    raw=control(working)
    space=room(raw,check)
    arms=dict(base=V["V"]["B"]["control"](),u47=raw,room=space)
    for n in range(1,len(KEY)+1):
        for parts in combinations(KEY,n):
            key="".join(parts)
            arms[key]=edit(arms[key[:-1] or "room"],key[-1])
            for k in key:assert arms[key]==edit(arms[key.replace(k,"") or "room"],k)
    if study:
        for k in ("blanket","contains","erase","opening","skip","string"):
            arms[k]=edit(space,k)
        arms["combined"]=edit(arms[KEY],"opening")
    return arms


def make(root,working=False,study=False):
    arms=variants(working,True,study)
    a,b,c=[V["V"]["shape"](arms[k]) for k in ("u47","room",KEY)]
    assert a==b and a["count"]==1278 and a["reply"]!=c["reply"] and dict(a,reply=c["reply"])==c
    return dict(V["V"]["B"]["save"](root,arms),selected=KEY,control47=PIN,revision=REV,scope=[a,b,c])


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1]),"--working" in sys.argv,"--study" in sys.argv),indent=1))
