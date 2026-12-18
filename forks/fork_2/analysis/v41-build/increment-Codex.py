"""Exercise actual plus/discard semantics with a real simulated store and explicit order duties."""
from hashlib import sha256
from pathlib import Path
from itertools import product
from collections import Counter
import json,sys,runpy

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
sys.path.insert(0,str(FORK.parents[1]/"notes/race52-57-simulation-Codex"))
from shop import Shop
F=runpy.run_path(str(HERE.parent/"v21-instruments/fixture_store.py"))
PINS=json.loads((HERE.parent/"v41-plan/sources-Codex.json").read_bytes())["trials"]
GOODS=(("p-1052cf8a129a","ladle",732),("p-79e85f8d1c46","decanter",1216),("p-052481f4cb9d","pitcher",853))
ROLES=dict(search="find_goods",open="detail_product",offer=None,compare="contrast_products",cart="put_quantity",
           cart_view="trolley_contents",buy="submit_purchase",refuse="decline",ask="contact_customer")


def exercise(agent,count,qty,wording,route,mode):
    module,client=agent
    goods=GOODS[:count]
    items=[(title,title.title()+"s",qty if index==count-1 else 1,[]) for index,(_,title,_) in enumerate(goods)]
    lines=[dict(category=k,qty=n,criterion=None) for _,k,n,_ in items]
    products=[dict(id=sku,name="Brushed steel "+title+" for the dining room",aisle_name=title.title()+"s",
                   price=amount,brand="Tulip",stock_ok=True,about_text="Kitchen and table service",
                   facts=dict(finish="satin",material="steel")) for sku,title,amount in goods]
    expected={p["id"]:l["qty"] for p,l in zip(products,lines,strict=True)}
    due=sum(p["price"]*expected[p["id"]] for p in products)
    query="Buy "+" and ".join(str(n)+" "+title+("s" if n>1 else "") for title,_,n,_ in items)+". Wait for my approval."
    case=dict(hidden=None,approval=True,query=query,products=products,budget=due+1800,lines=lines,wording=wording)
    shop=Shop(case)
    F["install"](client,shop,lambda _: "{}")
    client.handler=shop.respond
    e=module.Loom(shop.episode())
    e.no_credit=True
    e.roles=dict(ROLES)
    e.brief=dict(roles=dict(ROLES),buy_args={},refuse_args=dict(explanation_note="No matching order."),
                 pick="any",budget_scope="total",process=[])
    e.budget=case["budget"]
    e.items=[module.Item(*row) for row in items]
    e.price_key,e.stock_key="price","stock_ok"
    e.absorb({"listings_set":[{k:v for k,v in x.items() if k!="facts"} for x in products]})
    for x in products:e.absorb(x)
    e.msg_limit=3
    e.read_process(dict(process=[dict(step="Wait for my approval before checkout.",when="order",messages=1)]))
    assert e.order_approval_steps() and not e.cart_sets("put_quantity")
    states=[]
    def state():
        assert e.held_cart()==shop.cart
        states.append([e.step,dict(shop.cart),shop.consent,bool(getattr(e,"checkout_permission",None)),
                       e.purchase_duty_hold(),e.cart_total()[0]])
    def edit(pid,op,n):
        args=dict(article=pid,verb_type=op,count_needed=n)
        response=e.act("put_quantity",args)
        assert response and "qty" in response["observation"]
        assert e.note_cart("put_quantity",args,response["observation"])
        state()
    for pid,n in expected.items():edit(pid,"plus",n)
    renew=mode.endswith("renew")
    for question in (["Which finish do you prefer?"] if renew else
                     ["Which finish do you prefer?","Do you have any other preferences?"]):
        assert e.send([(1,"",question)],1)
        assert not shop.consent
    def approve():
        assert e.send([(1,"","May I place your order?")],1)
        state()
        assert shop.consent and not e.purchase_duty_hold() and e.cart_total()[0]==due
    approve()
    if mode.startswith("restore"):
        edit(pid,"discard",qty)
        edit(pid,"plus",qty)
    elif mode.startswith("increase"):
        edit(pid,"plus",1)
        edit(pid,"discard",1)
    elif mode=="read":
        assert e.act("trolley_contents",{})
        state()
    if renew:approve()
    allowed=mode in ("keep","read") or renew
    assert e.msg_used==shop.messages==3 and shop.consent==allowed and shop.cart==expected
    if route=="direct":e.act("submit_purchase",{})
    if not e.finished:e.finish()
    assert e.finished and e.step==len(shop.history)<=55 and shop.messages==3 and shop.cart==expected
    assert not any(v["kind"] in ("crash","soft_crash") for v in e.trace)
    calls=[a for a,_ in shop.history]
    paid=shop.finish=="order"
    assert sum(a["name"]=="submit_purchase" for a in calls)==int(paid)
    assert shop.finish in ("decline","order")
    return dict(ok=paid==allowed,expected_order=allowed,verdict=shop.verdict(),states=states,calls=calls,
                messages=shop.messages,steps=e.step,receipt=dict(shop.cart) if paid else {},
                cents=due if paid else 0,models=len(e.model_rows),model_calls=[r["call"] for r in e.model_rows],
                cost=round(e.cost,8))


def main(path):
    tests=list(product((1,2,3),(1,2),("observed","plain"),("direct","finish"),
                       ("keep","read","restore","restore renew","increase","increase renew")))
    data={}
    for name,file in (("u40",FORK/"agent_v40.py"),("rwdpc",path)):
        assert sha256(file.read_bytes()).hexdigest()==PINS[name]["sha256"]
        agent=F["load"](str(file))
        rows={"/".join(map(str,s)):exercise(agent,*s) for s in tests}
        if name=="u40":before=rows
        protected=[k for k in rows if before[k]["ok"] and before[k]!=rows[k]]
        public_changes=[k for k in protected if any(v!=before[k][field] for field,v in rows[k].items() if field!="states")]
        more=[k for k in rows if any(rows[k][f]>before[k][f] for f in ("messages","models","steps","cost"))]
        gains=[k for k in rows if not before[k]["ok"] and rows[k]["ok"]]
        lost=[k for k in rows if before[k]["ok"] and not rows[k]["ok"]]
        data[name]=dict(cases=len(rows),clean=sum(x["ok"] for x in rows.values()),
            verdicts=Counter(x["verdict"] for x in rows.values()),correct_orders=sum(x["ok"] and bool(x["receipt"]) for x in rows.values()),
            more=more,changed_valid_history=protected,changed_valid_actions=public_changes,gained=gains,lost=lost,
            rows={k:v for k,v in rows.items() if name=="u40" or before[k]!=v})
    print(json.dumps(data,sort_keys=True))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main(Path(sys.argv[1]))
