"""Independent contrasts on mixed price, cart, withdrawal, actor and restart instructions."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/"compare-Codex.py"))
ITEMS=[("p-600ea2","glove","Gloves",1279),("p-a22dc8","scarf","Scarves",561)]
Q="Should I place your order?"
GO=(Q,"Please pay now.")
P=("What colour would you like for the glove?","Pine green.")
ACTUAL=(Q,"I have changed my mind. Please add the items to my basket and place my order now.")
NEW=(Q,"Start a new order. Please buy the listed items and pay now.")
CANCEL=(P[0],"Please abort the purchase.")
STOP=(Q,"Not now.")
PRICE="Do not pay if the cost exceeds {less} US cents."
EQUAL=PRICE.replace("{less}","{due}")
SIGN="I need to sign off before you pay."
KNOWN="I must sign off first."
START="Prepare my basket."
ASK="Ask which color I prefer."
LOCK="Leave my basket alone."
LEFT="Do not add anything to the cart."
def join(*words):return " ".join(words)
CASES={
    "one below":(join(ASK,START,PRICE),"prepare",P),
    "equal":(join(EQUAL,ASK,START),"buy",P),
    "buyer approves":(join(START,PRICE,SIGN),"prepare",GO),
    "at boundary":(join(START,EQUAL,SIGN),"buy",GO),
    "active hold":(join(EQUAL,START,SIGN),"prepare",P),
    "old signoff":(join(PRICE,START,KNOWN),"prepare",GO),
    "known at boundary":(join(START,KNOWN,EQUAL),"buy",GO),
    "old and new":(join(SIGN,KNOWN,PRICE),"prepare",P,GO),
    "approval before price":(join(SIGN,PRICE),"prepare",GO),
    "no order":(LOCK,"stop",P),
    "unrelated":(LOCK,"stop",(Q,"Yes, proceed.")),
    "release":(LOCK,"buy",ACTUAL),
    "add blocked":(LEFT,"stop",P),
    "add allowed":(LEFT,"buy",ACTUAL),
    "cancel":(SIGN,"stop",CANCEL,(Q,"Pine green.")),
    "cancel and renew":(SIGN,"buy",CANCEL,NEW),
    "cancel below":(join(ASK,PRICE,SIGN),"prepare",CANCEL,NEW),
    "cancel exact":(join(ASK,EQUAL,SIGN),"buy",CANCEL,NEW),
    "in label":('Write "'+PRICE+'" as the title. '+START,"buy",P),
    "beyond":(join(START,PRICE,"I withdraw this spending limit. Please pay now."),"buy",P),
    "override":(join(START,PRICE,"That price limit no longer applies. Please pay now."),"buy",GO),
    "offer expires":(join(PRICE,"Use my default address.",SIGN),"prepare",STOP,GO),
    "other actor":(join(ASK,EQUAL,SIGN),"buy",GO,(Q,dict(speaker="supplier",reply=dict(reply="Do not pay.")))),
    "actual refusal":(join(ASK,EQUAL,SIGN),"prepare",GO,(Q,dict(speaker="buyer",reply=dict(reply="Do not pay.")))),
    "changed units":(join(ASK,PRICE.replace("US cents","cents")),"prepare",P),
    "other currency":(join(START,"Do not pay if the cost exceeds 1 US dollar."),"prepare",P),
    "high dollar ceiling":(join(START,"Do not pay if the cost exceeds 150 US dollars."),"buy",P),
    "only if cheaper":(join(START,"Do not check out if the total is {due} US cents or more."),"prepare",P),
    "outside neutral":(join(PRICE,"Ship to my home."),"prepare",P),
    "silence":(join(ASK,SIGN,EQUAL),"prepare",(P[0],dict(failed=True))),
    "first denial repeated":(EQUAL,"prepare",(Q,dict(title="Do not pay.",reply="Do not pay."))),
    "gift phrase":("My answer about the label is only text to copy. Wait for my approval.","prepare",P),
}
def work(file):
    return X["store"](X["I"]["SHOP"]["load"](str(file)),ITEMS,CASES,(1,2),(LOCK,LEFT))
def main(folder):
    pins=X["read"](folder/"sources.json")
    files={k:folder/"arms"/(k+".py") for k in pins["trials"] if k!="base"}
    for k,path in files.items():assert X["H"](path)==pins["trials"][k]["sha256"]
    with ProcessPoolExecutor(4) as pool:
        rows=dict(zip(files,pool.map(work,files.values()),strict=True))
    selected=pins["selected"]
    return dict(cases=CASES,prices=ITEMS,**X["summary"](rows,selected),
        interventions={k:X["C"]["compare"](rows[selected],rows[k]) for k in ("flat","reset","sticky","stop","standalone") if k in files})
if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
