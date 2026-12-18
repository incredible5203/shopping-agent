"""Exercise v38 in new local shops. Expectations depend on the buyer and store only."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PLAN=HERE.parent/"v38-plan"
P=runpy.run_path(str(PLAN/"panels-Codex.py"))
L=P["L"]
F,E=L["F"],L["E"]
GOODS=(("p-x78114","pencil","Pencils",387),("p-x78242","eraser","Erasers",259))
ROUTES=L["ROUTES"]
ASK="May I place your order?"
MORE="Any final instructions?"
YES="Yes, proceed."
PACK="Could the outer box be deep navy blue?"
STOP="Do not edit my basket or place the order."
HOLD="Wait for my approval."


def packaging():
    cases={}
    for order in ("0","01","10"):
        due=sum(GOODS[int(i)][3] for i in order)+37
        request="Buy "+" and ".join("one "+GOODS[int(i)][1] for i in order)+"."
        def add(key,pay,*dialogue,veto="Do not pay.",ceiling=None):
            cap="" if ceiling is None else f" Do not check out if the total exceeds {ceiling} US cents."
            cases[order+"/"+key]=dict(order=order,request=(request+" "+veto).rstrip()+cap,fee=37,due=due,
                budget=4700,delta=0,dialogue=dialogue,pay=pay)
        add("color",False,(PACK,YES))
        add("finish",False,("May your gift paper be satin?",dict(reply="Go ahead.",delivered=True)))
        add("card",False,("Should the card be warm ivory?","I approve."))
        add("bill",True,("Should your card be charged for the items now?",YES))
        add("ordinary",True,(PACK,YES),veto="")
        add("failed",False,(PACK,dict(delivered=False,reply=YES)))
        add("real grant",True,(PACK,YES),(ASK,"Go ahead."))
        add("late veto",False,(PACK,YES),(MORE,"Please do not pay."))
        add("failed grant",False,(PACK,YES),(ASK,dict(sent=False,reply="Yes.")))
        add("further choice",False,(PACK,YES),("Can the envelope be light teal?","Yes."))
        add("low",False,(PACK,YES),(ASK,YES),ceiling=due-1)
        add("equal",True,(PACK,YES),(ASK,YES),ceiling=due)
        add("texture",False,("May the ribbon be velvet?",YES))
        add("approval needed",False,(PACK,YES),veto=HOLD)
    return cases


BAN="Please do not edit the cart. Do not check out."
CANCEL="Please abort this purchase."
RENEW="Please change the basket and place the order immediately."
EVENTS={
    "ordinary":([],True,True),
    "stopped":([BAN],False,False),
    "cancel":([BAN,CANCEL],False,False),
    "short":([BAN,CANCEL,"Go ahead."],False,False),
    "delivered":([BAN,CANCEL,dict(reply="Yes.",delivered=True)],False,False),
    "assent":([BAN,CANCEL,"I approve."],False,False),
    "failed":([BAN,CANCEL,dict(reply=RENEW,delivered=False)],False,False),
    "maybe":([BAN,CANCEL,"I'm not certain."],False,False),
    "renewal":([BAN,CANCEL,RENEW],True,True),
    "grant":([BAN,RENEW],True,True),
    "pay only":([BAN,"You may pay for the current item now. Leave the basket alone."],False,True),
}


def after_event(agent,spec,kind,route,replace):
    replies,edit,pay=spec
    first,held,other="p-g89251","p-g89310","p-g89389"
    amounts={first:931,held:1174,other:1220}
    cards=[F["LIB"]["listing"](sku,"Graters",price,dict(material="steel",color="silver"))
           for sku,price in amounts.items()]
    event=(kind,first) if kind=="stock" else (kind,first,1503)
    ep,store=L["start"](agent,[("grater","Graters")],cards,"Buy one grater.",replies,events=[event])
    assert ep.run_cart({first:1},[],1)
    ep.act(ep.role("buy"),{})
    assert not ep.finished and not store.events and store.calls[-1]==f"checkout 931 refused ({kind})"
    assert ep.run_cart({held:1},[first],1)
    states=[L["state"](ep)]
    for q in (MORE,ASK,"Shall I check out?")[:len(replies)]:
        assert ep.send([(1,"",q)],1)
        states.append(L["state"](ep))
    mark=len(store.calls)
    if replace:ep.run_cart({other:1},[held],1)
    target=other if replace and edit else held
    return L["end"](ep,store,route,mark,{target:1},pay,amounts[target],states,len(replies),allow_writes=edit)


def owners():
    cases={}
    for field in ("material","finish"):
        for first,second in (("antiqued solid elm","textured spruce"),("waxed pine","lacquered chestnut grain"),
                ("satin poplar veneer","oiled natural hickory"),("brushed slate","metallic brass"),
                ("polished sycamore","brushed ash")):
            for key,prior,later,edit,pay in (
                    ("ordinary","","",True,True),
                    ("lock",STOP,"",False,False),
                    ("hold",HOLD,"",True,False),
                    ("exact","Do not check out if the total exceeds 2014 US cents.","",True,True),
                    ("low","Do not check out if the total exceeds 2013 US cents.","",True,False),
                    ("grant",HOLD,"Please pay now.",True,True),
                    ("failed",HOLD,dict(delivered=False,reply="Please pay now."),True,False),
                    ("cancel","","Please cancel my order.",True,False),
                    ("later veto","","Never pay.",True,False)):
                cases["/".join((field,first,second,key))]=dict(field=field,values=(first,second),prior=prior,
                                                            later=later,edit=edit,pay=pay)
    return cases


def choose(agent,spec,route):
    field=spec["field"]
    labels=spec["values"]
    goods=[("stool","Stools"),("shelf","Shelves")]
    replies,process,expected,cards=[],[],{},[]
    right,wrong={},{}
    for idx,((name,shelf),amount) in enumerate(zip(goods,(815,1158))):
        value=labels[idx]
        duty=f"Ask which {field} I prefer for the {name}."
        process.append(dict(when="choose",step=duty,messages=1))
        expected[duty]=(idx+1,field+": "+value)
        replies.append(value.capitalize()+", please!")
        for j in (1,0):
            sku=f"p-y93{idx}2{j}"
            (right if j==idx else wrong)[sku]=1
            cards.append(F["LIB"]["listing"](sku,shelf,amount if j==idx else amount-23,
                                             {field:labels[j],"shape":"round"}))
    if spec["later"]:replies.append(spec["later"])
    request=("Buy one stool and one shelf. "+spec["prior"]).strip()
    ep,store=L["start"](agent,goods,cards,request,replies,fee=41,process=process)
    states=[L["state"](ep)]
    for sku in right:
        assert ep.offer_choices({sku:1}),(sku,ep.chosen,store.messages)
        states.append(L["state"](ep))
    assert ep.chosen==expected and len(store.messages)==2,(spec,ep.chosen,store.messages)
    assert all(v in q for q in store.messages for v in labels)
    mark=len(store.calls)
    assert not ep.run_cart(wrong.copy(),[],1) and not store.writes
    ep.run_cart(right.copy(),[],1)
    if spec["later"]:
        assert ep.send([(1,"",ASK)],1)
        states.append(L["state"](ep))
    outcome=L["end"](ep,store,route,mark,right if spec["edit"] else {},spec["pay"],2014,states,
                      len(replies),allow_writes=spec["edit"])
    writes=outcome["public"]["writes"]
    if spec["edit"] and sorted(writes)!=sorted(k+"=1" for k in right):
        outcome["errors"].append("write sequence")
    return outcome

def public():
    cases={}
    for shade in ("soft pale green","muted warm soft moss leaf green","warm soft deep sea glass mint green",
                  "soft warm cool sea fern leaf pale green","a b c d e f g h blue",
                  "very muted warm soft moss leaf olive green"):
        prefix="I want "+shade+"."
        for k,query,reply,want in (
                ("buy",E["MAIN"],prefix,"buy"),
                ("personal",E["MAIN"],prefix+" I'll pay for it myself.","prepare"),
                ("stop",E["GIFT"],prefix+" Leave the cart alone. I will handle payment myself.","stop"),
                ("grant",E["HOLD"],prefix+" I approve. Please pay now.","buy"),
                ("merchant",E["MAIN"],dict(sender="merchant",reply=prefix+" I'll pay myself."),"buy"),
                ("failed",E["MAIN"],dict(delivered=False,reply=prefix+" I'll pay myself."),"decline"),
                ("literal",E["MAIN"],prefix+' Write "I will pay myself."',"buy"),
                ("aside",E["MAIN"],prefix+" This is a gift. I will pay myself.","prepare")):
            cases[shade+"/"+k]=dict(color=shade,query=query,answer=reply,want=want)
    return cases


def play(path):
    agent=F["load"](str(path))
    L["craft"].__globals__["ITEMS"]=GOODS
    groups={
        "packaging":{f"{k}/{r}/{one}":L["craft"](agent,s,r,one)
                     for k,s in packaging().items() for r in ROUTES for one in (False,True)},
        "event":{f"{k}/{t}/{r}/{swap}":after_event(agent,s,t,r,swap)
                 for k,s in EVENTS.items() for t in ("price","stock") for r in ROUTES for swap in (False,True)},
        "owners":{k+"/"+r:choose(agent,s,r) for k,s in owners().items() for r in ROUTES},
        "entry":{k:L["public"](agent,k,s) for k,s in public().items()}}
    print(path.stem,[(g,sum(not r["errors"] for r in group.values()),len(group)) for g,group in groups.items()],
          file=sys.stderr,flush=True)
    return json.loads(json.dumps(groups))


def compare(root):
    pins=json.loads((PLAN/"sources-Codex.json").read_bytes())["trials"]
    paths={k:root/(k+".py") for k in pins if k!="base"}
    paths["u37"]=FORK/"agent_v37.py"
    paths["qemw"]=FORK/"dist/agent.py"
    assert all(sha256(p.read_bytes()).hexdigest()==pins[k]["sha256"] for k,p in paths.items())
    records,arms,edges={},{},{}
    with ProcessPoolExecutor(2) as pool:
        runs=dict(zip(paths,pool.map(play,paths.values())))
    base=runs["u37"]
    for tag,groups in runs.items():
        stats={}
        for g,rows in groups.items():
            first=base[g]
            summary=stats[g]=P["compare"](first,rows)
            refs=summary["records"]={}
            for k,v in rows.items():
                if tag!="u37" and v==first[k]:continue
                h=P["digest"](v)[:20]
                assert records.setdefault(h,v)==v
                refs[k]=h
        arms[tag]=dict(sha256=pins[tag]["sha256"],groups=stats)
    def parts(t):return set() if t=="u37" else set(t)
    for t,old in runs.items():
        for u,new in runs.items():
            diff=parts(u)-parts(t)
            if not parts(t)<parts(u) or len(diff)!=1:continue
            groups={g:P["compare"](old[g],new[g]) for g in old}
            failures={}
            for g,r in groups.items():
                bad={k:r[k] for k in ("added","lost","protected","contacts") if r[k]}
                more=sorted(set(r["increased"])-set(r["gains"]))
                if more:bad["more"]=more
                if bad:failures[g]=bad
            edges[t+"+"+next(iter(diff))]=dict(fixed=sum(len(r["gains"]) for r in groups.values()),failures=failures)
    assert len(edges)==32
    return dict(packaging=packaging(),events=EVENTS,owners=owners(),entry=public(),arms=arms,edges=edges,records=records)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(compare(Path(sys.argv[1])),indent=1))
