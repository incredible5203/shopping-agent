"""Diagnostic only. Distinguish initial term admission from later term persistence."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/"compare-Codex.py"))
V=X["S"]
ON="Do not pay if the total exceeds {less} US cents."
AT=ON.replace("{less}","{due}")
PREP="Prepare my basket."
ASK="Ask which material I prefer."
INFO="Use my default address."
Q="Should I check out?"
SPRING=(Q,"Please pay now.")
P=("What material would you like for the folder?","Oak.")
DELAY=(Q,"Not now.")
LATER=(Q,"Please hold off on payment.")
CANCEL=(P[0],"Cancel my order.")
RESET=(Q,"Start a new order. Please buy the listed items and pay now.")
FREE="I withdraw that restriction. Please pay now."
PRICE=[("p-376bf3","folder","Folders",344),("p-15fe84","binder","Binders",765)]
CASES={
    "bare":(ON,"prepare",P),"equal":(AT,"buy",P),
    "prepare first":(PREP+" "+ON,"prepare",P),"prepare last":(ON+" "+PREP,"prepare",P),
    "neutral before":(INFO+" "+ON,"prepare",P),"neutral after":(AT+" "+INFO,"buy",P),
    "question":(ASK+" "+ON,"prepare",P),"question equal":(ASK+" "+AT,"buy",P),
    "two limits":(AT+" "+PREP+" "+ON,"prepare",P),
    "cap and wait":(PREP+" "+ON+" Wait for my approval.","prepare",P),
    "separate release":(PREP+" "+ON+" "+FREE,"buy",P),
    "quoted":('Print "'+ON+'" on the label.',"buy",P),
    "later":(ON,"prepare",DELAY,SPRING),"delayed":(PREP+" "+ON,"prepare",LATER,SPRING),
    "renew at fee":(PREP+" "+AT,"buy",LATER,SPRING),
    "after cancellation":(ON,"prepare",CANCEL,RESET),
    "over fee on retry":(PREP+" "+ON,"prepare",CANCEL,RESET),
    "renew after cancellation":(AT,"buy",CANCEL,RESET),
    "new active approval":(PREP+" Wait for my approval. "+AT,"prepare",P),
}

def main(n):
    m=X["read"](n/"sources.json")
    T=runpy.run_path(str(HERE/"trials-Codex.py"))
    root=n/"amounts"
    root.mkdir()
    arms={}
    for k in ("room",m["selected"]):
        file=n/"arms"/(k+".py")
        assert X["H"](file)==m["trials"][k]["sha256"]
        control=file.read_text()
        anchor="                terms=[re.fullmatch(r'do not (?:check out|pay)"
        local=T["once"](control,anchor,r"""                entries=[x for x in entries if not re.fullmatch(r'prepare my (?:cart|basket)|use my default address|ask which (?:colou?r|finish|material|size) i prefer',x)]
"""+anchor)
        for tag,text in (("current",control),("neutral",local),("reset",T["edit"](control,"reset")),("both",T["edit"](local,"reset"))):
            p=root/(k+"-"+tag+".py")
            p.write_text(text)
            agent=X["I"]["SHOP"]["load"](str(p))
            rows=X["store"](agent,PRICE,CASES,(1,2))
            if tag=="current":before=rows
            c=X["C"]
            arms[p.stem]=dict(bytes=p.stat().st_size,sha256=X["H"](p),stats=c["stats"](rows),delta=c["compare"](before,rows),
                trace={i:v for i,v in rows.items() if i.endswith("/1/0/direct/0") or v!=before[i]})
    return dict(cases=CASES,arms=arms)

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
