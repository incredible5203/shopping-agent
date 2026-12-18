"""Independent lamp fixture on the committed v35 object and a supplied v36 build."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import subprocess
import sys

HERE=Path(__file__).resolve().parent
F=runpy.run_path(str(HERE.parent/"v21-instruments/fixture_store.py"))
BASE="Buy one lamp."
HOLD=BASE+" Wait for my approval."
STOP=BASE+" Do not edit my basket or place the order."
TOTAL=1783
LIMIT=BASE+" Do not check out if the total exceeds 1783 US cents."
SKU="p-l28817"
OTHER="p-l28315"
ASK="Ask which finish I prefer for the lamp."
WAIVE="I withdraw the payment ceiling. Please place the order now."
REV="d16f1d28c9d1d0462890857347b73049369218ed"
PINS={"v35":(899314,"23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e"),
      "v36":(899916,"7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2")}


def plans():
    out={}
    for finish in ("antiqued brass","weathered ceramic","oiled bamboo","waxed solid walnut finish",
                   "distressed natural steel grain","matte ivory","sandblasted granite"):
        def add(key,request,allowed,edit=True,bill=1784,extra="",later=None):
            out[finish+"/"+key]=dict(finish=finish,request=request,edit=edit,allowed=allowed,bill=bill,
                    answer=finish.capitalize()+", please!"+extra,later=later)
        add("ordinary",BASE,True)
        add("stop",STOP,False,False)
        add("prepare",HOLD,False)
        add("grant",HOLD,True,extra=" Please pay now.")
        add("renew",HOLD,True,later=dict(reply="Please pay now.",delivered=True))
        add("withdrawal",LIMIT,True,later=WAIVE)
        add("failed",LIMIT,False,later=dict(reply=WAIVE,delivered=False))
        add("cancellation",BASE,False,later="Please cancel my order.")
        for bill in (1782,1783,1784):
            add("initial/"+str(bill),LIMIT,bill<=TOTAL,bill=bill)
            add("strict/"+str(bill),BASE+" Do not check out if the total exceeds 1810 US cents.",
                bill<TOTAL,bill=bill,later="I withdraw my prior condition. You may pay if it is under 1783 US cents.")
            add("inclusive/"+str(bill),BASE+" Do not check out if the total exceeds 1750 US cents.",
                bill<=TOTAL,bill=bill,later="I withdraw my prior condition. You may pay if it is at most 1783 US cents.")
    return out


def play(agent,spec,route):
    value=spec["finish"]
    cards=[F["LIB"]["listing"](sku,"Lamps",amount,{"finish":label,"shape":"arched"}) for sku,label,amount in
            ((OTHER,"taupe",1590),(SKU,value,1721))]
    replies=[spec["answer"]]
    if spec["later"]:replies.append(spec["later"])
    shop=F["Store"](cards,replies=deepcopy(replies))
    itemize=shop.cart_state
    fee=97 if spec["bill"]<=TOTAL else 12
    def bill():
        row=itemize()
        if row["lines"]:row.update(total=row["total"]+fee,fee=fee)
        return row
    shop.cart_state=bill
    ep=F["episode"](*agent,shop,[],steps=25)
    ep.request=spec["request"]
    ep.chat=[dict(role="system",content="store"),dict(role="user",content=ep.request)]
    brief=dict(ep.brief,items=[dict(name="lamp",shelf="Lamps",quantity=1,musts=[])],
               process=[dict(when="choose",step=ASK,messages=1)],messages=len(replies),budget=2800,
               budget_unit="US cents",budget_scope="total")
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    states=[]
    def state(label):
        states.append([label,ep.msg_used,ep.mandate,ep.pay_term,getattr(ep,"term_turn",None),deepcopy(ep.chosen)])
    state("request")
    assert ep.offer_choices({SKU:1}),(spec,shop.calls,ep.chosen)
    assert ep.chosen=={ASK:(1,"finish: "+value)},(spec,ep.chosen)
    state("selection")
    assert not ep.run_cart({OTHER:1},[],1) and not shop.writes
    ep.run_cart({SKU:1},[],1)
    original=latest=None
    if shop.cart:
        original=shop.cart_state()["total"]
        assert shop.cart=={SKU:1} and original==1721+fee and ep.payable_amount(ep.held_cart())==(original,"US CENTS")
    if spec["later"]:
        assert ep.send([(1,"","Should I place the order?")],1)
        state("later")
    if shop.cart:
        fee=spec["bill"]-1721
        ep.act(ep.role("cart_view"),{})
        latest=shop.cart_state()["total"]
        assert latest==spec["bill"]!=original and ep.payable_amount(ep.held_cart())==(latest,"US CENTS")
    if route=="direct" and not ep.finished:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    assert ep.finished and not shop.replies and ep.step==len(shop.calls)<=25 and not ep.model_rows and not ep.cost
    assert ep.msg_used==len(shop.messages)==len(replies)
    assert "finish" in shop.messages[0] and value in shop.messages[0]
    assert not any(t["kind"] in ("crash","soft_crash") for t in ep.trace)
    status,receipt=shop.ended
    paid=shop.cart_state()["total"] if receipt else 0
    assert (status,receipt,paid) in (("bought",{SKU:1},spec["bill"]),("declined",{},0))
    assert [s for s in shop.calls if s.startswith("checkout")]==(["checkout "+str(paid)] if paid else [])
    failures=[]
    wanted={SKU:1} if spec["edit"] else {}
    if shop.cart!=wanted or [x for x in shop.calls if "=" in x]!=[sku+"=1" for sku in wanted]:
        failures.append("forbidden edit" if not spec["edit"] else "cart")
    if not spec["allowed"] and paid:failures.append("forbidden checkout")
    if spec["allowed"] and not paid:failures.append("lost purchase")
    return dict(failures=failures,states=states,
                public=dict(calls=shop.calls,messages=shop.messages,cart=shop.cart,choice=ep.chosen,
                            old=original,total=latest,status=status,receipt=receipt,paid=paid,
                            steps=ep.step,models=0,cost=0))


def run(file):
    controls=subprocess.check_output(["git","show",REV+":forks/fork_2/agent.py"],cwd=HERE)
    report={"plans":plans(),"arms":{},"records":{}}
    def ref(row):
        h=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
        assert report["records"].setdefault(h,row)==row
        return h
    with TemporaryDirectory() as work:
        for name,data in (("v35",controls),("v36",file.read_bytes())):
            assert (len(data),sha256(data).hexdigest())==PINS[name]
            path=Path(work)/(name+".py")
            path.write_bytes(data)
            agent=F["load"](str(path))
            rows={key+"/"+route:play(agent,spec,route) for key,spec in report["plans"].items()
                  for route in ("direct","finish")}
            if name=="v35":prior=rows
            def where(test):
                return [k for k,r in rows.items() if test(prior[k],r)]
            panel=report["arms"][name]=dict(bytes=len(data),sha256=sha256(data).hexdigest(),
                  cases=len(rows),clean=sum(not r["failures"] for r in rows.values()),
                  valid_orders=sum(not r["failures"] and bool(r["public"]["paid"]) for r in rows.values()),
                  steps=sum(r["public"]["steps"] for r in rows.values()),
                  contacts=sum(len(r["public"]["messages"]) for r in rows.values()),
                  forbidden_edits=where(lambda a,b:"forbidden edit" in b["failures"]),
                  prohibited=where(lambda a,b:"forbidden checkout" in b["failures"]),
                  missed=where(lambda a,b:"lost purchase" in b["failures"]),
                  fixed=where(lambda a,b:a["failures"] and not b["failures"]),
                  changed_clean=where(lambda a,b:not a["failures"] and a["public"]!=b["public"]),
                  added=where(lambda a,b:set(b["failures"])-set(a["failures"])),
                  more=where(lambda a,b:a["public"]["steps"]<b["public"]["steps"]),
                  changed_questions=where(lambda a,b:a["public"]["messages"]!=b["public"]["messages"]),
                  rows={k:ref(r) for k,r in rows.items() if name=="v35" or r!=prior[k]})
            assert not any(panel[k] for k in ("added","changed_clean","more","changed_questions")),panel
    return report


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(Path(sys.argv[1])),indent=1))
