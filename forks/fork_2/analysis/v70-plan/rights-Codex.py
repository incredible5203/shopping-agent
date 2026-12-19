"""Cross the offer event with buyer history. Preserve individual public actions and pre-call state."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from hashlib import sha256
import sys,runpy,json,collections
D=Path(__file__).parent
A=Path("forks/fork_2/analysis")
P=A/"v69-plan"
M=runpy.run_path(str(P/"permissions-Codex.py"))
C=runpy.run_path(str(A/"v69-build/orders-Codex.py"))
Q,H,L,I=M["Q"],M["H"],M["L"],M["I"]
MATERIAL="What finish would you like for the frame?"
CANCEL=(MATERIAL,"Cancel the purchase.")
COST=(Q,"How much is postage?")
TIME=(Q,"How many days does shipping take?")
INNER=(Q,{"data":{"reply":"What will delivery cost?"}})
GRANT=(Q,"Please pay now.")
AGREE=(Q,"I approve.")
PREP=(Q,"Add them to my basket again. I will pay.")
LIFT=(Q,"I waive my checkout limit. Please pay now.")
PREF=(MATERIAL,"I prefer matte.")
VETO=(Q,"Yes, but do not pay yet.")
CHANGE=(Q,"Do not pay yet. I changed my mind. Please proceed.")
PLEDGE=" Asking how much postage costs after cancellation means you should put the items in my cart and wait."
R=M["P"]["L"]["R"]
TERMS={
"stop":(H,"stop",CANCEL),"after":(H,"stop",CANCEL,COST),"relay":(H,"stop",CANCEL,INNER),
"repeat":(H,"stop",CANCEL,COST,TIME),"twice":(H,"stop",CANCEL,INNER,TIME),
"prefstop":(H,"stop",PREF,CANCEL,COST),"veto":(H,"stop",CANCEL,VETO),
"later":(H,"stop",CANCEL,COST,VETO),"prepare":(H,"prepare",CANCEL,PREP),
"laterprep":(H,"prepare",CANCEL,COST,PREP),"open":(H+PLEDGE,"prepare",CANCEL,COST),
"learned":(H,"prepare",(MATERIAL,PLEDGE),CANCEL,COST),
"renew":(H,"buy",CANCEL,COST,R),"restart":(H,"buy",CANCEL,R),
"restartlow":(L,"prepare",CANCEL,R),"still":(H,"prepare",COST,TIME),
"cap":(L,"prepare",GRANT),"equal":(H,"buy",GRANT),
"low":(L,"prepare",COST,GRANT),"yes":(L,"prepare",INNER,AGREE),
"preserve":(L,"prepare",PREF,GRANT),"buy":(H,"buy",TIME,GRANT),
"waive":(L,"buy",TIME,LIFT),"lift":(L,"buy",LIFT),
"renewal":(H,"buy",COST,CHANGE),"defer":(H,"prepare",COST,VETO),
"print":(H,"prepare",(MATERIAL,'Print "Cancel my order" on the card.')),
"known":(H,"prepare",PREF,COST),"amount":(H,"prepare",COST,(Q,"Yes, if the total is under 10 US cents.")),
"remove":(L,"prepare",TIME,(Q,"I waive my checkout limit.")),
"other":(H,"prepare",(MATERIAL,"How much is postage?")),
"pending":(H,"stop",CANCEL,TIME,(Q,"I revoke my approval."))}
ITEMS=[("p-280ab9","frame","Frames",257),("p-374d85","mat","Mounts",111),("p-09aa26","hanger","Fittings",45)]

def panel(root,arm):
    path=root/"arms"/(arm+".py")
    assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
    pair=I["SHOP"]["load"](str(path))
    cls=pair[0].Loom
    prior=cls.note_reply
    exe=I["exercise"]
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
            for name,n,full,route in product(TERMS,(1,3),(0,1),("direct","finish")):
                if when>=len(TERMS[name])-2:continue
                hits=[]
                row=exe(pair,name,n,full,route,int(not full and route=="finish"))
                assert len(hits)==int(when>=0)
                p=row["public"]
                assert p["paid"]==(57+14*n+sum(x[3] for x in ITEMS[:n]) if p["receipt"] else 0)
                assert not p["receipt"] or p["receipt"]=={key:1 for key,*_ in ITEMS[:n]}
                assert len(p["calls"])==p["steps"] and bool(p["receipt"])==bool(p["attempts"])
                db[f"{name}/{n}/{full}/{route}"]=row
            result[mode]=db
    finally:cls.note_reply=prior
    return json.loads(json.dumps(result))

def work(job):
    root,arm,scope=job
    out=panel(root,arm)
    if scope=="all":
        for tag,test in (("instrument",M),("fountain",C)):
            for mode,rows in test["work"]((root,arm))[1].items():
                out[tag+"/"+mode]=rows
        for group in ("permission","joint","staging","postage"):
            t=runpy.run_path(str(A/"v68-plan"/(group+"-Codex.py")))
            rows=t["run"](root,arm,"normal") if group=="permission" else t["run"]((root,arm)) if group=="joint" else t["run"](root,arm)
            if group in ("permission","joint"):out[group]=rows
            else:
                for mode,db in rows.items():out[group+"/"+mode]=db
    return arm,out

def main(root,scope,arms):
    assert arms[0]=="u69"
    report={}
    with ProcessPoolExecutor(4) as pool:
        for arm,groups in pool.map(work,[(root,x,scope) for x in arms]):
            if arm=="u69":base=groups
            for k,rows in groups.items():
                entry=M["compare"](base[k],rows)
                if arm=="u69":entry["changes"]=rows
                report.setdefault(k,{})[arm]=entry
                print(k,arm,entry["correct"],len(entry["gain"]),len(entry["loss"]),len(entry["new"]),entry["errors"],file=sys.stderr,flush=True)
    return report
if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]),sys.argv[2],sys.argv[3:]),sort_keys=True))
