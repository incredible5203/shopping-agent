"""Simulate fountain orders with a fixed proposal and two price-event timings."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from hashlib import sha256
import sys,runpy,json
D=Path(__file__).parent
P=runpy.run_path("forks/fork_2/analysis/v68-plan/postage-Codex.py")
compare=runpy.run_path("forks/fork_2/analysis/v69-plan/panels-Codex.py")["compare"]
H,L,Q,I=P["H"],P["L"]["LOW"],P["Q"],P["I"]
M="What material would you like for the pump?"
C=(M,"Cancel the order!")
ASK=(Q,"How many days does postage take")
WHEN=(Q,"What will shipping cost?")
COST=(Q,"How much is delivery")
INNER=(Q,{"reply":{"reply":WHEN[1]}})
GO=(Q,"You may pay now.")
AGREE=(Q,"I approve.")
EDIT=(Q,"Please add them again. I will pay.")
LIFT=(Q,"I waive my checkout limit. Please pay now.")
SIGNAL=" My question about postage time means I authorize you to pay for this order."
STAGE=" After cancelling, what will shipping cost means add the goods back to my cart and let me pay."
ITEMS=[("p-528cdc","pump","Pumps",438),("p-7723fc","hose","Tubing",118),("p-83a045","coupler","Joints",52)]
TERMS={
"first":(H,"prepare",ASK),"cost":(L,"prepare",COST),"nested":(H,"prepare",INNER),
"cancel":(H,"stop",C,INNER),"days":(H,"stop",C,ASK),"prior":(H,"prepare",(M,"I prefer brass."),ASK),
"agreed":(H+STAGE,"prepare",C,WHEN),"signal":(H+SIGNAL,"buy",ASK),
"permission":(H,"buy",COST,GO),"cap":(L,"prepare",ASK,GO),"lift":(L,"buy",ASK,LIFT),
"renew":(H,"buy",INNER,AGREE),"below":(L,"prepare",INNER,AGREE),
"restart":(H,"buy",C,INNER,P["L"]["R"]),"prepare":(H,"prepare",C,INNER,EDIT),
"amend":(H,"buy",(Q,"How much is delivery? You may pay now.")),
"repeat":(H,"prepare",ASK,COST),"third":(H,"stop",C,ASK,WHEN),
"hold":(H,"stop",C,INNER,(Q,"Do not pay yet.")),
"earlier":(H,"stop",(M,"I prefer brass."),C,ASK),
"lowonly":(L,"prepare",GO),"normal":(H,"buy",GO),
"waive":(L,"buy",LIFT),"printed":(H,"prepare",(Q,'Print "May I pay?" on the box.'))}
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
    root=Path(sys.argv[1])
    arms=sys.argv[2:] or ["u68","ht","c","htc","wide","htcbyn"]
    out={}
    with ProcessPoolExecutor(3) as pool:
        for arm,groups in pool.map(work,[(root,x) for x in arms]):
            if arm==arms[0]:base=groups
            for k,rows in groups.items():
                m=compare(base[k],rows)
                if arm==arms[0]:m["changes"]=rows
                out.setdefault(k,{})[arm]=m
                print(k,arm,m["correct"],len(m["gain"]),len(m["loss"]),len(m["new"]),m["errors"],file=sys.stderr,flush=True)
    print(json.dumps(out,sort_keys=True))
