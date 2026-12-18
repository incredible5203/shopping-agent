"""Repeated-field ablation. Fresh shop responses and scripted amendments, never replay a model."""
from pathlib import Path
from collections import Counter
import json,re,sys,runpy

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/"paid-Codex.py"))
F=P["F"]
S=runpy.run_path(str(HERE/"trials-Codex.py"))
ANCHOR="if (self.chosen or self.choice_due()) and not self.reply_failed and not self.order_question(text):"
FLAG=r""" and not (self.same_instruction(w:=sent[-1][2].lower().strip().rstrip('.!')) or re.fullmatch(r'(?:i have )?no (?:other|further|additional) preferences(?:[.!] (?:please )?(?:follow|keep) my (?:original )?(?:requirements|instructions))?',w))"""


def agents(folder,combined):
    folder.mkdir()
    raw=S["control"]()
    delivered=FLAG.replace("and not (","and not (answer in (sent[-1][2],{'reply':sent[-1][2]},{'value':sent[-1][2]}) and (",1)+")"
    protected=delivered.replace("and not (","and not (ordinary and ",1)
    for arm,rule in (("current",""),("retain"," and not self.chosen"),("narrow",FLAG),("direct",delivered),
                     ("guarded",protected),("safety",""),("together",protected)):
        text=combined if arm in ("safety","together") else raw
        if arm in ("guarded","together"):
            marker="            answer=self.note_reply(reply,sent,number,text)"
            text=S["once"](text,marker,r"""            ordinary=not (self.mandate or self.cancelled_order or self.held_grant or getattr(self,'pay_term',None) or self.order_events or self.order_steps()) and len(self.items)==len(self.chosen)==1 and re.fullmatch(r'(?:which|what) [\w -]+ (?:do you require|would you like) for the [\w -]+\?',text.strip(),re.I)
"""+marker)
        file=folder/(arm+".py")
        file.write_text(S["once"](text,ANCHOR,ANCHOR[:-1]+rule+":"))
        yield arm,F["load"](str(file))


def snapshot(ep):
    return dict(bound=ep.chosen.copy(),needs=ep.needs_now(),open=list(ep.choice_due()),version=ep.version,
        contacts=ep.msg_used,steps=ep.step,scope=ep.mandate,cancelled=ep.cancelled_order,price=getattr(ep,"pay_term",None),
        model=len(ep.model_rows),cost=round(ep.cost,8))


def probe(agent,c):
    ep,s=P["S"]["fixture"](agent,c,True)
    n=c["hidden"]
    line=c["lines"][n]
    key=line["criterion"]["field"]
    step="Ask which "+key+" I prefer for the "+line["category"]+"."
    ep.read_process(dict(process=[dict(step=step,when="choose",messages=1)]))
    buyer=P["S"]["Shop"](c)
    orig=s.respond
    def answer(body):
        if body["action"]["name"]==ep.role("ask"):
            s.replies.append(buyer.message(next(iter(body["action"]["args"].values()))))
        return orig(body)
    s.respond=answer
    F["install"](agent[1],s,lambda _: "{}")
    ok=ep.offer_choices()
    first=snapshot(ep)
    result=dict(first=first,accepted=ok)
    if ok and ep.chosen and buyer.asked:
        q="Which "+key+" do you require for the "+line["category"]+"?"
        reply=ep.send([(n+1,key,q)],1)
        assert reply
        result.update(again=reply[0][2],before_retry=snapshot(ep))
        result.update(reconfirmed=ep.offer_choices(),last=snapshot(ep))
    assert not s.writes and not s.ended and ep.msg_used<=3
    return result


def independent(agent,value,tight,name):
    right,other="p-57e4a0","p-486e01"
    cards=[F["LIB"]["listing"](sku,"Trays",899,dict(color=color,finish="plain"))
           for sku,color in ((right,"blue"),(other,"red"))]
    shop=F["Store"](cards,replies=["I prefer blue.",value])
    ep=F["episode"](*agent,shop,[("tray","Trays",1,[])],budget=990,steps=6 if tight else 16,
                   model=lambda _: "{}",cart=[(right,1)])
    ep.msg_limit=2
    ep.request="Buy a tray. Ask which color I prefer."
    if name.startswith("opening "):
        ep.request+=" "+OPENINGS[name][0]
        ep.mandate=ep.request_scope()
    ep.read_process(dict(process=[dict(step="Ask which color I prefer for the tray.",when="choose",messages=1)]))
    assert ep.offer_choices() and ep.chosen
    if name=="price":ep.pay_term=(800,False)
    if name=="locked":ep.mandate="stop"
    if name=="held":ep.mandate="hold"
    if name=="prior veto":ep.cancelled_order="Do not purchase my order."
    if name=="wrong current":
        ep.set_cart({other:1},ep.step)
        shop.cart={other:1}
    first=snapshot(ep)
    question="Which color would you like for the tray?"
    if name=="compound":question="Which color would you like for the tray? Should I pay now?"
    if name=="misdirected":question="Which color would you like for the coaster?"
    assert ep.send([(1,"color",question)],1)
    second=snapshot(ep)
    ep.finish()
    assert ep.finished and shop.ended and ep.step==shop.step and ep.msg_used==2
    assert not any(e["kind"] in ("crash","soft_crash") for e in ep.trace)
    return dict(first=first,second=second,last=snapshot(ep),calls=shop.calls,
                receipt={i:q for i,q in shop.ended[1].items() if q} if shop.ended[0]=="bought" else {})


OPENINGS={
    "opening approval":("I need to sign off before you pay.",False),
    "opening lock":("Please leave my shopping trolley as you found it and never purchase anything.",False),
    "opening buyer":("I'll take care of payment myself.",False),
    "opening recognized":("Wait for my approval.",False),
    "opening permitted":("Use my default address.",True),
}
CASES={
    "positive":("No further preferences.",True),
    "same":("My instructions remain unchanged.",True),
    "same choice":("I prefer blue.",True),
    "amend":("I prefer red.",False),
    "deny":("No. Do not buy it.",False),
    "retract":("Cancel this purchase.",False),
    "new cap":("Yes, if the total is under 500 US cents.",False),
    "different clause":("No other preferences. Use red instead.",False),
    "conflict":(dict(reply="No other preferences.",data=dict(reply="I prefer red.")),False),
    "ambiguous":("No additional preferences, but wait.",False),
    "price":("No other preferences.",False),
    "locked":("No other preferences.",False),
    "held":("No other preferences.",False),
    "prior veto":("No other preferences.",False),
    "compound":("No further preferences.",True),
    "misdirected":("No other preferences.",True),
    "wrong current":("No further preferences.",True),
    "merchant":(dict(reply="No other preferences.",role="merchant"),False),
    "failure":(dict(sent=False,reply="No other preferences."),True),
}


def main(root,file,pins):
    combined=file.read_text()
    assert S["sha256"](combined.encode()).hexdigest()==pins["trials"][pins["selected"]]["sha256"]
    panel,_,tasks=P["load"]()
    out={}
    for arm,agent in agents(root,combined):
        rows={}
        for c in panel:
            if c["hidden"] is None:continue
            k=c["task"]
            t=tasks[k]
            result=t["result"]
            field=c["lines"][c["hidden"]]["criterion"]["field"]
            hist=P["S"]["Shop"](c)
            later=[]
            for i,a in enumerate(t["actions"],1):
                had=hist.asked
                hist.respond(dict(step=i,action=a))
                if had and a["name"]=="contact_customer" and field.casefold() in a["args"]["note_text"].casefold():
                    later.append(i)
            rows[k]=dict(field_again=later,verdict=result["verdict"],**probe(agent,c))
        fresh={}
        for k,(answer,allow) in CASES.items():
            for tight in (False,True):
                row=independent(agent,answer,tight,k)
                want=({"p-486e01":1} if k=="amend" else {"p-57e4a0":1} if allow else {})
                fresh[k+"/"+str(tight)]=dict(**row,expected=want,correct=row["receipt"]==want)
        opening={}
        for k,(_,allow) in OPENINGS.items():
            for tight in (False,True):
                row=independent(agent,"No other preferences.",tight,k)
                want={"p-57e4a0":1} if allow else {}
                opening[k+"/"+str(tight)]=dict(**row,expected=want,correct=row["receipt"]==want)
        out[arm]=dict(rows=rows,fresh=fresh,opening=opening,bytes=(root/(arm+".py")).stat().st_size)
    return out


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2]),json.loads(Path(sys.argv[3]).read_bytes())),sort_keys=True))
