"""Use a fixed musical order to isolate the write, payment and cost conditions."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from hashlib import sha256
import sys,runpy,json
D=Path(__file__).parent
P=runpy.run_path("forks/fork_2/analysis/v68-plan/postage-Codex.py")
compare=runpy.run_path(str(D/"panels-Codex.py"))["compare"]
H,L,Q,I=P["H"],P["L"]["LOW"],P["Q"],P["I"]
M="What material would you like for the mouthpiece?"
C=(M,"Cancel my purchase.")
ASK=(Q,"How many days does delivery take?")
WHEN=(Q,"How long is postage?")
COST=(Q,"How much is shipping?")
INNER=(Q,{"reply":{"reply":WHEN[1]}})
GO=(Q,"You may pay now.")
AGREE=(Q,"I approve.")
EDIT=(Q,"Please add them again. I will pay.")
LIFT=(Q,"I waive my checkout limit. Please pay now.")
SIGNAL=" My question about shipping time means I authorize you to pay for this order."
STAGE=" After cancelling, how long is postage means add the goods back to my cart and let me pay."
ITEMS=[("p-890a7f","mouthpiece","Winds",324),("p-bb7e11","ligature","Accessories",102),("p-9c18a2","case","Cases",85)]
TERMS={
"first":(H,"prepare",ASK),"low":(L,"prepare",COST),"nested":(H,"prepare",INNER),
"cancel":(H,"stop",C,INNER),"unmarked":(H,"stop",C,(Q,"What will delivery cost")),
"material":(H,"prepare",(M,ASK[1])),"known":(H,"prepare",(M,"I prefer red."),COST),
"permission":(H,"buy",COST,GO),"cap":(L,"prepare",ASK,GO),"lift":(L,"buy",ASK,LIFT),
"renew":(H,"buy",INNER,AGREE),"below":(L,"prepare",INNER,AGREE),
"signal":(H+SIGNAL,"buy",ASK),"learned":(H,"buy",(M,SIGNAL),ASK),
"agreed":(H+STAGE,"prepare",C,WHEN),"previous":(H,"prepare",(M,STAGE),C,WHEN),
"restart":(H,"buy",C,INNER,P["L"]["R"]),"prepare":(H,"prepare",C,INNER,EDIT),
"additional":(H,"prepare",C,(Q,"How long is postage? Put them back. I will pay.")),
"amend":(H,"buy",(Q,"How long is postage? Please pay now.")),
"norelease":(L,"prepare",ASK,(Q,"I waive my checkout limit.")),
"condition":(H,"prepare",ASK,(Q,"Yes, if the total is under 10 US cents.")),
"repeat":(H,"prepare",ASK,COST),"third":(H,"stop",C,ASK,WHEN),
"cancelgrant":(H,"stop",C,INNER,(Q,"Yes. Don't pay yet.")),
"order":(H,"buy",GO),"stated":(L,"prepare",GO),"waive":(L,"buy",LIFT),
"early":(H,"prepare",COST,(Q,"Do not pay.")), "same":(H,"prepare",WHEN,(Q,"Nothing has changed.")),
"fee":(L,"prepare",(Q,"What does shipping cost?"),GO),"printed":(H,"prepare",(Q,'Print "How long is postage?" on the tag.'))}
def work(job):
    root,arm=job
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=I["SHOP"]["load"](str(path))
    cls=pair[0].Loom
    prior=cls.note_reply
    exe=I["exercise"]
    exe.__globals__.update(CASES=TERMS,PRICE=ITEMS)
    def enter(ep,*args,**kw):
        if event and not added and ep.msg_used==0:
            assert not ep.order_events
            ep.order_events["price",1]=ep.step
            added.append(True)
        return prior(ep,*args,**kw)
    result={}
    cls.note_reply=enter
    try:
        for event in (0,1):
            db={}
            for name,n,full,route in product(TERMS,(1,3),(0,1),("direct","finish")):
                k=f"{name}/{n}/{full}/{route}"
                added=[]
                row=exe(pair,name,n,full,route,int(not full and route=="finish"))
                assert len(added)==event
                p=row["public"]
                goods={key:1 for key,*_ in ITEMS[:n]}
                total=57+14*n+sum(x[3] for x in ITEMS[:n])
                assert p["paid"]==(total if p["receipt"] else 0)
                assert not p["receipt"] or p["receipt"]==goods
                assert len(p["calls"])==p["steps"] and bool(p["receipt"])==bool(p["attempts"])
                db[k]=row
            result["event" if event else "plain"]=db
    finally:cls.note_reply=prior
    return arm,json.loads(json.dumps(result))

if __name__=="__main__":
    root,target=Path(sys.argv[1]),sys.argv[2]
    arms=["u68","h","t","ht","c","htc","wide",target]
    if target=="htcbyn":arms=["u68",target]
    out={}
    with ProcessPoolExecutor(3) as pool:
        for arm,groups in pool.map(work,[(root,x) for x in arms]):
            if arm=="u68":base=groups
            for k,rows in groups.items():
                m=compare(base[k],rows)
                if arm=="u68":m["changes"]=rows
                out.setdefault(k,{})[arm]=m
                print(k,arm,m["correct"],len(m["gain"]),len(m["loss"]),len(m["new"]),m["errors"],file=sys.stderr,flush=True)
    print(json.dumps(out,sort_keys=True))
