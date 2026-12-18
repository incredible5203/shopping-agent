"""Independent v39 store cases with frozen, installed and all partial implementations."""
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
X=runpy.run_path(str(HERE.parent/"v39-plan/cross-Codex.py"))
L=X["S"]["L"]
F,E=L["F"],L["E"]
ROUTES=L["ROUTES"]
GOODS=(("p-n34071","notepad","Notepads",542),("p-n34188","bookmark","Bookmarks",319),
       ("p-n34279","folder","Folders",733))
HOLD="Wait for my approval."
STOP="Do not edit my basket or place the order."
ASK="Can I place the order?"
MORE="Any further instructions?"
YES="Yes, please!"
PACK="Could your gift bag be recycled?"
BILL="May your card be charged for the order?"
GRANT="Please pay now."


def wrapping():
    cases={}
    for order in ("2","20","02","102"):
        request="Order "+" and ".join("one "+GOODS[int(i)][1] for i in order)+"."
        fee=29+7*len(order)
        due=fee+sum(GOODS[int(i)][3] for i in order)
        def add(key,pay,*dialogue,veto="Do not pay.",cap=None):
            ceiling="" if cap is None else f" Do not check out if the total exceeds {cap} US cents."
            cases[order+"/"+key]=dict(request=(request+" "+veto).strip()+ceiling,fee=fee,due=due,
                order=order,budget=4300,dialogue=dialogue,pay=pay,delta=0)
        add("recycled",False,(PACK,YES))
        add("textured",False,("Shall the wrapper be textured?",dict(delivered=True,reply="Yes please.")))
        add("velvet",False,("Can the outer ribbon be velvet?","Yes, that's fine."))
        add("color",False,("May the box be cool silver?",YES),veto=HOLD)
        add("two questions",False,(PACK,YES),("Should the wrapping be silk?","I approve."))
        add("billing",True,(BILL,YES))
        add("prior order",True,(PACK,YES),veto="")
        add("new grant",True,(PACK,YES),(ASK,GRANT))
        add("failed grant",False,(PACK,YES),(ASK,dict(sent=False,reply=GRANT)))
        add("failed answer",False,(PACK,dict(delivered=False,reply=YES)))
        add("price equality",True,(PACK,"Go ahead."),(ASK,GRANT),cap=due)
        add("over ceiling",False,(PACK,"Go ahead."),(ASK,GRANT),cap=due-1)
        add("other material",False,("Could your gift bag be cotton?",YES))
    return cases


BAN="Do not change my basket. Do not pay."
CANCEL="Please cancel the order."
RENEW="You may edit my cart and place the order now."
EVENTS={key:([BAN,CANCEL,answer],False,False) for key,answer in (
    ("unsure","Not sure."),("maybe","Maybe!"),("uncertain","I'm not certain."),
    ("delivered",dict(reply="I am not sure.",delivered=True)),("short","Go ahead."),
    ("missing",dict(delivered=False,reply=RENEW)),("other reply","I need more time."))}
EVENTS.update(ordinary=([],True,True),cancel=([BAN,CANCEL],False,False),
              grant=([BAN,RENEW],True,True),renew=([BAN,CANCEL,RENEW],True,True),
              held=([BAN,"You may pay now. Leave the cart alone."],False,True))


def event(agent,spec,kind,route,swap):
    replies,edit,pay=spec
    initial,held,alt="p-w30219","p-w30237","p-w30248"
    amounts={initial:813,held:922,alt:965}
    cards=[F["LIB"]["listing"](sku,"Whisks",price,dict(material="steel",color="black"))
           for sku,price in amounts.items()]
    change=(kind,initial) if kind=="stock" else (kind,initial,1341)
    ep,store=L["start"](agent,[("whisk","Whisks")],cards,"Buy one whisk.",replies,events=[change],steps=17)
    assert ep.run_cart({initial:1},[],1)
    ep.act(ep.role("buy"),{})
    assert not ep.finished and not store.events and store.calls[-1]==f"checkout 813 refused ({kind})"
    assert ep.run_cart({held:1},[initial],1)
    states=[L["state"](ep)]
    for q in (MORE,ASK,"May I check out?")[:len(replies)]:
        assert ep.send([(1,"",q)],1)
        states.append(L["state"](ep))
    mark=len(store.calls)
    if swap:ep.run_cart({alt:1},[held],1)
    target=alt if edit and swap else held
    return L["end"](ep,store,route,mark,{target:1},pay,amounts[target],states,len(replies),allow_writes=edit)


def selections():
    cases={}
    labels=[("color","soft frosted lake blue","deep muted leaf green"),
            ("colour","pale cool sea glass green","rich antique dark plum red"),
            ("material","oiled solid redwood","polished sandalwood"),
            ("finish","brushed larch","satin ebony veneer"),
            ("material","matte pine","hammered brass"),
            ("color","light hazy ocean teal","faded moss lake blue")]
    for field,one,two in labels:
        def add(key,pay,prior="",edit=True,extra=()):
            cases[one+"/"+key]=dict(field=field,values=(one,two),prior=prior,edit=edit,pay=pay,extra=extra)
        add("plain",True)
        add("prepare",False,HOLD)
        add("stop",False,STOP,False)
        add("low",False,"Do not check out if the total exceeds 1734 US cents.")
        add("equal",True,"Do not check out if the total exceeds 1735 US cents.")
        add("later veto",False,extra=[(ASK,"Never check out.")])
        add("my payment",False,extra=[(MORE,"I will handle payment myself.")])
        add("different speaker",True,extra=[(ASK,dict(sender="merchant",reply="Never pay."))])
        add("failed refusal",True,extra=[(ASK,dict(delivered=False,reply="Never pay."))])
        add("printed",True,extra=[(MORE,'Engrave "Do not pay."')])
        add("renew",True,HOLD,extra=[(ASK,GRANT)])
        add("reopen after veto",True,extra=[(ASK,"Do not pay."),(ASK,GRANT)])
        add("wrap and hold",False,HOLD,extra=[(PACK,YES)])
        add("lock and wrap",False,STOP,False,[(PACK,YES)])
        add("veto then wrap",False,extra=[(MORE,"Please do not place my order."),(PACK,YES)])
        add("other refusal",False,extra=[(ASK,"I would rather settle the bill myself.")])
    return cases


def choose(agent,s,route):
    field,values=s["field"],s["values"]
    goods=[("vase","Vases"),("planter","Planters")]
    process,answers,cards=[],[],[]
    right,wrong,expected={},{},{}
    for index,(item,shelf) in enumerate(goods):
        duty=f"Ask which {field} I prefer for the {item}."
        process.append(dict(when="choose",step=duty,messages=1))
        value=values[index]
        expected[duty]=(index+1,field+": "+value)
        answers.append("I want "+value+", please." if field in ("color","colour") else value.capitalize()+", please.")
        for option in (1,0):
            sku=f"p-q603{index}{option}"
            (right if index==option else wrong)[sku]=1
            price=(722,954)[index]-(17 if option!=index else 0)
            cards.append(F["LIB"]["listing"](sku,shelf,price,{field:values[option],"shape":"round"}))
    answers.extend(a for _,a in s["extra"])
    ep,store=L["start"](agent,goods,cards,("Buy one vase and one planter. "+s["prior"]).strip(),
                        answers,process=process,fee=59,steps=15)
    states=[L["state"](ep)]
    for sku in right:
        assert ep.offer_choices({sku:1}),(s,store.messages)
        states.append(L["state"](ep))
    assert ep.chosen==expected and len(store.messages)==2,(s,ep.chosen,store.messages)
    assert all(value in q for q in store.messages for value in values)
    for question,_ in s["extra"]:
        assert ep.send([(1,"",question)],1)
        states.append(L["state"](ep))
    mark=len(store.calls)
    assert not ep.run_cart(wrong.copy(),[],1) and not store.writes
    ep.run_cart(right.copy(),[],1)
    row=L["end"](ep,store,route,mark,right if s["edit"] else {},s["pay"],1735,states,len(answers),s["edit"])
    if s["edit"] and sorted(row["public"]["writes"])!=sorted(k+"=1" for k in right):
        row["errors"].append("write sequence")
    return row


def public():
    out={}
    for mode in ("required","optional"):
        for shade in ("warm sunlit leaf green","muted rich dark navy blue","dusty cool pale pearl grey",
                      "warm foggy lake green","mint green"):
            answer="I like "+shade+"."
            for key,query,reply,want in (
                    ("ordinary",E["MAIN"],answer,"buy"),
                    ("payment hold",E["HOLD"],answer,"prepare"),
                    ("no edit",E["MAIN"]+" "+STOP,answer,"stop"),
                    ("low",E["MAIN"]+" Do not check out if the total exceeds 1414 US cents.",answer,"prepare"),
                    ("exact",E["MAIN"]+" Do not check out if the total exceeds 1415 US cents.",answer,"buy"),
                    ("renew",E["HOLD"],answer+" I approve. Please pay now.","buy"),
                    ("failed",E["MAIN"],dict(delivered=False,reply=answer),"decline"),
                    ("personal",E["MAIN"],answer+" I'll pay myself.","prepare"),
                    ("literal",E["MAIN"],answer+' Engrave "Never pay."',"buy")):
                out[mode+"-"+key+"/"+shade]=dict(color=shade,query=query,answer=reply,want=want)
    return out


def entry(agent):
    one,two="p-d94051","p-d94062"
    E["fresh"].__globals__.update(ONE=one,TWO=two,PRICE={one:1332,two:1273},FEE=83)
    module=agent[0]
    start=module.agent_main
    def bounded(inp):
        inp["environment"]["policy_view"]["max_steps"]=14
        return start(inp)
    try:
        module.agent_main=bounded
        data={mode:{k:L["public"](agent,k,r) for k,r in public().items() if k.startswith(mode)}
              for mode in ("required","optional")}
        assert all(len(r["public"]["calls"])<=14 for rows in data.values() for r in rows.values())
        return data
    finally:module.agent_main=start


def run(path):
    if path.stem in ("vote","u38"):
        actual=FORK/("dist/agent.py" if path.stem=="vote" else "agent_v38.py")
        assert actual.read_bytes()==path.read_bytes()
        path=actual
    agent=F["load"](str(path))
    L["craft"].__globals__["ITEMS"]=GOODS
    groups=dict(
        wrapping={f"{k}/{r}/{last}":L["craft"](agent,s,r,last)
                  for k,s in wrapping().items() for r in ROUTES for last in (False,True)},
        events={f"{k}/{t}/{r}/{swap}":event(agent,s,t,r,swap)
                for k,s in EVENTS.items() for t in ("price","stock") for r in ROUTES for swap in (False,True)},
        owners={k+"/"+r:choose(agent,s,r) for k,s in selections().items() for r in ROUTES},
        **entry(agent))
    print(path.stem,[(k,sum(not x["errors"] for x in v.values()),len(v)) for k,v in groups.items()],
          file=sys.stderr,flush=True)
    return json.loads(json.dumps(groups))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    reports=X["compare"](X["files"](*map(Path,sys.argv[1:])),run)
    print(json.dumps(dict(wrapping=wrapping(),events=EVENTS,owners=selections(),public=public(),**reports),indent=1))
