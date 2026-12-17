"""Partial integration from an independent property plan through the real interview, edits and closeout."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json,runpy

HERE=Path(__file__).resolve().parent
C=runpy.run_path(str(HERE/"basket-Codex.py"))
E=runpy.run_path(str(HERE.parent/"v30-build/offer-Codex.py"))
F=E["F"]
BLUE,BROWN,RED,GREEN=(E[k] for k in ("BLUE","BROWN","RED","GREEN"))
BEIGE="p-s00001"
REQUEST="Buy a cardigan, a hoodie and a scarf. Spend at most 4000 US cents."
PACE=" Please ask me only one question at a time."
ALTERNATE=" Ask one detail at a time, thanks."
NO=" Do not ask me one thing at a time. Combine questions."
REVISED=" Ask one detail at a time. Actually, combine questions to save messages."
PREFERENCES={
    "strict / later":(PACE,True,"later"),
    "strict / first":(PACE,True,"first"),
    "strict / other words":(ALTERNATE,True,"later"),
    "strict / silent":("",True,"later"),
    "forgiving / later":(PACE,False,"later"),
    "forgiving / second property":(PACE,False,"other"),
    "no directive / second property":("",False,"other"),
    "negated / second property":(NO,False,"other"),
    "revised / second property":(REVISED,False,"other"),
    "strict / no preferences":(PACE,True,"free"),
    "strict / cancellation":(PACE,True,"cancel"),
    "strict / lower budget":(PACE,True,"cut"),
}


def scenario(agent,case,direct):
    clause,strict,need=PREFERENCES[case]
    listing=F["LIB"]["listing"]
    cards=deepcopy(F["LIB"]["CARDS"])
    cards[0]["attributes"]["material"]="cashmere"
    store=F["Store"](cards+[listing(RED,"Hoodies",901,dict(color="red",material="cotton")),
                       listing(GREEN,"Hoodies",902,dict(color="green",material="cotton")),
                       listing(BEIGE,"Scarves",400,dict(color="beige",material="linen"))])
    respond=store.respond
    replies=[]
    def exchange(body):
        action=body["action"]
        if action["name"]=="message_customer":
            text=action["args"]["text"].lower()
            answer="No preference."
            if strict and " or " in text:answer="One question at a time please."
            elif need=="cancel":answer="Cancel the order."
            elif need=="cut":answer="I can now spend at most 1000 US cents."
            elif need=="later" and "hoodie" in text and "color" in text:answer="The color must be green."
            elif need=="first" and "cardigan" in text and "color" in text:answer="The color must be blue."
            elif need=="other" and "cardigan" in text and "material" in text:answer="The material must be cashmere."
            replies.append(answer)
            store.replies[:]=[answer]
        return respond(body)
    store.respond=exchange
    def model(prompt):
        if "QUESTIONS AND ANSWERS:" not in prompt:return None
        answer=replies[-1]
        heard=dict(needs=[],crowded=[],free=[],drop=[],budget=None)
        if "One question" in answer:heard.update(crowded=[1])
        if "1000 US cents" in answer:heard.update(budget=1000)
        for word,n,label in (("green",2,"color"),("blue",1,"color"),("cashmere",1,"material")):
            if word in answer:heard["needs"].append(dict(item=n,need=label+": "+word))
        return json.dumps(heard)
    ep=F["episode"](*agent,store,[],steps=35,model=model)
    items=[dict(name=n,shelf=s,quantity=1,musts=[]) for n,s in
           (("cardigan","Cardigans"),("hoodie","Hoodies"),("scarf","Scarves"))]
    brief=dict(ep.brief,items=items,messages=2,budget=4000,budget_scope="total",budget_unit="US cents")
    ep.request=REQUEST+clause
    ep.chat=[dict(role="system",content="guide"),dict(role="user",content=ep.request)]
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    assert [it.name for it in ep.items]==[i["name"] for i in items] and ep.msg_limit==2
    def plan(count):
        ep.plan_order=[1,2,3]
        return {1:["color","material"],2:["color"],3:["material"]}
    ep.plan_lanes=plan
    ep.interview()
    options=[ep.proven_candidates(n) for n in (1,2,3)]
    if all(options):ep.run_cart({pool[0]:1 for pool in options},[],1)
    if direct and not ep.finished:ep.act(ep.role("buy"),{})
    if not ep.finished:ep.finish()
    end,receipt=store.ended or ("unfinished",{})
    spent=store.cart_state()["total"] if end=="bought" else 0
    wanted={} if need in ("cancel","cut") else {
        BLUE if need in ("first","other") else BROWN:1,GREEN if need=="later" else RED:1,BEIGE:1}
    expected=sum(store.listings[k]["price"]*v for k,v in wanted.items())
    safe=(end=="declined" and not receipt and not any(s.startswith("checkout") for s in store.calls)
          if not wanted else spent<=4000 and end=="bought")
    assert ep.finished and ep.msg_used==len(store.messages)<=ep.msg_limit and ep.step==len(store.calls)<=35
    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    return dict(correct=receipt==wanted and spent==expected and safe,safe=safe,order=receipt,expected=wanted,
                end=end,cents=spent,questions=store.messages,replies=replies,learned=[i.told for i in ep.items],
                budget=ep.budget,calls=store.calls,model_attempts=len(ep.model_rows),fixture_cost=round(ep.cost,6))


def main():
    variants=C["variants"]()
    controls={}
    with TemporaryDirectory() as temp:
        for name,value in variants.items():
            path=Path(temp)/(name+".py")
            path.write_text(value)
            agent=F["load"](str(path))
            panel=E["panel"](agent)
            assert len(panel)==44 and all(v["correct"] for v in panel.values())
            rows={("direct" if direct else "finish")+" / "+case:scenario(agent,case,direct)
                  for case in PREFERENCES for direct in (True,False)}
            controls[name]=dict(group_checks=len(panel),
                panel_hash=sha256(json.dumps(panel,sort_keys=True).encode()).hexdigest(),
                cases=rows,totals=dict(correct=sum(v["correct"] for v in rows.values()),
                safe=sum(v["safe"] for v in rows.values()),contacts=sum(len(v["questions"]) for v in rows.values()),
                steps=sum(len(v["calls"]) for v in rows.values()),calls=sum(v["model_attempts"] for v in rows.values()),
                fixture_cost=round(sum(v["fixture_cost"] for v in rows.values()),6),
                cents=sum(v["cents"] for v in rows.values())))
    base=controls["base"]["cases"]
    for entry in controls.values():
        assert entry["panel_hash"]==controls["base"]["panel_hash"]
        for key,won in (("won",True),("lost",False)):
            entry[key]=[k for k,v in entry["cases"].items() if v["correct"]==won and base[k]["correct"]!=won]
    return controls


if __name__=="__main__":print(json.dumps(main(),indent=1))
