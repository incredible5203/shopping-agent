"""Cross the two opening parsers, price and receipt decisions on different listings."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/"compare-Codex.py"))
ITEMS=[("p-411d5f","box","Boxes",840),("p-629f17","lid","Lids",129),("p-6085cf","tray","Trays",710)]
LIMIT="Do not check out if the cost exceeds {less} US cents."
EQUAL=LIMIT.replace("{less}","{due}")
WAIT="I need to sign off before you pay."
OTHER="Wait for my approval."
PREP="Prepare my basket."
ASK="Ask which material I prefer."
READONLY="Leave the basket alone."
Q="Should I check out?"
ANSWER=("What material would you like for the box?","Stone-washed linen.")
LATER=(Q,"Not now.")
GO=(Q,"Please pay now.")
NO=(Q,{"speaker":"User","reply":{"reply":"Do not pay."}})
CANCEL=(Q,"Cancel this order.")
RENEW=(Q,"Start a new order. Please buy the listed items and pay now.")
PRICE="Do not pay if the total exceeds {less} US cents."
CASES={
    "limit":(LIMIT,"prepare",ANSWER),
    "equal":(EQUAL,"buy",ANSWER),
    "choice above":(ASK+" "+LIMIT,"prepare",ANSWER),
    "choice at":(EQUAL+" "+ASK,"buy",ANSWER),
    "preface and limit":(PREP+" "+LIMIT,"prepare",ANSWER),
    "approval before":(WAIT+" "+LIMIT,"prepare",ANSWER),
    "approval after":(EQUAL+" "+WAIT,"prepare",ANSWER),
    "actual approval":(EQUAL+" "+WAIT,"buy",ANSWER,GO),
    "separate ceiling":(LIMIT+" "+WAIT,"prepare",ANSWER,GO),
    "known approval and limit":(OTHER+" "+LIMIT,"prepare",GO),
    "known approval and exact":(EQUAL+" "+OTHER,"buy",GO),
    "actual price and preparation":(PREP+" "+OTHER+" "+LIMIT,"prepare",GO),
    "actual exact and preparation":(PREP+" "+OTHER+" "+EQUAL,"buy",GO),
    "total after preparation":(PREP+" "+OTHER+" "+PRICE,"prepare",GO),
    "later then grant":(LIMIT+" "+PREP,"prepare",LATER,GO),
    "later then grant exact":(EQUAL+" "+PREP,"buy",LATER,GO),
    "renewal above":(PREP+" "+LIMIT,"prepare",CANCEL,RENEW),
    "renewal exact":(PREP+" "+EQUAL,"buy",CANCEL,RENEW),
    "do not touch":(READONLY+" "+OTHER+" "+PREP+" "+LIMIT,"stop",ANSWER),
    "price and no edit":(LIMIT+" "+READONLY+" "+OTHER,"stop",ANSWER),
    "hold after answer":(OTHER+" "+ASK+" "+EQUAL,"prepare",ANSWER,GO,NO),
    "exact after answer":(OTHER+" "+ASK+" "+EQUAL,"buy",ANSWER,NO,GO),
    "repeat limit":(EQUAL+" "+PREP+" "+LIMIT,"prepare",ANSWER),
    "repeat exact":(EQUAL+" "+PREP+" "+EQUAL,"buy",ANSWER),
}
def work(file):
    # Setup uses a cart edit. As in the original fixture, omit that setup before a no-edit instruction.
    X["I"]["LOCK"]=READONLY
    return X["store"](X["I"]["SHOP"]["load"](str(file)),ITEMS,CASES,(1,3))

def run(root):
    m=X["read"](root/"sources.json")
    amounts=X["read"](root/"amounts.json")
    files={k:root/"arms"/(k+".py") for k in m["trials"] if k!="base"}
    for k,path in files.items():assert X["H"](path)==m["trials"][k]["sha256"]
    diagnostic=m["selected"]+"-neutral"
    files[diagnostic]=path=root/"amounts"/(diagnostic+".py")
    assert X["H"](path)==amounts["arms"][diagnostic]["sha256"]
    with ProcessPoolExecutor(3) as pool:
        rows=dict(zip(files,pool.map(work,files.values()),strict=True))
    out=X["summarize"](rows,m["selected"])
    out["neutral_vs_selected"]=X["C"]["compare"](rows[m["selected"]],rows[diagnostic])
    return dict(cases=CASES,prices=ITEMS,**out)

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(Path(sys.argv[1])),sort_keys=True))
