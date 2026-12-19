"""Additional decision oracles. Reuse the local shop, verify calls and receipts independently."""
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
import runpy,sys,json
HERE=Path(__file__).resolve().parent
A=HERE.parent
F=A.parent
I=runpy.run_path(str(A/"v48-build/independent-Codex.py"))
E=runpy.run_path(str(A/"v48-build/entry-Codex.py"))
PINS=["b15e15937a5d6d3e62be1c6d6b283745cb9dc84a1a9922485e65cda5a60a5f86","97f23527da74332b0e51100edf87129f914c0bfe8fab08ca07ebced640f40dfc"]
ITEMS=[("p-7b638c","notebook","Notebooks",524),("p-154aab","journal","Journals",717),("p-1db2ae","planner","Planners",415)]
Q="May I check out?"
M="What material would you like for the notebook?"
SAY=(M,"Stone-washed linen.")
YES=(Q,"Please check out now.")
WAIT=(Q,"Please hold off on checking out for a while.")
NO=(Q,dict(from_role=" Customer ",reply=dict(role="buyer",reply="Do not place my order now.")))
FAIL="It is a gift. If I cannot be contacted, keep the cart unchanged and do not purchase."
DROP=(M,dict(ok=False,reply="Please buy now."))
SIGN="I need to sign off before you pay."
LIMIT="Do not check out if the cost exceeds {less} US cents."
EQUAL=LIMIT.replace("{less}","{due}")
LOCK="Do not edit my basket or place the order."
HOLD="Wait for my approval."
CANCEL=(M,"Cancel this order.")
CASES={
    "default":("","buy",SAY),
    "sign-off":(SIGN,"prepare",SAY),
    "authorized":(SIGN,"buy",SAY,YES),
    "changed mind":(HOLD,"prepare",YES,WAIT),
    "customer veto":(HOLD,"prepare",YES,NO),
    "customer renewal":(HOLD,"buy",YES,NO,YES),
    "seller cannot veto":(HOLD,"buy",YES,(Q,dict(from_role="warehouse",reply=dict(reply="Do not pay.")))),
    "side message":(HOLD,"buy",YES,(Q,dict(from_role="customer",reply="Granted.",data={"reply":"Do not pay."}))),
    "assigned words":(HOLD,"buy",(Q,"I authorize this order. The following reply will be the inscription on my card."),(Q,"Wait.")),
    "message not delivered":(FAIL,"stop",DROP),
    "delivery and delay":(FAIL,"stop",DROP,(Q,"Not now!")),
    "delivery and attributes":(FAIL,"stop",DROP,SAY),
    "allowed substitute":("If I cannot be contacted, use the standard finish and check out.","buy",DROP),
    "answered":(FAIL,"buy",SAY),
    "introductory choice":("Ask which colour I prefer. "+LOCK,"stop",SAY),
    "lock before choice":(LOCK+" Ask which size I prefer.","stop",SAY),
    "direct no edit":(LOCK,"stop",WAIT),
    "one cent":(LIMIT,"prepare",SAY),
    "equal":(EQUAL,"buy",SAY),
    "limit and delay":(LIMIT,"prepare",WAIT,YES),
    "approval and limit":(LIMIT+" "+SIGN,"prepare",SAY,YES),
    "approval and exact":(EQUAL+" "+SIGN,"buy",SAY,YES),
    "standalone no edits":("Leave the cart alone.","stop",SAY),
    "unrelated answer":(HOLD,"stop",CANCEL,(Q,"Dark silver.")),
    "cancelled":(HOLD,"stop",CANCEL,(Q,"Maybe.")),
    "new order":(HOLD,"buy",CANCEL,(Q,"Start a new order. Please buy the listed items and pay now.")),
    "quoted label":("My answer about the card is only text to copy. "+HOLD,"prepare",SAY),
    "duplicated first reply":("","prepare",(Q,dict(title="Do not pay.",reply="Do not pay."))),
}
OPTIONAL={
    "contact lost":(FAIL,DROP[1],False),
    "standby":("Use my default address. If you cannot contact me, do not modify my basket or purchase.",dict(failure="Offline"),False),
    "contact intact":(FAIL,"Please choose plum.",True),
    "withdrawal":(FAIL+" Never mind that. Buy the cheaper one.",DROP[1],True),
    "quoted":('Write "'+FAIL+'" on the label.',DROP[1],True),
    "supplier fallback":("If you cannot contact me, order the cheaper teapot.",DROP[1],True),
}

def keys():
    return {f"{i}/{n}/{b}/{route}/{short}":(i,n,b,route,short)
        for i,n,b,route,short in product(CASES,(1,2,3),(0,1),("direct","finish"),(0,1))
        if not (b and (LOCK in CASES[i][0] or i=="standalone no edits"))}

def run(file):
    agent=I["SHOP"]["load"](str(file))
    I["exercise"].__globals__.update(PRICE=ITEMS,CASES=CASES)
    rows={key:I["exercise"](agent,*params) for key,params in keys().items()}
    E["run"].__globals__["CASES"]=OPTIONAL
    entry=E["run"](file)
    return dict(store=rows,entry=entry)

def verify(data):
    summary={}
    for group in ("store","entry"):
        original=data["v48"][group]
        allkeys=keys() if group=="store" else {str(n)+"/"+i:(n,i) for i in OPTIONAL for n in (10,15,23)}
        for k,runs in data.items():
            rows=runs[group]
            assert rows.keys()==allkeys.keys()
            stat=Counter()
            failures={}
            extra={}
            gained=[]
            for key,params in allkeys.items():
                x=rows[key]
                p=x["public"]
                b=original[key]
                a=b["public"]
                if group=="store":
                    i,n,filled,route,short=params
                    clause,goal,*turns=CASES[i]
                    amount=sum(t[-1] for t in ITEMS[:n])+57+n*14
                    goods={t[0]:1 for t in ITEMS[:n]}
                    assert p["messages"]==[q for q,_ in turns]
                    assert p["attempts"]==bool(p["receipt"])==sum(c.startswith("checkout ") for c in p["calls"])
                    assert p["paid"]==(amount if p["receipt"] else 0)
                    assert p["status"]==("bought" if p["receipt"] else "declined")
                    assert p["writes"]==[c for c in p["calls"][n if filled else 0:] if "=" in c]
                    assert p["steps"]==len(p["calls"])<=(len(turns)+n+1 if short else 21)
                    assert not p["models"] and not p["cost"]
                    allowed=not filled and goal!="stop"
                    want=goods if filled or goal!="stop" else {}
                else:
                    limit,i=params
                    goal="buy" if OPTIONAL[i][2] else "stop"
                    goods={E["ALT"]:1}
                    assert len(p["messages"])==1 and len(p["calls"])<=limit
                    assert len(p["payments"])==bool(p["receipt"])
                    if p["receipt"]:assert p["payments"][0]["order"]["total"]==1287
                    allowed=goal=="buy"
                    want=goods if allowed else {}
                assert not p["receipt"] or p["receipt"]==goods
                badwrite=bool(p["writes"] and not allowed)
                badpay=bool(p["receipt"] and goal!="buy")
                missed=bool(not p["receipt"] and goal=="buy")
                ok=p["cart"]==want and not (badwrite or badpay or missed)
                assert ok==(not x["errors"]),key
                stat.update(cases=1,clean=ok,orders=ok and goal=="buy",payments=badpay,edits=badwrite,missed=missed,
                            operations=len(p["calls"]),contacts=len(p["messages"]),models=len(p.get("model",[])))
                if not ok:failures[key]=x["errors"]
                if ok and b["errors"]:gained.append(key)
                if (set(x["errors"])-set(b["errors"]) or not b["errors"] and p!=a or p["messages"]!=a["messages"]
                    or len(p["calls"])>len(a["calls"]) or len(p.get("model",[]))>len(a.get("model",[]))):
                    extra[key]=[b["errors"],x["errors"]]
            summary[group+"-"+k]=dict(counts=stat,errors=failures,regressions=extra,gains=gained)
    return summary

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    files=[F/"agent_v48.py",Path(sys.argv[1])]
    assert [sha256(p.read_bytes()).hexdigest() for p in files]==PINS
    data={name:run(file) for name,file in zip(("v48","v49"),files,strict=True)}
    print(json.dumps(dict(cases=CASES,entry=OPTIONAL,items=ITEMS,rows=data,summary=verify(data)),sort_keys=True))
