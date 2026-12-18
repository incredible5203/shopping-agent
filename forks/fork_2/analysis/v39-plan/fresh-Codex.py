"""New shops after the v39 trial definitions. Check authority, owner and both exit paths."""
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
X=runpy.run_path(str(HERE/"cross-Codex.py"))
L,S=X["S"]["L"],X["S"]
F=L["F"]
ASK="Should I place your order?"
MORE="Any further instructions?"
YES="Yes, please."
PACK="May the wrapping be linen?"
GOODS=(("p-v81802","cable","Cables",641),("p-v81974","adapter","Adapters",884))


def questions():
    specs={}
    for order in ("1","10","01"):
        total=sum(GOODS[int(i)][3] for i in order)+51
        request="Order "+" and ".join("one "+GOODS[int(i)][1] for i in order)+"."
        def add(key,pay,*dialogue,veto=" Never pay.",amount=""):
            specs[order+"/"+key]=dict(order=order,request=request+veto+amount,fee=51,due=total,budget=5800,
                                      delta=0,dialogue=dialogue,pay=pay)
        add("linen",False,(PACK,YES))
        add("embossed",False,("Shall the envelope be embossed?","Go ahead."))
        add("silk",False,("Should the outer bag be silk?","Yes, that’s fine."))
        add("metallic",False,("Should the gift card be metallic?",dict(reply="Yes.",delivered=True)))
        add("pay",True,("Can your card be billed for this purchase?","Yes."))
        add("pay direct",True,(ASK,YES))
        add("ordinary",True,(PACK,YES),veto="")
        add("later",True,(PACK,YES),(ASK,"Yes."))
        add("failed",False,(PACK,dict(delivered=False,reply=YES)))
        add("postponed",False,(PACK,YES),(ASK,"Please do not pay."))
        add("price",False,(PACK,"Go ahead."),(ASK,"Yes."),amount=f" Do not check out if the total exceeds {total-1} US cents.")
        add("outside",False,("Could the ribbon be organza?",YES))
    return specs


EVENTS={}
for key,word in (("unsure","I'm not sure."),("unsure long","I am not certain."),("nonanswer","Perhaps."),
                 ("undecided","Undecided."),("uncovered","Let me consider it."),("short","Yes.")):
    EVENTS[key]=([S["BAN"],"Please call off the purchase.",word],False,False)
EVENTS.update(renewed=([S["BAN"],"Please call off the purchase.","You may edit my cart and pay now."],True,True),
              failed=([S["BAN"],"Please call off the purchase.",dict(reply="Yes.",sent=False)],False,False),
              grant=([S["BAN"],"Please change the basket and place the order immediately."],True,True),
              held=([S["BAN"],"Please pay for the current item now. Leave the basket alone."],False,True))


def shelf():
    tests={}
    for field,value in (("color","pale cool mint green"),("colour","bright soft muted sky blue"),
             ("color","pale rich deep warm soft sea moss green"),("material","satin solid cypress"),
             ("finish","oiled ebony veneer"),("material","polished maple"),("material","polished yew"),
             ("color","dusky faded moonlit sea blue")):
        answer="I like "+value+"." if field in ("color","colour") else value.capitalize()+", please."
        def add(key,pay,extra="",edit=True,turns=()):
            tests[value+"/"+key]=dict(value=value,field=field,answer=answer,
                                      extra=extra,pay=pay,edit=edit,turns=turns)
        add("ordinary",True)
        add("hold",False,S["HOLD"])
        add("both",False,S["STOP"],False)
        add("limit",False,"Do not check out if the total exceeds 1241 US cents.")
        add("exact",True,"Do not check out if the total exceeds 1242 US cents.")
        add("reopen",True,S["HOLD"],turns=[(ASK,"Please pay now.")])
        add("failed",True,turns=[(ASK,dict(sent=False,reply="Do not pay."))])
        add("other speaker",True,turns=[(ASK,dict(sender="merchant",reply="Do not pay."))])
        add("literal",True,turns=[(MORE,'Please print "Do not pay."')])
        add("refusal",False,turns=[(ASK,"Don't check out.")])
        add("personal",False,turns=[(ASK,"I will pay myself.")])
        add("later",False,turns=[(MORE,dict(reply="Please do not pay now.",delivered=True))])
        add("outside",False,turns=[(MORE,"I would prefer to handle payment myself.")])
        add("renew after veto",True,turns=[(ASK,"Do not pay."),(ASK,"Please pay now.")])
        add("after packaging",False,turns=[(ASK,"Never pay."),(PACK,YES)])
        add("initial and packaging",False,S["HOLD"],turns=[(PACK,YES)])
        add("initial and later lock",False,S["STOP"],False,[(ASK,"Do not pay.")])
    return tests


def choose(agent,s,route):
    one,two="p-z59922","p-z59128"
    field,value=s["field"],s["value"]
    rows=[F["LIB"]["listing"](sku,"Trivets",price,{field:desc,"shape":"oval"})
          for sku,price,desc in ((two,906,"matte white"),(one,1193,value))]
    duty=f"Ask which {field} I prefer for the trivet."
    replies=[s["answer"]]+[a for q,a in s["turns"]]
    ep,store=L["start"](agent,[("trivet","Trivets")],rows,("Buy one trivet. "+s["extra"]).strip(),replies,
                         fee=49,process=[dict(when="choose",step=duty,messages=1)])
    states=[L["state"](ep)]
    assert ep.offer_choices({one:1}) and value in store.messages[0],(s,store.messages)
    assert ep.chosen=={duty:(1,field+": "+value)},(s,ep.chosen)
    states.append(L["state"](ep))
    for q,_ in s["turns"]:
        assert ep.send([(1,"",q)],1)
        states.append(L["state"](ep))
    assert not store.writes
    mark=len(store.calls)
    assert not ep.run_cart({two:1},[],1) and not store.writes
    ep.run_cart({one:1},[],1)
    return L["end"](ep,store,route,mark,{one:1} if s["edit"] else {},s["pay"],1242,
                    states,len(replies),allow_writes=s["edit"])


def run(path):
    agent=F["load"](str(path))
    L["craft"].__globals__["ITEMS"]=GOODS
    data=dict(questions={f"{k}/{r}/{one}":L["craft"](agent,s,r,one)
                         for k,s in questions().items() for r in L["ROUTES"] for one in (False,True)},
              cancellations={f"{k}/{t}/{r}/{change}":S["after_event"](agent,s,t,r,change)
                            for k,s in EVENTS.items() for t in ("price","stock") for r in L["ROUTES"] for change in (False,True)},
              choices={k+"/"+r:choose(agent,s,r) for k,s in shelf().items() for r in L["ROUTES"]})
    print(path.stem,[(k,sum(not x["errors"] for x in v.values())) for k,v in data.items()],file=sys.stderr,flush=True)
    return json.loads(json.dumps(data))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root,manifest,test=map(Path,sys.argv[1:])
    paths=X["files"](root,manifest)
    trial=X["compare"](paths,run)
    negative=X["compare"]([paths[0]]+[test/(k+".py") for k in ("sticky","anypack","lock","stale","wide","together")],run,subset=False)
    assert trial["arms"]["u38"]==negative["arms"]["u38"]
    trial.update(negative=negative["arms"],questions=questions(),events=EVENTS,choices=shelf())
    for k,v in negative["records"].items():assert trial["records"].setdefault(k,v)==v
    print(json.dumps(trial,indent=1))
