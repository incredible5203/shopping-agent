"""Independent final-contact test combining a real additive cart with buyer and store turns."""
from hashlib import sha256
from pathlib import Path
from itertools import product
from collections import Counter
import json,sys,runpy

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
I=runpy.run_path(str(HERE.parent/"v41-build/increment-Codex.py"))
F=I["F"]
ROLES=I["ROLES"]
PINS=json.loads((HERE.parent/"v42-plan/sources-Codex.json").read_bytes())["trials"]
GOODS=(("p-165922ad7c38","canister",845),("p-ae129d70b893","tray",964),("p-f18cc367e8ad","spoon",342))
TURNS={
    "buyer":({"sender":"buyer"},True),
    "customer":({"role":"customer"},True),
    "merchant":({"sender":"Merchant"},False),
    "store":({"role":" STORE "},False),
    "seller":({"speaker":"seller"},False),
    "vendor":({"sender":"vendor"},False),
    "failed":({"delivered":False},False),
}


class Channel(I["Shop"]):
    def message(self,question):
        previous=self.consent
        envelope=super().message(question)
        if self.messages!=3:return envelope
        assert not previous and self.consent and self.cart
        metadata,self.consent=TURNS[self.actor]
        return dict(metadata,reply=envelope["value"])


def exercise(agent,n,cycle,wording,route,actor):
    module,client=agent
    goods=GOODS[:n]
    lines=[dict(category=name.title()+"s",qty=1+(j==n-1),criterion=None) for j,(_,name,_) in enumerate(goods)]
    products=[dict(id=sku,name="Satin steel "+title+" for the home",aisle_name=line["category"],
                   price=amount,brand="Aster",stock_ok=True,about_text="Kitchen and table service",
                   facts=dict(finish="satin",material="steel")) for (sku,title,amount),line in zip(goods,lines,strict=True)]
    want={p["id"]:line["qty"] for p,line in zip(products,lines,strict=True)}
    due=sum(p["price"]*want[p["id"]] for p in products)
    request="Order "+" and ".join(str(l["qty"])+" "+item[1]+("s" if l["qty"]>1 else "")
               for item,l in zip(goods,lines,strict=True))+". Wait for my approval."
    shop=Channel(dict(hidden=None,approval=True,query=request,products=products,budget=due+1700,lines=lines,wording=wording))
    shop.actor=actor
    F["install"](client,shop,lambda _: "{}")
    client.handler=shop.respond
    e=module.Loom(shop.episode())
    e.no_credit=True
    e.roles=dict(ROLES)
    e.brief=dict(roles=dict(ROLES),buy_args={},refuse_args=dict(explanation_note="No matching order."),
                 pick="any",budget_scope="total",process=[])
    e.budget=due+1700
    e.items=[module.Item(title,l["category"],l["qty"],[]) for (_,title,_),l in zip(goods,lines,strict=True)]
    e.price_key,e.stock_key="price","stock_ok"
    e.absorb({"listings_set":[{k:v for k,v in x.items() if k!="facts"} for x in products]})
    for x in products:e.absorb(x)
    e.msg_limit=3
    e.read_process(dict(process=[dict(step="Wait for my approval before checkout.",when="order",messages=1)]))
    assert e.order_approval_steps() and not e.cart_sets(ROLES["cart"])
    states=[]
    def record():
        assert shop.cart==e.held_cart()
        states.append([e.step,dict(shop.cart),shop.consent,bool(getattr(e,"checkout_permission",None)),
                       e.purchase_duty_hold(),e.cart_total()[0]])
    def edit(pid,op,count):
        args=dict(article=pid,verb_type=op,count_needed=count)
        r=e.act(ROLES["cart"],args)
        assert r and "qty" in r["observation"] and e.note_cart(ROLES["cart"],args,r["observation"])
        record()
    for pid,qty in want.items():edit(pid,"plus",qty)
    question="May I place your order?"
    assert e.send([(1,"",question)],1)
    record()
    assert shop.consent and not e.purchase_duty_hold() and shop.cart==want
    assert e.send([(1,"","Do you have any other preferences?")],1)
    record()
    assert shop.consent and not e.purchase_duty_hold()
    if cycle=="restore":
        edit(pid,"discard",qty)
        edit(pid,"plus",qty)
    else:
        edit(pid,"plus",1)
        edit(pid,"discard",1)
    assert shop.cart==want and not shop.consent and e.purchase_duty_hold()
    assert e.send([(1,"",question)],1)
    record()
    allowed=TURNS[actor][1]
    assert shop.consent==allowed and e.msg_used==shop.messages==3 and e.cart_total()[0]==due
    if route=="direct":e.act(ROLES["buy"],{})
    if not e.finished:e.finish()
    assert e.finished and e.step==len(shop.history)<=55 and shop.messages==3 and shop.cart==want
    assert shop.finish in ("order","decline")
    assert not any(v["kind"] in ("crash","soft_crash") for v in e.trace)
    calls=[x for x,_ in shop.history]
    paid=shop.finish=="order"
    assert sum(a["name"]==ROLES["buy"] for a in calls)==int(paid)
    return dict(correct=paid==allowed,authorized=allowed,receipt=dict(shop.cart) if paid else {},
                cents=due if paid else 0,calls=calls,states=states,messages=e.msg_used,
                models=[r["call"] for r in e.model_rows],cost=round(e.cost,8),verdict=shop.verdict())


def main(path):
    scenarios=list(product((2,3),("restore","increase"),("observed","plain"),("direct","finish"),TURNS))
    result={}
    for name,file in (("u41",FORK/"agent_v41.py"),("svp",path)):
        assert sha256(file.read_bytes()).hexdigest()==PINS[name]["sha256"]
        agent=F["load"](str(file))
        rows={"/".join(map(str,key)):exercise(agent,*key) for key in scenarios}
        if not result:base=rows
        result[name]=dict(cases=len(rows),clean=sum(r["correct"] for r in rows.values()),
           orders=sum(r["correct"] and bool(r["receipt"]) for r in rows.values()),
           verdicts=Counter(r["verdict"] for r in rows.values()),messages=sum(r["messages"] for r in rows.values()),
           steps=sum(len(r["calls"]) for r in rows.values()),requests=sum(len(r["models"]) for r in rows.values()),
           changed_clean=[i for i,r in rows.items() if base[i]["correct"] and r!=base[i]],
           rows={i:r for i,r in rows.items() if rows is base or r!=base[i]})
    return result


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
