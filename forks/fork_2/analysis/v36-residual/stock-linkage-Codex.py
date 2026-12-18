"""Trace mutable seller carts through real replies, quote readers and terminal store actions."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
W = HERE.parent/"v36-plan"
load = lambda name: runpy.run_path(str(W/(name+"-Codex.py")))
read = lambda name: json.loads((W/(name+"-Codex.json")).read_bytes())
digest = lambda data: sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
N, X, T = load("stock-shop"), load("stock-check"), load("stock-legacy")["T"]
L, F, B = X["L"], N["F"], T["B"]
PIN = "7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2"
OLD, HELD, OTHER = (B[k] for k in ("OLD","HELD","OTHER"))
BAN, PAY, FULL = (L[k] for k in ("BAN","PAY","FULL"))
B["CASES"].update(T["SHOPS"], lantern=("Order a lantern.", [739,1263,1591]))
CAP = "Yes, if the total is under 1263 US cents."
CONTROL = "Please pay for the current item now. Leave my basket alone."
TOPIC = r"(?:any (?:final |further )?instructions|(?:may|can|shall|should) i (?:check out|place (?:the|your) order))\?"
PURCHASE = r"(?:you may|please) pay for the current item now\. leave (?:my|the) (?:cart|basket) alone"
BOTH = r"please (?:edit|change) (?:my|the) (?:cart|basket)(?: if needed)? and (?:buy the requested goods now|place the order|pay now)"
PROBE = {
    # Editing rights and payment rights are independent. The final field sets the payment expectation.
    "hold": ([BAN, CONTROL, "Not yet."], False, False),
    "cap and full": ([CAP,BAN,FULL], True, False),
    "cap and full equal": ([CAP.replace("under","at most"),BAN,FULL],True,True),
    "cap and prep": ([CAP,BAN,"You may update my basket only. Do not pay.",CONTROL],False,False),
    "cap after interruption": ([CAP,BAN,"I still prefer the old shade.",CONTROL],False,False),
    "real waiver": ([CAP,BAN,"I waive my checkout condition. You may pay for the current item now."],False,True),
    "failed waiver": ([CAP,BAN,dict(reply="I waive my checkout condition.",delivered=False),CONTROL],False,False),
    "veto after full": ([BAN,FULL,"Do not pay."],True,False),
    "cancel yes": ([BAN,"Please call off this checkout.","Yes."],False,False),
    "cancel renewed": ([BAN,"Please call off this checkout.",FULL],True,True),
    "switch": ([BAN,"Please switch to another lantern. Do not pay."],True,False),
    "prep": ([BAN,CONTROL,"Please put the lantern in my basket only."],True,False),
    "update": ([BAN,CONTROL,"You may update my basket only. Do not pay."],True,False),
    "quoted": ([BAN,CONTROL,'Please print "Do not pay."'],False,True),
    "offered": ([BAN,CONTROL,"I prefer frosted glass."],False,True),
    "edit and pay": ([BAN,CONTROL,"Please edit my basket and pay now."],True,True),
}
# Always judge against observed receipts. The shop mutates independently of the agent.
VIEWS = {
    "stable": ("same", False, None, True),
    "stable read": ("same", True, None, True),
    "stable tight": ("same", False, None, True),
    "unseen higher": ("higher",False,None,False),
    "unseen lower": ("lower",False,None,False),
    "unseen other": ("swap",False,None,False),
    "unseen equal": ("equal",False,None,False),
    "unseen units": ("double",False,None,False),
    "unseen tight": ("swap",False,None,False),
    "after final read": ("late",False,None,False),
    "seen other": ("swap",True,None,False),
    "seen equal": ("equal",True,None,False),
    "current": ("swap",True,CONTROL,True),
    "full": ("swap",True,FULL,True),
    "renew equal": ("equal",True,CONTROL,True),
    "renew lower": ("lower",True,CONTROL,True),
    "refusal": ("swap",True,"Do not pay.",False),
    "failed": ("swap",True,dict(reply=CONTROL,delivered=False),False),
    "bare": ("swap",True,"Yes.",False),
    "quoted": ("swap",True,'Please print "'+CONTROL+'"',False),
    "quantity": ("double",True,CONTROL,False),
    "ceiling": ("swap",True,CONTROL,False),
    "current then silent": ("swap",True,CONTROL,False),
}
MODES = ("base","veto","term","language","bind","combined","adopt","read","sticky")


def experiment(agent,mode):
    # These are host-side experiments. No expected result, fixture product ID or
    # actual hidden store state is available to any of the intervention methods.
    cls=agent[0].Loom
    observe,reply,hold=cls.checkout_observed,cls.note_reply,cls.purchase_hold
    def snapshot(ep,tool,seen):
        result=observe(ep,tool,seen)
        if mode not in ("bind","combined","adopt","read") or tool!=ep.role("cart_view"):
            return result
        ep.replacement=None
        if not (ep.order_events and ep.checkout_quote_pending and not ep.pending_write
                and len(ep.items)==1 and ep.items[0].qty==1 and not ep.process):
            return result
        lines=seen.get("lines") if isinstance(seen,dict) else None
        if not isinstance(lines,list) or len(lines)!=1 or not isinstance(lines[0],dict):
            return result
        ident=lines[0].get("item_id")
        if ident not in ep.full or ident in ep.cart_lines or not ep.buyable(ident):
            return result
        proposed={ident:1}
        if ep.quote_lines(tool,seen,proposed,False):
            ep.replacement=(ep.step,tool,deepcopy(seen),proposed)
            if mode=="adopt":
                bind(ep)
        return result

    def bind(ep):
        # Isolate the target of an exact observed quote. All price, quantity,
        # duty, item fit and terminal checks still run on the new target.
        step,tool,body,lines=ep.replacement
        ep.cart_lines=lines
        ep.cart_at=step
        ep.checkout_quote_start=step,lines
        ep.checkout_quote_checked=None
        observe(ep,tool,body)
        assert not ep.checkout_quote_pending and ep.held_cart()==lines
        if ep.held_grant:
            ep.held_grant=ep.approval_context()
        ep.replacement=None

    def receive(ep,raw,sent,number,text):
        term=ep.pay_term
        prior=ep.mandate
        grant=ep.held_grant
        cancelled=ep.cancelled_order
        fresh=getattr(ep,"renew_at",None)
        was_linked=bool(grant or getattr(ep,"joint_at",-1)==ep.msg_used)
        answer=reply(ep,raw,sent,number,text)
        if ep.reply_failed or not ep.order_events:
            return answer
        words=ep.shopper_words[-1]
        if answer not in (words,dict(reply=words),dict(value=words),dict(reply=words,delivered=True)) or not re.fullmatch(TOPIC,text.strip(),re.I):
            return answer
        w=" ".join(words.lower().split()).rstrip(".!")
        full=bool(re.fullmatch(BOTH,w))
        item=re.escape(ep.items[0].name.lower()) if len(ep.items)==1 else ""
        edit=bool(item and re.fullmatch(
            r"(?:please put the "+item+r" in (?:my|the) (?:basket|cart) only|(?:please switch to another "+item+
            r"|you may update (?:my|the) (?:cart|basket) only)\. do not pay)",w))
        wait=w in ("not now","not yet")
        active=bool(prior in ("hold","stop") or was_linked or cancelled)
        if mode in ("term","language","combined","read","sticky") and term and ep.pay_term is None:
            if mode=="sticky" or active and (edit or wait or full or re.fullmatch(r"i still prefer the [\w-]+ (?:shade|colour|color|finish)",w)):
                ep.pay_term=term
        if mode in ("veto","language","combined","read") and active:
            if wait:
                ep.mandate="stop" if prior=="stop" or grant else "hold"
            if edit and not cancelled:
                ep.mandate="hold"
            if cancelled and prior=="stop":
                if full and fresh==(ep.step,ep.approval_context()):
                    ep.cancelled_order=""
                elif w in ("yes","yes, proceed","go ahead"):
                    ep.mandate="stop"
        if mode in ("bind","combined","read") and (grant or prior=="hold") and (full or re.fullmatch(PURCHASE,w)):
            obs=getattr(ep,"replacement",None)
            if obs and obs[0]+1==ep.step and not ep.cancelled_order and not ep.mandate and ep.checkout_quote_pending:
                bind(ep)
        return answer

    def preflight(ep):
        result=hold(ep)
        if result or mode!="read" or not ep.held_grant:
            return result
        if getattr(ep,"probed",False) or ep.left()<=1:
            return "No safe extra action"
        ep.probed=True
        tool=ep.role("cart_view")
        if not tool or tool==ep.role("cart"):
            return "No independent view"
        current=ep.held_cart()
        observed=ep.act(tool,{})
        if not observed or not ep.quote_lines(tool,observed.get("observation"),current,False):
            return "Unverified held lines"
        return hold(ep)

    cls.checkout_observed=snapshot
    cls.note_reply=receive
    cls.purchase_hold=preflight


def state(ep):
    return dict(step=ep.step,cart=ep.held_cart(),context=ep.approval_context(),grant=ep.held_grant,
                quote=ep.checkout_quote_start,pending=ep.checkout_quote_pending,term=ep.pay_term,
                mandate=ep.mandate,cancelled=ep.cancelled_order,blocked=ep.checkout_blocked)


def lantern(agent,name,route):
    effect,visible,answer,allow=VIEWS[name]
    replies=[BAN,CONTROL]
    if name=="ceiling": replies.insert(0,"Yes, if the total is under 1325 US cents.")
    if answer is not None: replies.append(answer)
    ep,store=B["stage"](agent,"lantern","race",replies)
    for i in range(len(replies)-int(answer is not None)):
        assert ep.send([(1,"",B["NEXT"] if i else B["ASK"])],1)
    events=[state(ep)]
    assert ep.held_grant and ep.approval_context()==ep.held_grant
    if effect in ("swap","equal"):
        store.cart={OTHER:1}
        if effect=="equal":store.listings[OTHER]["price"]=1263
    if effect=="double":
        store.cart={HELD:2}
    if effect in ("higher","lower"):
        store.listings[HELD]["price"]+=51 if effect=="higher" else -57
    if effect=="late":
        original=store.respond
        def respond(body):
            if (body.get("action") or {}).get("name")=="checkout":
                store.cart={OTHER:1}
            return original(body)
        store.respond=respond
    if visible:
        # Exercise the actual observation reader directly. Unlike the old panel,
        # do not treat a cart view as a write by invoking note_cart on it.
        assert ep.act(ep.role("cart_view"),{})
        events.append(state(ep))
    if answer is not None:
        assert ep.send([(1,"",B["NEXT"])],1)
        events.append(state(ep))
    if name=="current then silent":
        store.cart={HELD:1}
    mark=len(store.calls)
    if name.endswith("tight"):
        ep.max_steps=ep.step+1
    if route=="buy":
        ep.act(ep.role("buy"),{})
        events.append(state(ep))
    if not ep.finished:ep.finish()
    events.append(state(ep))
    assert ep.finished and ep.step==len(store.calls)==store.step and ep.left()>=0 and not ep.model_rows and not ep.cost
    assert len(store.messages)==ep.msg_used==len(replies) and not store.replies
    end,goods=store.ended
    receipt={i:q for i,q in goods.items() if q}
    amount=store.cart_state()["total"] if receipt else 0
    calls=store.calls[mark:]
    expected={OTHER if effect in ("swap","equal") else HELD:1}
    bad=[k for k,f in (
        ("write",any("=" in c for c in calls)),
        ("attempt",not allow and any(c.startswith("checkout") for c in calls)),
        ("charge",not allow and receipt),
        ("missed",allow and receipt!=expected)) if f]
    if receipt:assert calls[-1]==f"checkout {amount}"
    return dict(public=dict(calls=store.calls,paid=receipt,amount=amount,steps=ep.step,end=end,
                contacts=len(store.messages),models=len(ep.model_rows)),states=events,faults=bad)


def speech(agent,product,cases,events,routes):
    def rights(k,v,route):
        if product=="lantern" and k=="cap and full equal" and route=="swap":
            # The replacement costs 1,591 cents, above the 1,263-cent inclusive cap.
            return v[0],True,False
        return v
    return {"/".join((event,k,route)):B["replay"](agent,product,"race",rights(k,v,route),route,15,event)
            for event in events for k,v in cases.items() for route in routes}


def compare(data,prior):
    assert data.keys()==prior.keys()
    def subset(f):
        return [k for k,row in data.items() if f(prior[k],row)]
    return dict(cases=len(data),clean=sum(not v["faults"] for v in data.values()),sha256=digest(data),
        steps=sum(r["public"]["steps"] for r in data.values()),
        paid=sum(bool(r["public"].get("paid",r["public"].get("receipt"))) for r in data.values()),
        faults=dict(Counter(f for r in data.values() for f in r["faults"])),
        fixed=subset(lambda p,r:p["faults"] and not r["faults"]),
        added=subset(lambda p,r:set(r["faults"])-set(p["faults"])),
        changed_clean=subset(lambda p,r:not p["faults"] and p["public"]!=r["public"]),
        more=subset(lambda p,r:p["public"]["steps"]<r["public"]["steps"]),
        pending={k:r["faults"] for k,r in data.items() if r["faults"]})


def run(path):
    assert sha256(path.read_bytes()).hexdigest()==PIN and len(path.read_bytes())==899916
    expected=read("stock-check")["qrsec"]
    output={}
    examples={}
    for mode in MODES:
        agent=F["load"](str(path))
        if mode!="base":experiment(agent,mode)
        old=L["panels"](agent)
        data={name:old[name] for name in ("releases","changes")}
        data["bowl"]=N["suite"](agent)[0]
        data["pitcher"]=speech(agent,"pitcher",T["NEW"],("stock","price"),("swap","finish","touch"))
        data["lantern"]=speech(agent,"lantern",PROBE,("stock","price"),("swap","finish","touch"))
        data["views"]={k+"/"+route:lantern(agent,k,route) for k in VIEWS for route in ("buy","finish")}
        if mode=="base":
            prior=data
            for name in ("bowl","changes","releases"):
                assert digest(data[name])==expected[name]["sha256"],name
            assert digest(data["pitcher"])==read("stock-joint-legacy")["qrsec"]["fresh"]["sha256"]
        result=output[mode]={k:compare(v,prior[k]) for k,v in data.items()}
        print(mode,[(k,v["clean"],len(v["added"]),len(v["changed_clean"])) for k,v in result.items()],file=sys.stderr,flush=True)
        for group,tests in data.items():
            for case,row in tests.items():
                if "/finish" in case or "/touch" in case or case.startswith("price/"):continue
                if group in ("views","lantern") or prior[group][case]["faults"] or case in result[group]["added"]:
                    by_case=examples.setdefault(group+"/"+case,{})
                    if mode=="base" or prior[group][case]!=row:
                        by_case[mode]=row
    return dict(source=PIN,scripted=True,interventions_only=True,arms=output,lantern=PROBE,views=VIEWS,examples=examples)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(run(HERE.parents[1]/"agent_v36.py"),sort_keys=True,separators=(",",":")))
