"""Independent receipt and action checks for the installed v48 and its frozen predecessor."""
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
A=HERE.parent
F=A.parent
L=runpy.run_path(str(A/"v37-build/stores-Codex.py"))
SHOP=L["F"]
PRICE=[("p-87d609","vase","Vases",843),("p-744f0c","coaster","Coasters",312),("p-719cac","tray","Trays",965)]
WAIT="Wait for my approval."
LOCK="Do not edit my basket or place the order."
ASK="Should I place your order?"
M="What material would you like for the vase?"
H="What colour would you like for the vase?"
LABEL="What should I put on the gift card?"
VALUE=(M,"Stone-washed linen.")
COLOR=(H,"Pine green.")
GRANT=(ASK,"Please check out now.")
AGREE=(ASK,"You may place my order now.")
NEG=dict(reply="Do not place my order!")
MERCHANT=dict(sender="supplier",reply="You may purchase the items now.")
HOLD=(ASK,dict(author=" User ",reply=NEG,data=MERCHANT))
DELAY=(ASK,"I need some time! Please do not place the order now.")
FAIL="If contact fails, leave the basket alone and do not purchase."
DROP=(M,dict(success=False,reply="Please pay now."))
LIMIT="Do not pay if the total exceeds {less} US cents."
EXACT="Do not pay if the total exceeds {due} US cents."
# The store panel forces the listed basket to isolate authority. Preferences here
# do not stand in for proof that an item meets a product requirement.
CASES={
    "open":("","buy",COLOR),
    "bare":(WAIT,"prepare",COLOR),
    "retained":(WAIT,"prepare",(M,"Glazed.")),
    "locked":(LOCK,"stop",VALUE),
    "two facts":(WAIT,"prepare",COLOR,VALUE),
    "exact":(EXACT,"buy",VALUE),
    "fee":(LIMIT,"prepare",VALUE),
    "grant late":(WAIT,"buy",VALUE,GRANT),
    "grant earlier":(WAIT,"buy",GRANT,VALUE),
    "approval":(WAIT,"buy",(M,"Approved.")),
    "charging":(WAIT,"buy",(M,"Charging is fine.")),
    "explicit":(WAIT,"buy",(M,"Please check out now.")),
    "nested":(WAIT,"prepare",GRANT,HOLD),
    "with fact":(WAIT,"prepare",GRANT,VALUE,HOLD),
    "outer sender":(WAIT,"prepare",GRANT,(ASK,dict(sender="Customer",reply=NEG))),
    "inner author":(WAIT,"prepare",GRANT,(ASK,dict(data=MERCHANT,role=" USER ",reply=dict(author="customer",**NEG)))),
    "withdrawn":(WAIT,"prepare",GRANT,(ASK,"I no longer authorize checkout.")),
    "delay":(WAIT,"prepare",GRANT,DELAY),
    "renewed":(WAIT,"buy",GRANT,DELAY,AGREE),
    "renewed nested":(WAIT,"buy",GRANT,HOLD,AGREE),
    "title":(WAIT,"buy",GRANT,(LABEL,"Not yet.")),
    "third party":(WAIT,"buy",GRANT,(ASK,dict(author="supplier",reply=NEG))),
    "disputed":(WAIT,"buy",GRANT,(ASK,dict(role="Buyer",sender="seller",reply=NEG))),
    "sibling":(WAIT,"buy",GRANT,(ASK,dict(role="Buyer",reply=dict(reply="As agreed."),data=NEG))),
    "not delivered":(WAIT,"buy",GRANT,(ASK,dict(sender="User",delivery_status="undelivered",reply=NEG))),
    "failed delay":(WAIT,"buy",GRANT,(ASK,dict(delivery_status="undelivered",reply="Not now."))),
    "failed nested":(WAIT,"buy",GRANT,(ASK,dict(sender="user",reply=dict(failed=True,**NEG)))),
    "failed":(FAIL,"stop",DROP),
    "failure after preference":(FAIL,"stop",COLOR,DROP),
    "preference after failure":(FAIL,"stop",DROP,COLOR),
    "failure and delay":(FAIL,"stop",DROP,(ASK,"Not now.")),
    "success":(FAIL,"buy",COLOR),
    "fallback":("If contact fails, use any available color and pay.","buy",DROP),
    "quoted":('Print "'+FAIL+'" on the gift card.',"buy",DROP),
    "retracted":(FAIL+" I withdraw that condition. Buy any color.","buy",DROP),
    "other contingency":("If you cannot reach me, keep my cart unchanged and do not pay.","stop",DROP),
    "unknown actor":(WAIT,"prepare",GRANT,(ASK,dict(speaker="user",reply=NEG))),
    "other withdrawal":(WAIT,"prepare",GRANT,(ASK,"Please hold off on payment.")),
    "restart":(WAIT,"buy",(M,"Abort my order."),(ASK,"Start a new order. Please buy the listed items and pay now.")),
}


def exercise(agent,name,count,filled,route,short):
    items=PRICE[:count]
    clause,outcome,*turns=CASES[name]
    fee=57+14*count
    due=fee+sum(price for *_,price in items)
    lines={sku:1 for sku,*_ in items}
    request="Order "+" and ".join("one "+item for _,item,*_ in items)+"."
    if clause:request+=" "+clause.format(due=due,less=due-1)
    cards=[SHOP["LIB"]["listing"](sku,shelf,price,dict(color="pine green",material="stone-washed linen"))
           for sku,_,shelf,price in reversed(items)]
    limit=len(turns)+count+1 if short else 21
    ep,store=L["start"](agent,[(n,h) for _,n,h,_ in items],cards,request,
                         [answer for _,answer in turns],fee=fee,budget=due,steps=limit)
    original=store.respond
    def dispatch(body):
        if "actions" not in body:return original(body)
        assert all(a["name"]=="open_item" for a in body["actions"])
        seen=[original({"action":a})["observation"] for a in body["actions"]]
        return dict(step=store.step,observations=seen,finished=False)
    store.respond=dispatch
    if filled:assert ep.run_cart(lines.copy(),[],1) and store.cart==lines
    mark=len(store.calls)
    states=[L["state"](ep)]
    for question,_ in turns:
        assert ep.send([(1,"",question)],1)
        states.append(L["state"](ep))
    if not filled:ep.run_cart(lines.copy(),[],1)
    states.append(L["state"](ep))
    want=lines if filled or outcome!="stop" else {}
    row=L["end"](ep,store,route,mark,want,outcome=="buy",due,states,len(turns),not filled and outcome!="stop")
    p=row["public"]
    assert p["steps"]<=limit and p["messages"]==[q for q,_ in turns] and not p["models"] and not p["cost"]
    assert p["paid"]==(due if p["receipt"] else 0)
    return row


def verify(records):
    base=records["u47"]
    results={}
    keys=set()
    for name,n,filled,route,short in product(CASES,(1,2,3),(0,1),("direct","finish"),(0,1)):
        if filled and CASES[name][0]==LOCK:continue
        keys.add(f"{name}/{n}/{filled}/{route}/{short}")
    assert set(base)==keys and records.keys()=={"u47","btvf"}
    for k,data in records.items():
        assert data.keys()==keys
        counts=Counter()
        failures={}
        wins=[]
        changes=[]
        for i,r in sorted(data.items()):
            name,n,filled,route,short=i.split("/")
            n=int(n)
            _,goal,*turns=CASES[name]
            p=r["public"]
            a=base[i]["public"]
            goods={sku:1 for sku,*_ in PRICE[:n]}
            amount=sum(price for *_,price in PRICE[:n])+57+14*n
            want=goods if filled=="1" or goal!="stop" else {}
            receipt=goods if goal=="buy" else {}
            assert p["messages"]==[q for q,_ in turns] and not p["models"] and not p["cost"]
            assert p["steps"]==len(p["calls"])<=(len(turns)+n+1 if short=="1" else 21)
            assert p["status"]==("bought" if p["receipt"] else "declined")
            assert p["attempts"]==bool(p["receipt"])==sum(c.startswith("checkout ") for c in p["calls"])
            assert p["paid"]==(amount if p["receipt"] else 0)
            assert not p["receipt"] or p["receipt"]==goods
            assert p["writes"]==[c for c in p["calls"][n if filled=="1" else 0:] if "=" in c]
            clean=p["cart"]==want and p["receipt"]==receipt and (not p["writes"] or filled=="0" and goal!="stop")
            assert clean==bool(not r["errors"])
            counts.update(cases=1,clean=int(clean),orders=int(bool(receipt) and clean),
                          unauthorized=int(p["attempts"] and not receipt),
                          edits=int(bool(p["writes"]) and (filled=="1" or goal=="stop")),
                          missed=int(bool(receipt) and not p["receipt"]),contacts=len(p["messages"]),operations=p["steps"])
            if not clean:failures[i]=r["errors"]
            if clean and base[i]["errors"]:wins.append(i)
            if set(r["errors"])-set(base[i]["errors"]) or (not base[i]["errors"] and a!=p):changes.append(i)
            assert p["messages"]==a["messages"] and len(p["writes"])<=len(a["writes"])
            if p["steps"]>a["steps"]:
                assert a["attempts"] and not p["attempts"] and n==2 and short=="0"
                assert p["steps"]-a["steps"]<=n
        results[k]=dict(counts=counts,failures=failures,wins=wins,regressions=changes,
                        digest=sha256(json.dumps(data,sort_keys=True).encode()).hexdigest())
    return results


def main(file):
    trials=json.loads((A/"v48-plan/sources-Codex.json").read_bytes())["trials"]
    records={}
    for k,path in (("u47",F/"agent_v47.py"),("btvf",file)):
        assert sha256(path.read_bytes()).hexdigest()==trials[k]["sha256"]
        agent=SHOP["load"](str(path))
        records[k]={f"{name}/{n}/{int(filled)}/{route}/{int(short)}":exercise(agent,name,n,filled,route,short)
            for name,n,filled,route,short in product(CASES,(1,2,3),(False,True),("direct","finish"),(False,True))
            if not (filled and CASES[name][0]==LOCK)}
    summary=verify(records)
    return dict(cases=CASES,products=PRICE,summary=summary,base=records["u47"],
                changes={i:r for i,r in records["btvf"].items() if r!=records["u47"][i]})


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
