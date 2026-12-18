"""Competing checkout mechanisms. In-memory probes only, never submission sources."""
from pathlib import Path
from itertools import product
from collections import Counter
import json,re,runpy,sys

HERE=Path(__file__).resolve().parent
A=HERE.parent
B=runpy.run_path(str(A/"v41-plan/consent-Codex.py"))
P=runpy.run_path(str(HERE/"paid-Codex.py"))
F=B["F"]
ASK="Your basket is ready. Do you approve it so I can place the order?"
RULE=(r"(?:your (?:cart|basket) is (?:ready|complete)\. do you approve it|"
      r"do you approve (?:the|this) (?:(?:full|complete) )?(?:cart|basket))"
      r"(?: for purchase| so i can (?:purchase(?: it)?|place the order))\?"
      r"(?: (?:please )?(?:answer|reply) yes (?:or no|to (?:buy|approve|confirm|proceed|purchase|place the order))\.?)?")


def trial(path,arm):
    m,client=F["load"](str(path))
    question=m.Loom.order_question
    hold=m.Loom.purchase_hold
    if arm in ("q","qe","local"):
        def recognize(self,text):
            known=question(self,text)
            if known or not re.fullmatch(RULE,text.strip(),re.I):return known
            if arm!="local":return True
            if not self.cart_lines or not self.order_approval_steps():return False
            owners=self.line_items()
            if len(owners)!=len(self.cart_lines) or len(set(owners.values()))!=len(self.items):return False
            for sku,n in owners.items():
                item=self.items[n-1]
                if not item.musts or self.cart_lines[sku]!=item.qty:return False
                facts=m._facts(self.detail(sku))
                for clause in item.musts:
                    k,sep,v=clause.partition(":")
                    if not sep or str(facts.get(k.strip(),"")).casefold()!=v.strip().casefold():return False
            return True
        m.Loom.order_question=recognize
    if arm in ("e","qe"):
        def proof(self):
            reason=hold(self)
            if reason or not re.search(r"\bexact(?:ly)?\b",self.request,re.I):return reason
            for item_id,owner in self.line_items().items():
                needs=self.items[owner-1].musts
                if not needs:return "Missing literal requirement"
                detail=m._facts(self.detail(item_id))
                for need in needs:
                    field,sep,value=need.partition(":")
                    if not sep or str(detail.get(field.strip(),"")).strip().casefold()!=value.strip().casefold():
                        return "Missing literal evidence"
            return reason
        m.Loom.purchase_hold=proof
    assert (m.Loom.purchase_hold is hold)==(arm in ("base","q","local"))
    assert (m.Loom.order_question is question)==(arm in ("base","e"))
    return m,client


def test(agent,name,q,route):
    # Independent requests vary exact field, scope, sparse evidence and broad preferences.
    sku="p-a2de90"
    field,value,request,need,valid,extra={
      "literal":("material","linen","with material exactly linen",["material: linen"],True,True),
      "wrong":("material","linen blend","with material exactly linen",["material: linen"],False,True),
      "lost second constraint":("material","linen","with material exactly linen and gloss finish",["material: linen"],False,True),
      "not requested matte":("material","linen","with material exactly linen and no matte finish",["material: linen"],False,True),
      "fully bound":("material","linen","with material exactly linen and matte finish",["material: linen","finish: matte"],True,True),
      "missing secondary":("material","linen","with material exactly linen and blue straps",["material: linen","straps: blue"],False,True),
      "missed":("material","linen blend","with material exactly linen",[],False,True),
      "missed valid":("material","linen","with material exactly linen",[],True,True),
      "one fact":("material","linen","with material exactly linen",["material: linen"],True,False),
      "alias":("composition","linen","with material exactly linen",["material: linen"],False,True),
      "flexible":("material","linen blend","containing linen",["material: linen"],True,True),
      "unrelated exact":("material","linen blend","containing linen. Pack exactly one",["material: linen"],True,True),
      "fallback":("material","linen blend","ideally exactly linen but a blend is fine",[],True,True),
      "relative":("height","21 cm","at least 18 cm tall",["height: at least 18 cm"],True,True),
    }[name]
    facts={field:value}
    if extra:facts["finish"]="matte"
    store=F["Store"]([F["LIB"]["listing"](sku,"Covers",1157,facts)],replies=[B["YES"]])
    e=F["episode"](*agent,store,[("cover","Covers",1,need)],budget=1500,steps=12,cart=[(sku,1)],model=lambda _: "{}")
    e.request="Buy a cover "+request+". Wait for my approval."
    e.msg_limit=1
    e.read_process(dict(process=[dict(step="Wait for my approval before checkout.",when="order",messages=1)]))
    assert e.send([(1,"",q)],1)
    perm=bool(e.checkout_permission) if hasattr(e,"checkout_permission") else False
    if route=="direct":e.act(e.role("buy"),{})
    if not e.finished:e.finish()
    assert e.finished and store.ended and e.step==store.step<=12 and not store.writes
    bought=store.ended[0]=="bought"
    assert e.msg_used==len(store.messages)==1
    if bought:assert store.ended[1]=={sku:1} and store.cart_state()["total"]==1157
    errors=[] if bought==valid else ["wrong item" if bought else "missed order"]
    return dict(errors=errors,states=[perm],public=dict(calls=store.calls,receipt=store.ended[1] if bought else {},
                steps=e.step,contacts=e.msg_used,models=len(e.model_rows),cost=round(e.cost,8),amount=1157 if bought else 0))


def results(agent):
    out={}
    for (name,case),pair,route in product(B["cases"]().items(),(False,True),("direct","finish")):
        out[f"prior/{name}/{pair}/{route}"]=B["exercise"](agent,case,route,pair)
    for n,q,route in product(("literal","wrong","missed","missed valid","one fact","alias","flexible",
            "unrelated exact","fallback","relative"),(B["KNOWN"],ASK),("direct","finish")):
        out[f"new/{n}/{q}/{route}"]=test(agent,n,q,route)
    for n,q,route in product(("lost second constraint","not requested matte","fully bound","missing secondary"),
                              (B["KNOWN"],ASK),("direct","finish")):
        out[f"extra/{n}/{q}/{route}"]=test(agent,n,q,route)
    return out


def statistics(data,base):
    bad={k:r["errors"] for k,r in data.items() if r["errors"]}
    return dict(cases=len(data),clean=len(data)-len(bad),errors=Counter(x for v in bad.values() for x in v),
        gains=[k for k in data if base[k]["errors"] and k not in bad],
        losses=[k for k in bad if not base[k]["errors"]],
        new_errors=[k for k in bad if set(bad[k])-set(base[k]["errors"])],
        resources={x:round(sum(r["public"][x] for r in data.values()),7) for x in ("steps","contacts","models","cost")},
        changed={k:r for k,r in data.items() if r!=base[k]})


def run(file):
    agents={k:trial(file,k) for k in ("base","q","e","qe","local")}
    assert len({m.Loom for m,_ in agents.values()})==5
    panel,_,tasks=P["load"]()
    probes={}
    for c in panel:
        raw=tasks[c["task"]]
        shop=P["S"]["Shop"](c)
        for i,a in enumerate(raw["actions"],1):
            resp=shop.respond(dict(step=i,action=a))["observation"]
            if a["name"]!="contact_customer" or not resp.get("value","").startswith("Yes, I approve"):continue
            q=a["args"]["note_text"]
            grade=P["L"]["evaluate"](c,"order",shop.cart,shop.asked,True,False)
            recognized={k:bool(agents[k][0].Loom.order_question(None,q)) for k in ("base","q")}
            probes[c["task"]+"/"+str(i)]=dict(original=recognized["base"],expanded=recognized["q"],
                grade=grade,final=raw["result"]["verdict"],same=dict(shop.cart)==raw["result"]["cart"])
    arms={}
    for k,agent in agents.items():
        data=results(agent)
        if k=="base":base=data
        arms[k]={part:statistics({i:v for i,v in data.items() if i.startswith(part)},base) for part in ("prior","new","extra")}
    assert arms["base"]["prior"]["clean"]==184
    return dict(arms=arms,base=base,observed=probes)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(Path(sys.argv[1])),sort_keys=True))
