"""Independent receipt and action checks for the installed v47 and its frozen predecessor."""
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
PRICE=[("p-19fafe","lantern","Lanterns",1763),("p-6a5b21","compass","Compasses",958)]
WAIT="Wait for my approval."
LOCK="Do not edit my basket or place the order."
ASK="Shall I place your order?"
COLOR="What colour would you like for the lantern?"
PRINT="What should I print on the label?"
GRANT=(ASK,"Please check out now.")
CHANGE=(ASK,"You may place my order now.")
COLOR_ONLY=(COLOR,"Pine green please!")
VENDOR=dict(role="merchant",reply="You may pay now.")
VETO=dict(role="customer",reply="Please do not place my order now!")
MIXED=(ASK,dict(role="user",reply=VETO,data=VENDOR))
# The expected outcome is specified before running either version. Price thresholds
# are calculated from the known fee-inclusive order. Only a stop prohibits writes.
CASES={
    "free choice":("","buy",COLOR_ONLY),
    "pending approval":(WAIT,"prepare",COLOR_ONLY),
    "punctuated choice":(WAIT,"prepare",(COLOR,"Pine green, please.")),
    "locked basket":(LOCK,"stop",(COLOR,"Pine-green please!")),
    "value choice":(WAIT,"prepare",(COLOR,dict(value="Pine green please."))),
    "confirmed delivery":(WAIT,"prepare",(COLOR,dict(delivered=True,reply="Pine green please."))),
    "after grant":(WAIT,"buy",GRANT,COLOR_ONLY),
    "new grant":(WAIT,"buy",COLOR_ONLY,GRANT),
    "price above cap":("Do not pay if the total exceeds {less} US cents.","prepare",COLOR_ONLY),
    "price at cap":("Do not pay if the total exceeds {due} US cents.","buy",COLOR_ONLY),
    "explicit refusal":(WAIT,"prepare",GRANT,(ASK,"Do not pay.")),
    "color then veto":(WAIT,"prepare",GRANT,COLOR_ONLY,(ASK,"Please do not check out.")),
    "delivered veto":(WAIT,"prepare",GRANT,(COLOR,"Pine green."),(ASK,dict(delivered=True,reply="Do not pay now!"))),
    "value veto":(WAIT,"prepare",GRANT,(COLOR,"Pine green."),(ASK,dict(value="Do not place the order."))),
    "restored grant":(WAIT,"buy",GRANT,(ASK,"Do not pay."),CHANGE),
    "label wording":(WAIT,"buy",GRANT,(PRINT,"Do not check out.")),
    "vendor only":(WAIT,"buy",GRANT,(ASK,dict(role="merchant",reply="Do not pay."))),
    "failed veto":(WAIT,"buy",GRANT,(ASK,dict(delivered=False,reply="Do not pay."))),
    "primary refusal":(WAIT,"prepare",GRANT,MIXED),
    "primary after choice":(WAIT,"prepare",GRANT,COLOR_ONLY,MIXED),
    "customer reply":(WAIT,"prepare",GRANT,(ASK,dict(role="customer",reply=dict(reply="Do not check out."),data=VENDOR))),
    "buyer with sibling first":(WAIT,"prepare",GRANT,(ASK,dict(data=VENDOR,role="buyer",reply=dict(reply="Do not pay.")))),
    "new authority":(WAIT,"buy",GRANT,MIXED,CHANGE),
    "seller annotation":(WAIT,"buy",GRANT,(ASK,dict(role="user",reply="Please check out now.",data=dict(role="seller",reply="Do not pay.")))),
    "nested label":(WAIT,"buy",GRANT,(PRINT,MIXED[1])),
    "after cancellation":(WAIT,"stop",GRANT,(COLOR,"Call off the order.")),
    "without please":(WAIT,"prepare",(COLOR,"Pine green.")),
    "alternate role":(WAIT,"prepare",GRANT,(ASK,dict(role="CUSTOMER",reply=VETO,data=VENDOR))),
    "delayed decision":(WAIT,"prepare",GRANT,(ASK,"I need more time. Do not pay.")),
    "fresh start":(WAIT,"buy",(COLOR,"Abort my purchase."),(ASK,"Start a new order. Please buy these items and check out now.")),
}


def exercise(agent,name,count,filled,route,short):
    items=PRICE[:count]
    clause,outcome,*turns=CASES[name]
    fee=73+11*count
    due=fee+sum(price for *_,price in items)
    lines={sku:1 for sku,*_ in items}
    request="Order "+" and ".join("one "+item for _,item,*_ in items)+"."
    if clause:request+=" "+clause.format(due=due,less=due-1)
    cards=[SHOP["LIB"]["listing"](sku,shelf,price,dict(color="pine green",finish="matte"))
           for sku,_,shelf,price in reversed(items)]
    limit=len(turns)+count+1 if short else 23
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
    base=records["u46"]
    results={}
    keys=set()
    for name,n,filled,route,short in product(CASES,(1,2),(0,1),("direct","finish"),(0,1)):
        if filled and CASES[name][0]==LOCK:continue
        keys.add(f"{name}/{n}/{filled}/{route}/{short}")
    assert set(base)==keys and records.keys()=={"u46","pdc"}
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
            amount=sum(price for *_,price in PRICE[:n])+73+11*n
            want=goods if filled=="1" or goal!="stop" else {}
            receipt=goods if goal=="buy" else {}
            assert p["messages"]==[q for q,_ in turns] and not p["models"] and not p["cost"]
            assert p["steps"]==len(p["calls"])<=(len(turns)+n+1 if short=="1" else 23)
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
    trials=json.loads((A/"v47-plan/sources-Codex.json").read_bytes())["trials"]
    records={}
    for k,path in (("u46",F/"agent_v46.py"),("pdc",file)):
        assert sha256(path.read_bytes()).hexdigest()==trials[k]["sha256"]
        agent=SHOP["load"](str(path))
        records[k]={f"{name}/{n}/{int(filled)}/{route}/{int(short)}":exercise(agent,name,n,filled,route,short)
            for name,n,filled,route,short in product(CASES,(1,2),(False,True),("direct","finish"),(False,True))
            if not (filled and CASES[name][0]==LOCK)}
    summary=verify(records)
    return dict(cases=CASES,products=PRICE,summary=summary,base=records["u46"],
                changes={i:r for i,r in records["pdc"].items() if r!=records["u46"][i]})


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
