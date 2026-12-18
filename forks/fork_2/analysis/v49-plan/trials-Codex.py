"""Generate local trial sources only. Require pinned input and reversible layout."""
from pathlib import Path
from itertools import combinations
from hashlib import sha256
import json,sys,runpy,subprocess
HERE=Path(__file__).resolve().parent
A=HERE.parent
F=A.parent
R=runpy.run_path(str(A/"v48-plan/refine-Codex.py"))
S=R["S"]
B=runpy.run_path(str(A/"v36-plan/baseline-Codex.py"))
once=R["once"]
H=lambda x:sha256(x).hexdigest()
PIN="b15e15937a5d6d3e62be1c6d6b283745cb9dc84a1a9922485e65cda5a60a5f86"
REV="e92297773759e91185bb2374cc48c6736e262aeb"
anchor="            if self.cart_lines:\n                self.note_exclusions(words)"
delay=r"(?:no[.! ,]+)?(?:not (?:yet|now)|wait)|(?:please )?hold off (?:on )?(?:payment|paying|checkout|checking out|placing (?:my|the) order)"
denial=r"(?:please )?do not (?:pay|check out|place (?:the|my) order)(?: now)?"

def edit(t,k):
    if k=="c":return edit(edit(t,"j"),"f")
    if k in ("j","y"):
        original="if direct and topic and asking and re.fullmatch(" if k=="j" else "if topic and asking and isinstance(answer,dict):"
        protected=r"not (self.shopper_words and re.search(r'\b(?:next|following|final) (?:answer|reply|message)\b.{0,75}\b(?:text|print|tag|inscription|label|title|slogan|wording)\b',self.shopper_words[-1],re.I))"
        token="if direct and topic and asking and " if k=="j" else "if topic and asking and "
        change=edit(t,"d" if k=="j" else "n")
        change=once(change,original,original.replace(token,token+protected+" and "))
        if k=="j":
            change=once(change,delay+"',instruction",delay+r"(?: for (?:now|the moment|a while))?"+r"|(?:i no longer authorize (?:checkout|payment)|(?:please )?do not place my order(?: now)?)',instruction")
        return change
    if k=="d":
        return once(t,anchor,f"""            if direct and topic and asking and re.fullmatch(r'{delay}',instruction):
                self.mandate='stop' if limit=='stop' or self.mandate=='stop' else 'hold'
                if active:self.pay_term=active
"""+anchor)
    if k=="n":
        return once(t,anchor,"""            if topic and asking and isinstance(answer,dict):
                a=answer
                for depth in range(2):
                    roles=[str(v).strip().lower() for k,v in a.items() if k in ('role','author','sender','speaker','from_role')]
                    if (not depth and not roles or any(x not in ('user','buyer','customer') for x in roles) or a.keys()-{'role','author','sender','speaker','from_role','reply','data'}):break
                    a=a.get('reply')
                    if not isinstance(a,dict):
                        if isinstance(a,str) and re.fullmatch(r'"""+denial+"|"+delay+"""',' '.join(a.lower().split()).rstrip('.!')):
                            self.mandate='stop' if limit=='stop' or self.mandate=='stop' else 'hold'
                            if active:self.pay_term=active
                        break
"""+anchor)
    if k=="f":
        t=once(t,r"[\w -]+[.!] if (?:my reply fails",r"[\w -]+[.!] (?:(?:use my default address|it is a gift)[.!] )?if (?:my reply fails")
        t=once(t,"reach me|i cannot be reached|contact fails","(?:reach|contact) me|i cannot be (?:reached|contacted)|contact fails")
        return once(t,"do not (?:edit|change) (?:my|the) (?:cart|basket) or (?:pay|check out|purchase)|leave (?:my|the) (?:cart|basket) alone and do not","do not (?:edit|change|modify) (?:my|the) (?:cart|basket) or (?:pay|check out|purchase)|(?:leave|keep) (?:my|the) (?:cart|basket) (?:alone|unchanged) and do not")
    if k=="p":return once(edit(t,"o"),"my answer about the (?:label|card) is only text to copy|","")
    if k=="o":
        return once(S["edit"](t,"opening"),r"ask which [\w -]+ i prefer',s)",r"ask which (?:colou?r|finish|material|size) i prefer',s)")
    if k=="mirror":
        return once(t,anchor,"""            if topic and asking and isinstance(answer,dict) and answer=={'title':words,'reply':words} and re.fullmatch(r'"""+denial+"""',instruction):self.mandate='hold'
"""+anchor)
    if k=="late":
        return once(t,anchor,"""            if asking and 'not now' in words.lower():self.mandate='hold'
"""+anchor)
    if k=="wide":
        return once(t,anchor,"""            if asking and re.search(r'do not (pay|check out|place)',str(answer),re.I):self.mandate='hold'
"""+anchor)
    if k=="reset":
        return once(t,anchor,r"""            if direct and topic and self.cancelled_order and re.fullmatch(r'start a new order\. please buy the listed items and pay now',instruction):self.cancelled_order=''
"""+anchor)
    return S["edit"](t,k)

def main(root,key,work,study):
    path=F/"agent_v48.py"
    raw=path.read_bytes()
    assert H(raw)==PIN and len(raw)==899352
    for p in ("agent.py","dist/agent.py","agent_v48.py"):
        assert subprocess.check_output(["git","show",REV+":forks/fork_2/"+p],cwd=F)==raw
        if work:assert (F/p).read_bytes()==raw
    layout=S["L"]["inspect"](path)
    lines=raw.decode().splitlines(keepends=True)
    for n,c in layout["sites"]:
        line=lines[n-1]
        assert line[c-1:c+2]==" = "
        lines[n-1]=line[:c-1]+"="+line[c+2:]
    room="".join(lines)
    assert H(room.encode())==layout["after"]
    arms=dict(base=B["control"](),u48=raw.decode(),room=room)
    for size in range(1,len(key)+1):
        for seq in combinations(key,size):
            name="".join(seq)
            arms[name]=edit(arms[name[:-1] or "room"],name[-1])
    if study:
        for alt in ["skip","erase","blanket","late","wide","mirror","reset"]:
            arms[alt]=edit(room,alt)
    a,b,c=[R["shape"](arms[x]) for x in ("u48","room",key)]
    assert a==b and a["count"]==1278 and dict(a,methods=c["methods"])==c
    info=B["save"](root,arms)
    return dict(info,selected=key,control48=PIN,revision=REV,scope=[a,b,c],layout=layout)

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2],"--working" in sys.argv,"--study" in sys.argv),sort_keys=False))
