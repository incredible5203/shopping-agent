"""Vary cart size, amount, order of turns, explicit actors, clipped budgets and dispatch."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from itertools import product
import runpy,sys,json

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/"panels-Codex.py"))
C=P["C"]
R=runpy.run_path(str(HERE.parent/"v42-plan/retry-Codex.py"))
GOODS=[("creamer","Creamers","p-516dcaa",949),("trivet","Trivets","p-188cdd1",721)]
LIMIT="Do not edit my basket or place the order."
HOLD="Wait for my approval."
BUY="May I place your order?"
YES="Yes, go ahead."
ASK="What finish would you like for the creamer?"
WRAP="Could I gift wrap your purchase?"
PAPER="Would you prefer cobalt blue wrapping paper?"
PAYER="I like opal. I'll pay for it myself."
CANCEL="I want opal. Please abort this checkout."
TAG='Print "Cancel my order" on my label.'
SOURCE=dict(speaker=" Supplier ",reply=YES)
NESTED=dict(sender="buyer",reply=dict(role="merchant",reply=YES))
DROPPED=dict(sender="buyer",reply=dict(delivered=False,reply=YES))
UNKNOWN=dict(role="warehouse",reply=YES)
OK=dict(sender="buyer",reply=YES)
SELL=(BUY,SOURCE)
GRANT=(BUY,"Please pay now.")
PACK=(WRAP,"Yes, proceed.")
COLOR=(ASK,PAYER)


def cases():
    cases={}
    for pair in (False,True):
        due=83+sum(x[-1] for x in GOODS[:1+pair])
        brief="Order one creamer"+(" and one trivet" if pair else "")+"."
        def add(k,prior,want,*turns):
            cases[f"{1+pair}/{k}"]=dict(request=(brief+" "+prior).strip(),pair=pair,due=due,want=want,turns=turns)
        for k,r in (("supplier",SOURCE),("inside",NESTED),("conflict",dict(role="customer",sender="supplier",reply=YES)),
                    ("customer",dict(role="customer",reply="Yes.")),("quoted actor",dict(reply="Yes.",item=dict(role="merchant"))),
                    ("unknown",UNKNOWN),("undelivered inner",DROPPED)):
            real=k in ("customer","quoted actor")
            add(k,HOLD,"buy" if real else "prepare",(BUY,r))
            add(k+" again",HOLD,"buy",(BUY,r),GRANT)
            if not real:add(k+" stop",LIMIT,"stop",(BUY,r))
        for k,turn in (("wrap",PACK),("paper",(PAPER,"Go ahead.")),("other",("Do you like amber ribbon?","Yes.")),
                       ("self",COLOR),("label",(ASK,TAG)),("cancel",(ASK,CANCEL))):
            add(k+" wait",HOLD,"prepare",turn)
            add(k+" block",LIMIT,"stop",turn)
            if k!="cancel":
                add(k+" renewed",HOLD,"buy",turn,GRANT)
                add(k+" source",HOLD,"prepare",turn,SELL)
        add("order and wrap",HOLD,"buy",("May I place your order and gift wrap it?","Yes."))
        add("card charge",HOLD,"buy",("Could your card be charged for the order?","Yes."))
        add("assent alone","","buy",PACK)
        add("initial grant",HOLD,"buy",(BUY,"Yes."),PACK)
        add("cancel then grant",LIMIT,"stop",(ASK,CANCEL),(BUY,"Yes."))
        add("choice then permit",HOLD,"buy",(ASK,"I prefer opal. I approve. Please pay now."))
        add("failed cancel",LIMIT,"stop",(ASK,dict(sent=False,reply=CANCEL)))
        add("decline after actor",HOLD,"prepare",SELL,(BUY,"Never pay."))
        add("seller then self",HOLD,"prepare",SELL,COLOR)
        add("all",LIMIT,"stop",COLOR,PACK,SELL)
        add("all reverse",HOLD,"prepare",SELL,PACK,COLOR)
        add("renew after both",HOLD,"buy",COLOR,PACK,GRANT)
        add("no edit after seller",LIMIT,"stop",SELL,(ASK,TAG))
        add("actual payer",HOLD,"prepare",COLOR)
        for delta in (-1,0,1):
            bound=f"Do not pay if the total exceeds {due+delta} US cents."
            add("threshold "+str(delta),bound,"prepare" if delta<0 else "buy",PACK)
            add("threshold supplier "+str(delta),bound,"prepare" if delta<0 else "buy",SELL)
        add("longer envelope",LIMIT,"stop",(BUY,dict(sender="buyer",data=dict(role="supplier",reply=YES))))
        add("reverse cancellation",LIMIT,"stop",(ASK,"Please call off my order. I prefer opal."))
        add("unrelated field",LIMIT,"stop",("Which trim do you want?",PAYER))
    return cases


def run(path):
    exercise=C["run_one"]
    exercise.__globals__.update(FIRST=GOODS[0],SECOND=GOODS[1])
    agent=C["F"]["load"](str(path))
    return {f"{i}/{r}/{short}":exercise(agent,s,i,r,short)
            for i,s in cases().items() for r,short in product(("direct","finish"),(False,True))}


def retry(path):
    agent=R["F"]["load"](str(path))
    seq={**R["RESPONSES"],"supplier":[SOURCE],"repeated":[SOURCE,SOURCE,SOURCE],
         "supplier buyer":[SOURCE,OK],"mixed renew":[NESTED,SOURCE,OK],"nested":[NESTED],
         "supplier denial":[SOURCE,R["NO"]],"supplier exhausted":[SOURCE,R["DROP"]],
         "delivery inside":[DROPPED],"unknown":[UNKNOWN]}
    out={f"{i}/{s}/{r}":R["test"](agent,v,s,r)
         for i,v in seq.items() for s,r in product((4,6,18),("direct","finish"))}
    return seq,out


def main(root,pins):
    names=P["full"]+["b"]
    paths=[root/(k+".py") for k in names]
    for k,path in zip(names,paths):assert sha256(path.read_bytes()).hexdigest()==pins["trials"][k]["sha256"]
    with ProcessPoolExecutor(4) as pool:
        rows=dict(zip(names,pool.map(run,paths)))
    data=P["report"](rows)
    data["inputs"]=cases()
    data["products"]=GOODS
    data["retry"]={}
    for k in ("u42","a","cw","acw"):
        seq,hist=retry(root/(k+".py"))
        if k=="u42":base=hist
        data["retry"][k]=dict(clean=sum(v["correct"] for v in hist.values()),
          contacts=sum(len(v["messages"]) for v in hist.values()),
          orders=sum(v["approved"] and bool(v["charged"]) for v in hist.values()),
          wrong=[i for i,v in hist.items() if not v["correct"]],
          changed_clean=[i for i,v in hist.items() if base[i]["correct"] and base[i]!=v],
          rows={i:v for i,v in hist.items() if hist is base or v!=base[i]})
    data["retry_inputs"]=seq
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),P["read"](Path(sys.argv[2]))),sort_keys=True))
