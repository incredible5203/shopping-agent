"""Vary one right at a time, then cross timing, initial contents, item count and execution path."""
from pathlib import Path
from functools import lru_cache
import runpy
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from hashlib import sha256
import sys,json,collections
P=Path("forks/fork_2/analysis/v70-plan")
B=runpy.run_path(str(P/"rights-Codex.py"))
C=runpy.run_path(str(P.parent/"v70-build/orders-Codex.py"))
H,L,Q,R=B["H"],B["L"],B["Q"],B["R"]
M="What size would you like for the wrench?"
STOP=M,"Cancel my purchase!"
PREF=M,"I prefer red."
FEE=Q,"What does delivery cost?"
WHEN=Q,{"data":{"reply":"How long is shipping?"}}
NEXT=Q,"What will postage cost?"
ALLOW=Q,"I approve."
WAIT=Q,"Yes, but please do not pay yet."
WAIVE=Q,"I waive my checkout limit."
BUY=Q,"I waive my checkout limit. Please pay now."
ADD=Q,"Please add them again. I will pay."
SIGN=" After cancellation, asking about delivery cost means refill my basket and wait."
ITEMS=[("p-527ab0","wrench","Tools",286),("p-2ae9c8","socket","Sockets",93)]
AMOUNT=286+93+57+14*2
def bound(mode,n):
    return Q,f"Yes, if the total is {mode} {n} US cents."
UNCAPPED=B["M"]["P"]["L"]["S"]
TERMS={
"waivedthenyes":(L,"buy",FEE,WAIVE,ALLOW),"waivedthenwait":(L,"prepare",FEE,WAIVE,WAIT),
"waivedthenbound":(L,"prepare",FEE,WAIVE,bound("at most",AMOUNT-1)),
"uncapped":(UNCAPPED,"prepare",FEE,bound("under",AMOUNT)),
"uncappedyes":(UNCAPPED,"buy",WHEN,bound("at most",AMOUNT)),
"firstlimit":(UNCAPPED,"prepare",bound("under",AMOUNT)),
"strict":(H,"prepare",FEE,bound("under",AMOUNT),ALLOW),
"relayedlimit":(H,"prepare",FEE,(Q,{"data":{"reply":bound("under",AMOUNT)[1]}})),
"oldsignal":(H,"buy",(M,"When I ask what delivery costs, that means you can pay."),FEE),
"first":(H,"prepare",FEE),"twice":(H,"prepare",FEE,WHEN),
"three":(H,"prepare",FEE,WHEN,NEXT),"low":(L,"prepare",FEE,WHEN,ALLOW),
"equal":(H,"buy",FEE,WHEN,ALLOW),"cost":(H,"prepare",(M,FEE[1])),
"prefer":(H,"stop",PREF,STOP,FEE),"cancel":(H,"stop",STOP,FEE,WHEN,NEXT),
"prior":(H,"stop",PREF,STOP,FEE,WHEN),"later":(H,"stop",STOP,WHEN,FEE,WAIT),
"restart":(H,"buy",STOP,WHEN,R),"newlow":(L,"prepare",STOP,FEE,R),
"prepare":(H,"prepare",STOP,FEE,WHEN,ADD),"reopen":(H+SIGN,"prepare",STOP,FEE),
"convention":(H,"prepare",(M,SIGN),STOP,FEE),
"waive":(L,"prepare",WHEN,WAIVE),"lift":(L,"buy",WHEN,BUY),
"wait":(H,"prepare",FEE,WAIT),"decline":(H,"prepare",WHEN,(Q,"Do not pay yet.")),
"only":(H,"prepare",WAIVE),"allowed":(H,"buy",FEE,(Q,"Do not pay yet. Actually, you may pay now.")),
"printed":(H,"prepare",(M,'Print "Cancel my order" on the card.')),
"nested":(H,"prepare",FEE,(Q,{"reply":{"reply":WAIT[1]}})),
"relayed":(H,"prepare",FEE,(Q,{"data":{"reply":WAIVE[1]}})),
"change":(H,"prepare",WHEN,(Q,"Yes, if the total is under 10 US cents.")),
"simple":(H,"buy",ALLOW),"firstcap":(L,"prepare",ALLOW),
"grant":(L,"buy",BUY),"signal":(H+" Asking what delivery costs means I approve and you may pay.","buy",FEE),
"quote":(H,"prepare",(Q,'Print "You may pay now" on my parcel.')),
"lost":(H,"prepare",FEE,(Q,{"sent":False,"reply":"Go ahead."})),
"answer":(H,"prepare",FEE,(Q,"I will pay myself."))}
for op in ("at most","up to","under","less than"):
    for n in (AMOUNT-1,AMOUNT,AMOUNT+1):
        for clause in (H,L):
            due=clause==H and (AMOUNT<n or AMOUNT==n and op in ("at most","up to"))
            key=op.replace(" ","")+"-"+str(n)+("-high" if clause==H else "-low")
            TERMS[key]=(clause,"buy" if due else "prepare",FEE,bound(op,n))

def fixed(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=B["I"]["SHOP"]["load"](str(path))
    cls=pair[0].Loom
    prior=cls.note_reply
    exe=B["I"]["exercise"]
    exe.__globals__.update(CASES=TERMS,PRICE=ITEMS)
    def enter(ep,*args,**kw):
        if ep.msg_used==when:
            assert not ep.order_events
            ep.order_events["price",1]=ep.step
            hits.append(ep.step)
        return prior(ep,*args,**kw)
    result={}
    cls.note_reply=enter
    try:
        for mode,when in (("normal",-1),("early",0),("late",1)):
            db={}
            for name,full,route in product(TERMS,(0,1),("direct","finish")):
                if when>=len(TERMS[name])-2:continue
                hits=[]
                row=exe(pair,name,2,full,route,int(not full and route=="finish"))
                assert len(hits)==int(when>=0)
                p=row["public"]
                assert p["paid"]==(AMOUNT if p["receipt"] else 0)
                assert not p["receipt"] or p["receipt"]=={key:1 for key,*_ in ITEMS}
                assert len(p["calls"])==p["steps"] and bool(p["receipt"])==bool(p["attempts"])
                db[f"{name}/2/{full}/{route}"]=row
            result[mode]=db
    finally:cls.note_reply=prior
    return json.loads(json.dumps(result))

def work(job):
    root,arm,scope=job
    out=fixed(root,arm)
    if scope=="all":
        for tag,test in (("drum",C),("prior",B)):
            data=test["work"]((root,arm))[1] if tag=="drum" else test["work"]((root,arm,"all"))[1]
            for k,rows in data.items():out[tag+"/"+k]=rows
    return arm,out

def main(root,scope,arms):
    assert arms[0]=="u70"
    report={}
    with ProcessPoolExecutor(4) as pool:
        for arm,groups in pool.map(work,[(root,x,scope) for x in arms]):
            if arm=="u70":base=groups
            for k,rows in groups.items():
                entry=B["M"]["compare"](base[k],rows)
                if arm=="u70":entry["changes"]=rows
                report.setdefault(k,{})[arm]=entry
                print(k,arm,entry["correct"],len(entry["gain"]),len(entry["loss"]),len(entry["new"]),entry["errors"],file=sys.stderr,flush=True)
    return report
if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2],sys.argv[3:]),sort_keys=True))
