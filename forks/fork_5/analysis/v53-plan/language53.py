"""Vary explicit wording and countermanded requests before and during a simulated visit."""
from pathlib import Path
import itertools
from types import SimpleNamespace
import csv
import json
import lzma
import re
import sys
import tempfile
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import questions53_pressure as pr
import questions53_controls as controls
from questions53_pressure import q
from space53 import layout,b

ARMS=("Z","N","D","ND","NX","DX","NDX","NDY","NDXY","F","G","H")
DIRECT=r'''            hit+=re.findall(r"(?:^|[.!?] )(?:please )?ask me (?:about |for )(?:my |the )?([a-z ]+?) before (?:you (?:choose|order|buy)|choosing|ordering|buying)[.!?]",q)
'''
EXTRA=r"""             and not re.search(r"\b(?:no (?:more |further )?(?:questions?|messages?|contact|need)|disregard|retract|obsolete|optional|not required|not necessary|only if|only after|any will do|no preference|changed my mind|ask about|ask which|ask what|answer is|sample|quote|scenario)\b",q)
             and not (self.no_contact or self.closed_questions or self.order_cancelled or self.order_paused or self.silent_order or self.receipts)
"""

SCOPE=r"""             and not (self.no_contact or self.closed_questions or self.order_cancelled or self.order_paused or self.silent_order or self.receipts)
             and all(re.match(r"(?:i want |i need |buy |order |purchase |(?:please )?ask me |i haven't said |go by |use the |before (?:you )?(?:pay|order|buy)|my (?:budget|limit|approval|permission|go-ahead) |if (?:nothing|no )|you have [0-9])",s.strip()) for s in re.split(r"[.!?]",q) if s.strip())
"""

def raw(arm):
    if arm=="H":
        return q.change(raw("G"),"|ask about|ask which|ask what|",r"|find out|check|confirm|consult|ask (?!me |again )|tell me|clarify|let me know|inquire|learn|verify|before that|")
    if arm=="G":
        stop=r"""             and not re.search(r"\b(?:no|without|stop|cease|avoid|halt|zero)\b[^.!?]*\b(?:messag|ask|question|contact|talk|communicat)\w*",q)
"""
        prefix="             and all(re.match("
        return q.change(raw("F"),prefix,stop+prefix)
    if arm=="F":
        source=raw("NDXY")
        return q.change(source,"|i haven't said |go by ","|(?:please )?wait for my (?:approval|ok|permission|consent) before (?:checkout|payment|ordering)$|i haven't said |go by ")
    if arm in ("Z","N"):return q.trial(arm)
    assert arm in ARMS
    block=q.N
    index=block.index("            if (len(hit)")
    if "D" in arm:
        prefix=block[:index] if "N" in arm else block[:block.index("            hit=")]
        block=prefix+DIRECT.replace("hit+=","hit+=" if "N" in arm else "hit=")+block[index:]
    if "X" in arm:
        block=q.change(block,'             and not re.search(r"\\b(?:ignore',EXTRA+'             and not re.search(r"\\b(?:ignore')
    if "Y" in arm:
        scope=SCOPE if "X" not in arm else SCOPE[SCOPE.index("             and all"):]
        block=q.change(block,'             and not re.search(r"\\b(?:ignore',scope+'             and not re.search(r"\\b(?:ignore')
    return q.change(q.trial("N"),q.N,block)

def program(arm):
    return q.base() if arm=="Z" else layout(raw(arm))

def wording(field):
    original=f"I haven't said which {field} I want, so ask me before you choose."
    direct=f"Please ask me about the {field} before ordering."
    yield "original",original,True
    yield "direct",direct,True
    yield "need",f"I haven’t said what {field} I need so ask me before you buy!",True
    yield "for",f"Ask me for my {field} before you order.",True
    yield "check",f"Before you choose, check with me about {field}.",True
    yield "which",f"Find out which {field} I prefer first.",True
    for label,request in (("original",original),("direct",direct)):
        for kind,suffix in (("stop","No further questions."),("contact","No messages."),("prior","Disregard that."),
              ("preference","Any will do."),("condition","Only if I give permission first."),
              ("change","I changed my mind."),("second","Ask about delivery first."),
              ("late","Only after I confirm the price."),("cancel","Actually, skip it."),
              ("repeat",request),("exclude","No preference."),("negative","That is not necessary.")):
            yield label+"-"+kind,request+" "+suffix,False
        yield label+"-quoted","The note reads “"+request+"”",False
        yield label+"-example","For example: "+request,False
        yield label+"-compound",request.replace(field,field+" or weight"),False

def probes(m):
    for item,field in (("backpack","lining"),("turntable","drive type"),("gloves","insulation"),
                       ("bookcase","finish"),("tea","flavor"),("cable","length")):
        for style,phrase,target in wording(field):
            o=controls.seed(m)
            o.items=[m.Item(item,item,1,[])]
            o.request=f"Buy one suitable {item}. "+phrase
            o.notes=["dropped width: at most 18 cm"]
            o.set_lanes({1:["weight",field,"material"]})
            o.asked=True
            picked=o.next_question()
            yield dict(key=item+"/"+style,request=o.request,target=target,focused=bool(picked and picked[1]==[field]),
                 words=picked[3] if picked else "")
        for flag in ("no_contact","closed_questions","order_cancelled","order_paused","silent_order","receipts"):
            o=controls.seed(m)
            o.items=[m.Item(item,item,1,[])]
            o.request=f"Buy one suitable {item}. "+next(wording(field))[1]
            o.notes=["dropped width: at most 18 cm"]
            o.set_lanes({1:["weight",field,"material"]})
            o.asked=True
            setattr(o,flag,True if flag!="receipts" else {1:("old",[])})
            picked=o.next_question()
            yield dict(key=item+"/"+flag,request=o.request,target=False,focused=bool(picked and picked[1]==[field]),
                 words=picked[3] if picked else "")

def explore(lab,arm):
    p=q.f.b.planning()
    t,_,_=p.drivers(lab)
    code=program(arm)
    assert len(code.encode())+89<900000
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/"agent.py"
        path.write_text(code)
        m=p.load(t,path)
        site=list(probes(m))
        print(arm,len(code.encode()),"positive",sum(r["focused"] and r["target"] for r in site),
              "extra",sum(r["focused"] and not r["target"] for r in site),flush=True)
        actions=[]
        def record(*args,**kw):
            edit=kw["edit"]
            def special(sc):
                edit(sc)
                assert sc["query"].count(pr.FACT)==1
                sc["query"]=sc["query"].replace(pr.FACT,words)
            kw["edit"]=special
            return t.h.run_one(*args,**kw)
        view=SimpleNamespace(**vars(t))
        view.h=SimpleNamespace(**vars(t.h))
        view.h.run_one=record
        for style,words,desired in wording("resolution"):
            if not desired and style not in ("original-stop","direct-stop","original-change","direct-change","original-second","direct-second"):continue
            for i,store,mode in itertools.product((9,10),("A","B"),("good","degraded")):
                r=pr.single(m,path,view,p,(i,store,mode,"wording",4))
                r.update(key=r["key"]+"/"+style,phrase=words,positive=desired)
                actions.append(r)
        print(arm,"visits",len(actions),"wins",sum(r["grade"] for r in actions),"wrong",sum(r["wrong"] for r in actions),flush=True)
        return dict(arm=arm,bytes=len(code.encode()),sha256=b.digest(code.encode()),choices=site,visits=actions)

if __name__=="__main__":
    assert b.source("agent_v52.py")==q.base()
    arm=sys.argv[2]
    result=explore(Path(sys.argv[1]).resolve(),arm)
    path=HERE/("language-"+arm+".json.xz")
    if "--record" in sys.argv:path.write_bytes(lzma.compress(json.dumps(result,sort_keys=True).encode()))
    assert result==json.loads(lzma.decompress(path.read_bytes()))
