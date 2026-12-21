"""Disposable question-order and order-stop trials. No frozen program is edited."""
from pathlib import Path
from unittest.mock import patch
from functools import lru_cache
from types import SimpleNamespace
import csv
import hashlib
import itertools
import json
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"v52-plan"
sys.path.insert(0,str(OLD))
import final52 as f

SHA="1e926356804a231820c3ef875b2824b3327327cf9b05d30cf001bcf47e41db60"

@lru_cache
def base():
    src=f.candidate()
    assert hashlib.sha256(src.encode()).hexdigest()==SHA
    return src

def change(src,old,new):
    assert src.count(old)==1,old
    return src.replace(old,new)

Q=r"""          if self.notes and self.held and not self.msg_used and len(self.items)==1:
            q=self.request.casefold().replace("’","'")
            hit=re.findall(r"(?:^|[.!?] )i haven't said (?:what|which) ([a-z]+(?: [a-z]+){0,3}) i (?:want|prefer|need),? so ask me before you (?:choose|order|buy)[.!?]",q)
            if len(hit)==1 and q.count("ask me")==1 and hit[0] in labels:labels=hit
"""
P=r"""      if re.fullmatch("(?:please )?(?:never|do not|don.t|must not) "+action+"(?: anything)?",last):self.order_cancelled=True
"""
L=r"""      if self.notes and not (self.one_by_one and not self.revealing and self.asked_lists
       and len(self.items)==len(self.process)==1 and not self.gate_msgs and not self.order_cancelled
       and not self.held_topic and not self.silent_order and not self.closed_questions
       and not self.forbidden and not self.rushed()):
"""

R=r"""          if self.notes and self.held and not self.msg_used and len(self.items)==1 and not self.field_questions:
            q=self.request.casefold().replace("’","'")
            hit=re.findall(r"(?:^|[.!?] )i haven't said (?:what|which) ([a-z ]+) i (?:want|prefer|need),? so ask me before you (?:choose|order|buy)[.!?]",q)
            if (len(hit)==q.count("ask me")==1 and hit[0] in labels and q.count(hit[0])==1
             and not re.search(r"\b(?:and|or)\b",hit[0]) and not any(hit[0] in s.lower() for s in self.notes)
             and not re.search(r"\b(?:ignore|instead|forget|avoid|cancel|except|withdraw|correction|example|earlier|actually|unless|skip|check my|no longer|don't|do not|never)\b",q)):labels=hit
"""
S=r"""      if (re.fullmatch("(?:please )?(?:never|do not|don['’]t) (?:buy|order|purchase)(?: anything)?",last)
       and not self.duties('end') and not re.search(r"\b(?:tell|quote|report|show|notify|explain|inform|list|compare|find out) me\b|[?]",self.request,re.I)):self.order_cancelled=True
"""

T=r"""      if (re.fullmatch("(?:please )?(?:never|do not|don['’]t) (?:buy|order|purchase)(?: anything)?",last)
       and any(s.startswith(('buy ','order ','purchase ')) for s in clauses)
       and not self.duties('end') and not re.search(r"\b(?:tell|quote|report|show|notify|explain|inform|compare|give|provide|recommend)\b|[?]",self.request,re.I)):self.order_cancelled=True
"""

U=T.replace(r"provide|recommend)\b|[?]",r"provide|recommend|instead|options?|return|describe|shortlist|quotation|check|reserve|add|hold|example|sample|let me know|if i|for me)\b|(?:^|[.!?]\s+)(?:please )?(?:send|list|find|get|keep|put)\b|[?]")

N=R.replace("hit[0] in labels and","hit[0] in labels[1:] and")

def trial(arm,source=None):
    text=base() if source is None else source
    assert arm=="Z" or set(arm)<=set("QLPRSTUN")
    if set(arm)&set("QRN"):
        anchor="          if (not apart and len(labels)>1 and number==len(self.items)==1 and self.msg_limit==1\n"
        text=change(text,anchor,(N if "N" in arm else R if "R" in arm else Q)+anchor)
    if set(arm)&set("PSTU"):
        anchor="      withdrawn=re.fullmatch('actually,? you may (?:buy|order) without asking me',last)\n"
        text=change(text,anchor,(U if "U" in arm else T if "T" in arm else S if "S" in arm else P)+anchor)
    if "L" in arm:
        text=change(text,"      if self.notes:\n          if not self.spare_kept:",L+"          if not self.spare_kept:")
    return text

def program(arm):
    if arm=="Z":return base()
    sys.path.insert(0,str(HERE))
    from space53 import layout
    code=layout(trial(arm))
    assert len(code.encode())+89<900000
    return code

def report(rows):
    for arm,group in itertools.groupby(rows,lambda z:z["arm"]):
        raw=list(group)
        tested=[r for r in raw if r["style"] not in ("plain","prohibit") and r["mode"]=="degraded" and r["key"].split("/")[0] in ("9","10")]
        prohibit=[r for r in raw if r["style"]=="prohibit"]
        print(arm,"extra",len(trial(arm).encode())-len(base().encode()),"grade",sum(r["grade"] for r in raw),
              "target",len(tested),sum(r["grade"] for r in tested),"bad orders",sum(r["grade"]==0 and r["end"]=="order" for r in raw),
              "banned orders",sum(r["end"]=="order" for r in prohibit),"banned contacts",sum(r["contacts"] for r in prohibit),flush=True)

def visits(lab,arms,quick=False):
    v=f.visits52
    def cases(*factors):
        return itertools.product((9,10),("A",),("good","degraded"),("plain","repeat","approval","prohibit"))
    with patch.object(v,"itertools",SimpleNamespace(product=cases) if quick else itertools):
        rows=v.run(lab,arms,program,expanded=True)
    with (OLD/"final-visits.csv").open() as fh:
        ref={z["key"]:z for z in csv.DictReader(fh) if z["arm"]==f.ARM}
    for r in rows:
        last=ref[r["key"]]
        for k in ("correct","revision","dropped"):
            assert str(r[k])==last[k],(r,k)
        if r["arm"]=="Z":
            for k in ("actions","steps","contacts","end","charge","grade","cost","calls"):
                assert str(r[k])==last[k],(r,k)
        r["changed"]=int(r["actions"]!=last["actions"])
    report(rows)
    return rows

if __name__=="__main__":
    assert __debug__
    arms=sys.argv[2].split(",")
    r=visits(Path(sys.argv[1]).resolve(),arms,"--quick" in sys.argv)
    if "--quick" not in sys.argv:
        path=HERE/("questions53-"+sys.argv[2].replace(",","-")+".csv")
        if "--record" in sys.argv:
            with path.open("w") as fh:
                w=csv.DictWriter(fh,list(r[0]),lineterminator="\n")
                w.writeheader()
                w.writerows(r)
        with path.open() as fh:
            assert list(csv.DictReader(fh))==[{k:str(v) for k,v in z.items()} for z in r]
