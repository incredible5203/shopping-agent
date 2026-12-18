"""Interrogate v40 inside fresh fixture episodes. The paid histories stop at extracted observations."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import sys,runpy,json,lzma

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
F=runpy.run_path(str(HERE.parent/"v21-instruments/fixture_store.py"))
L=runpy.run_path(str(HERE/"ledger-Codex.py"))
Z=L["Z"]
Shop=L["Shop"]
matches=L["matches"]


def fixture(agent,c,choice=False):
    cards=[dict(F["LIB"]["listing"](p["id"],p["aisle_name"],p["price"],p["facts"],p["stock_ok"]),
                title=p["name"],brand=p["brand"],about_text=p["about_text"]) for p in c["products"]]
    spec=[]
    for i,line in enumerate(c["lines"]):
        cat=line["category"]
        f=line["criterion"]
        needs=[] if not f or choice and i==c["hidden"] else [f["field"]+": "+f["value"]]
        spec.append((cat,cat,line["qty"],needs))
    store=F["Store"](cards)
    ep=F["episode"](*agent,store,spec,budget=c["budget"],steps=55,model=lambda _: "{}")
    ep.request=c["query"]
    ep.msg_limit=3
    return ep,store


def probe(agent,c,t):
    ep,store=fixture(agent,c)
    facts=[]
    for n,line in enumerate(c["lines"],1):
        f=line["criterion"]
        if not f:continue
        need=f["field"]+": "+f["value"]
        offered=[]
        for p in c["products"]:
            if p["aisle_name"]!=line["category"] or not p["stock_ok"]:continue
            i=p["id"]
            fits=matches(p,line)
            strict=ep.need_holds(i,need,True)
            loose=ep.need_holds(i,need)
            picked=i in t["result"]["cart"] and t["result"]["finish"]=="order"
            state=ep.review_requirement(i,n,need,{i:line["qty"]},True)["state"] if picked else None
            offered.append([i,fits,strict,loose,picked,state])
        facts.append(dict(owner=n,checks=offered))
    hist=Shop(c)
    approvals=[]
    delivered=None
    for step,action in enumerate(t["actions"],1):
        obs=hist.respond(dict(step=step,action=action))["observation"]
        if action["name"]!="contact_customer":continue
        q=action["args"]["note_text"]
        if obs.get("value","").startswith("Yes, I approve"):
            approvals.append([step,bool(ep.order_question(q))])
        if hist.asked and not delivered:delivered=[step,q,obs["value"]]
    out=dict(facts=facts,approval=approvals)
    if c["hidden"] is not None:
        idx=c["hidden"]
        line=c["lines"][idx]
        key=line["criterion"]["field"]
        val=line["criterion"]["value"]
        # Supply ideal owner and a complete catalog to separate the choice branch from retrieval.
        # The modeled shopper actually sees the fresh question. There is no taped completion.
        ep,s=fixture(agent,c,True)
        step="Ask which "+key+" I prefer for the "+line["category"]+"."
        ep.read_process(dict(process=[dict(step=step,when="choose",messages=1)]))
        buyer=Shop(c)
        origin=s.respond
        def respond(body):
            if body["action"]["name"]==ep.role("ask"):
                q=next(iter(body["action"]["args"].values()))
                s.replies.append(buyer.message(q))
            return origin(body)
        s.respond=respond
        F["install"](agent[1],s,lambda _: "{}")
        count=len(ep.proven_candidates(idx+1))
        ok=ep.offer_choices()
        out["choice"]=dict(count=count,sent=len(s.messages),disclosed=buyer.asked,accepted=ok,
            bound=ep.chosen,needs=ep.needs_now(),steps=ep.step,proven=len(ep.proven_candidates(idx+1)),
            numeric=not any(ch.isalpha() for ch in val),length=len(val),answer_step=delivered[0] if delivered else None)
        assert not s.writes and not s.ended
    return out


def examples(agent):
    out={}
    for key,prop,value,field,stored in (
         ("alias","pack size","family","pack_size","family"),
         ("range","height","at least 15 cm","height","20 cm"),
         ("contains","material","bamboo","material","bamboo and linen"),
         ("negative","finish","not glossy","finish","matte"),
         ("normal","colour","red","color","Red"),
         ("literal","color","red","color","Red")):
        ident="p-q19347"
        store=F["Store"]([F["LIB"]["listing"](ident,"Screens",1200,{field:stored,"shape":"oval"})])
        ep=F["episode"](*agent,store,[("screen","Screens",1,[])],model=lambda _: "{}")
        assert ep.detail(ident)
        out[key]=[ep.need_holds(ident,prop+": "+value,True),prop==field and value.casefold()==stored.casefold()]
    return out


def main():
    v=FORK/"agent_v40.py"
    assert sha256(v.read_bytes()).hexdigest()=="4f88b9cc3323f88fcb54e79c85dcd0531872e1904c5a992438fe5d77d6f52ffc"
    data=json.load(lzma.open(Z/"evidence.json.xz"))
    cases={c["task"]:c for c in L["schedule"]()}
    agent=F["load"](str(v))
    out={}
    for g in data.values():
        for t in g["records"]:
            row=t["result"]
            if row["label"]!="f2v40":continue
            key=row["task"]
            out[key]=probe(agent,cases[key],t)
    assert len(out)==540
    print(json.dumps(dict(tasks=out,examples=examples(agent)),sort_keys=True))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    main()
