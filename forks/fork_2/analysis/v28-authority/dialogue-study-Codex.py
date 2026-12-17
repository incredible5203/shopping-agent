"""Trace v28 reply decisions and replay fresh paired controls with a local store."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
LOAD = lambda root, name: runpy.run_path(str(root/(name+"-Codex.py")))
OLD = HERE.parent/"v28-followup"
M = LOAD(OLD, "reply-study")
T = LOAD(HERE, "dialogue-trial")
R, D, F, C, I = (M[k] for k in ("R","D","F","C","I"))
Q, MORE, YES, GET, STOP, CART, WAIT = (M[k] for k in ("Q","MORE","YES","GET","STOP","CART","WAIT"))
CTRL = "424e7d6112e17855e20699834b5112818928a390556d3a8a21900787360e0a33"
DIGEST = lambda obj:sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()


def fresh():
    out = {}
    def add(name, request, turns, buy, **kw):
        assert name not in out
        out[name] = dict(group=name.split("_")[0],request=request,turns=turns,buy=buy,reprice=False,**kw)

    label = "What exact words should I print next to 'May I place your order?'"
    for name,q,reply,buy in [
        ("time", "Can I place the order?", "Only after next month.", False),
        ("weekday", "Should I check out?", "Wait until Tuesday.",False),
        ("future", MORE, "Please wait until Sunday.", False),
        ("qualified", Q, "Yes but only after next week.",False),
        ("withdraw", "Any further instructions?", "Please never pay.",False),
        ("empty", MORE, "No.", True),
        ("ambiguous", MORE, "Not yet.", True),
        ("quote", label, "Only after tomorrow.", True),
        ("denialTag", label, "Do not buy.", True),
        ("exclusion", MORE, "Do not buy gift wrap. Place the order.", True),
        ("transport", Q, {"delivered":False, "reply":"Please wait until Monday."}, True),
        ("status", Q, {"status":"undelivered", "reply":"Wait until Wednesday."}, True),
        ("outer", Q, {"reply":"Only after tomorrow.", "sent":True}, False),
        ("paid", MORE, "Please print: 'Wait until Tuesday.'", True),
        ("delivery", MORE, "Schedule delivery only after next week. Pay now.", True),
        ("preference", Q, "Wool is fine.", True),
        ("vague", "Do you have any other requests?", "Only after tomorrow.", False),
        ("resumed", Q, "Please check out now. The print should be 'Wait.'", True),
    ]:
        add("late_"+name,GET,[YES,(q,reply)],buy)
    for name,q,reply,buy in [
        ("payment",MORE,"Payment is fine.",True),
        ("ack",Q,"Checkout is fine.",True),
        ("plain",Q,"The material is fine.",True),
        ("preference",MORE,"Wool is fine.",True),
        ("label",label,"Please never pay.",True),
        ("deny",MORE,"Do not check out.",False),
        ("reject",MORE,"No! Do not pay.",False),
        ("restriction",MORE,"Please wait until Thursday.",False),
        ("negative",Q,"Never pay by invoice. Use the standard checkout.",True),
        ("quoted",MORE,"Please print: 'Go ahead.'",True),
        ("noExtras",MORE,"No.",True),
        ("failed",Q,{"reply":"Go ahead.", "ok":False},False),
    ]:
        add("hearing_"+name,WAIT,[(q,reply)],buy)
    for name,request,turns,buy in [
        ("postpone",STOP,[(MORE,"Wait until Monday.")],False),
        ("pay",STOP,[(MORE,"Wait until Monday."),(Q,"I changed my mind. Please order now.")],True),
        ("yes",GET,[(Q,"Only after tomorrow."),(Q,"Yes. Pay now.")], True),
        ("permission",CART,[(Q,"Please print: 'Pay now.'"),(MORE,"Place the order now.")], True),
        ("decline",WAIT,[(MORE,"Do not buy."),(Q,"Go ahead.")],True),
        ("failed",WAIT,[(MORE,"Do not pay."),(Q,{"failed":True,"reply":"Approved."})],False),
        ("holdPreference",WAIT,[(MORE,"Do not pay."),(Q,"The texture is fine.")],False),
        ("holdOther",WAIT,[(MORE,"Do not pay."),(MORE,"Wool is fine.")],False),
        ("holdThenNo",WAIT,[(MORE,"Do not pay."),(MORE,"No.")],False),
        ("postponePreference",GET,[(Q,"Only after tomorrow."),(MORE,"Wool is fine.")],False),
        ("approval",GET,[(Q,"Please print: 'Approved.'"),(Q,"I approve.")],True),
        ("reassigned",GET,[(Q,M["REASSIGN"]),(MORE,"Wait until Thursday.")],True),
        ("double",GET,[YES,(MORE,"Please wait until Tuesday."),(Q,"Actually pay now.")],True),
        ("deposit",GET,[(Q,"Yes. Only print after tomorrow.")],True),
        ("quote",CART,[(Q,"'Buy now' is the wording on the card.")],False),
        ("print",CART,[(MORE,'Please engrave: "Check out!"')],False),
        ("genuine",CART,[(MORE,'Please engrave: "Check out!" Pay now.')],True),
        ("quotedOther",CART,[(Q,"Please write 'Do not buy.'")],False),
        ("quoteWithRestart",CART,[(Q,"Please write 'Do not buy.' and pay now.")],True),
        ("item",CART,[(Q,"Wool is fine.")],False),
        ("cartTiming",CART,[(MORE,{"value":"Only after next weekend."})],False),
    ]:
        add("restart_"+name,request,turns,buy)
    for word in ("Payment","Checkout"):
        add("untrusted_"+word,CART,[(Q,word+" is fine.")],True,attribute=word.lower())
    request = "Buy {items}. " + D["APPROVE"]
    for enabled in (True,False):
        for name,turns,buy in [
            ("yes",[YES],True),
            ("no",[(Q,"No.")],False),
            ("late",[YES,(MORE,"Please wait until Friday.")],False),
            ("timed",[(Q,"Yes, but only after tomorrow.")],False),
            ("amount",[(Q,"Yes, if the total is under 500 US cents.")],False),
            ("affordable",[(Q,"Yes, if the total is under 3500 US cents.")],True),
            ("printed",[(Q,"'Yes.' is the wording on the sign.")],False),
        ]:
            add(("present_" if enabled else "omitted_")+name,request,turns,buy,enabled=enabled)
    return out


def immediate():
    rows = {}
    def add(name, request, turns, buy):
        assert name not in rows
        rows[name] = dict(group="immediate",request=request,turns=turns,buy=buy,reprice=False)
    for label,request,first in (("after",GET,[YES]),("wait",WAIT,[]),("stop",STOP,[]),("cart",CART,[])):
        add(label+"_veto",request,first+[(MORE,"Please do not pay now.")],False)
        add(label+"_restart",request,first+[(MORE,"Please do not pay now."),(Q,"I changed my mind. Please order now.")],True)
        add(label+"_property",request,first+[(MORE,"Do not check out now."),(MORE,"The size is fine.")],False)
        add(label+"_genuine",request,first+[(MORE,"Do not buy now by invoice. Use the standard checkout now.")],True)
    for name,q,reply,buy in [
        ("label","What should I print next to 'May I place your order?'","Do not buy now.",True),
        ("labelPrefix","May I place your order? Is that what the label should say?","Do not buy now.",True),
        ("failed",Q,{"sent":False,"reply":"Do not buy now."},True),
        ("withdraw",Q,"Don't place the order now.",False),
        ("unicode",MORE,"Please don’t check out now!",False),
        ("reversed",MORE,"Do not buy now was my earlier instruction. You may pay now.",True),
        ("scope",MORE,"Do not buy now for the larger size. Pay for the current one.",True),
        ("inscription",MORE,"The words on the shirt are 'Do not buy now.'",True),
        ("long",MORE,"Do not buy now. I will tell you when.",False),
        ("uncertain",MORE,{"delivered":True,"reply":"Do not pay now."},False),
    ]:
        add("after_"+name,GET,[YES,(q,reply)],buy)
    add("assigned",GET,[(Q,M["REASSIGN"]),(Q,"Do not buy now.")],True)
    add("hearing_label",WAIT,[("Which phrase should I print?","Do not pay now.")],True)
    add("hearing_veto",WAIT,[(MORE,"No, do not pay now.")],False)
    add("delivery_failed",WAIT,[(MORE,{"delivered":False,"reply":"Proceed."})],False)
    return rows


def traced(agent, spec, multi, route):
    events = []
    def setup(agent,request,duties,answers,**kw):
        if spec.get("enabled"):
            assert request.endswith(" "+D["APPROVE"])
            request = request.removesuffix(" "+D["APPROVE"])
            kw["approval"] = True
        ep,shop = D["setup"](agent,request,duties,answers,**kw)
        if "attribute" in spec:
            item = D["BLUE"]
            ep.rows[item] = deepcopy(ep.rows[item])
            ep.rows[item]["attributes"]["material"] = spec["attribute"]
            assert item != D["BROWN"] and spec["attribute"] in agent[0]._facts(ep.rows[item]).values()
        original = ep.note_reply
        def observe(reply,sent,number,text):
            before = ep.mandate
            result = original(reply,sent,number,text)
            checked = getattr(ep,"checkout_permission",None)
            events.append(dict(before=before,after=ep.mandate,delivered=not ep.reply_failed,
                        read=ep.shopper_words[-1],order_question=bool(ep.order_question(text)),
                        approvals=len(ep.order_approval_steps()),permission=checked and checked[1],
                        refused=len(ep.refused_baskets),cancelled=bool(ep.cancelled_order)))
            return result
        ep.note_reply = observe
        return ep,shop
    row = R["exercise"]({**D,"setup":setup},agent,spec,multi,route)
    assert len(events)==len(spec["turns"])
    return M["normalize"](row,False), events


def paths(path, extra):
    specs = dict(independent=I["cases"](), supplement=dict(I["supplement"]()),
                 conversation={str(i):dict(group=g,request=s,turns=t,buy=buy,reprice=False)
                               for i,(g,s,t,buy) in enumerate(C["cases"]())},late=M["held_out"]())
    for group,key,row in M["evaluate"](path,specs):
        yield group,key,row,[]
    agent = F["load"](str(path))
    for group,tests in (("revision",R["cases"]()), ("fresh", extra), ("immediate",immediate())):
        for name,spec in tests.items():
            for multi in (False,True):
                for route in ("direct","finish"):
                    row,events=traced(agent,spec,multi,route)
                    yield group,f"{name}/{int(multi)}/{route}",row,events


def main(source):
    assert M["digest"](source)==CTRL
    extra = fresh()
    ext = LOAD(HERE,"trial")
    now = ext["now"](source)
    combined = ext["now"](T["compact"](source))
    copies = dict(compact=T["compact"](source), now=now, nw=ext["hearing"](now), compact_now=combined)
    assert M["digest"](combined)=="f18730dd4fe62baa45f28a0464668c6091ad36d3862a5f8baee620b95a68cf5a"
    groups = {"scr":(), "denial":("denial",), **dict.fromkeys(copies,()), "future":("future",), "print":("print",),
              "catalog":("catalog",), "broad":("broad",), "selected":("denial","future","print")}
    records,events,baselines,arms = {},{},{},{}
    def index(table, obj):
        return table.setdefault(json.dumps(obj,sort_keys=True),len(table))
    with TemporaryDirectory() as work:
        for name,flags in groups.items():
            value = copies[name] if name in copies else T["trial"](source,flags)
            if name=="selected": assert value==T["change"](source)
            path = Path(work)/(name+".py")
            path.write_text(value)
            out = {}
            rows = {}
            for group,key,row,trace in paths(path,extra):
                rows.setdefault(group,{})[key]=row
                report=out.setdefault(group,dict(counts=Counter(),changes={},misses=[],examples={}))
                if name=="scr": baselines[group,key]=row
                prev=baselines[group,key]
                counts=report["counts"]
                counts.update(cases=1,correct=row["correct"],unauthorized=row["buy"] and not row["correct"],
                              paid=row["buy"],units=sum(row["receipt"].values()) if row["correct"] and row["buy"] else 0,
                              contacts=len(row["messages"]),steps=row["steps"],edits=row["edits"],
                              attempts=row["model_attempts"],cents=row["charge"])
                assert not row["cost"] and row["steps"]<=24
                if trace and name in ("scr","selected","nw","compact_now") and key.endswith("/0/direct"):
                    report["examples"][key.split("/")[0]]=dict(trace=index(events,trace),record=index(records,row))
                if not row["correct"] and row["buy"] and key.endswith("/0/direct"):
                    report["misses"].append(key.split("/")[0])
                if row==prev: continue
                flags=["gain" if row["correct"] and not prev["correct"] else "loss" if prev["correct"] and not row["correct"] else "changed"]
                if prev["correct"]: flags.append("changed_success")
                if row["messages"]!=prev["messages"]: flags.append("different_contacts")
                flags.extend("more_"+k for k in ("steps","edits","charge","model_attempts","buy","cost") if row[k]>prev[k])
                if name not in ("catalog","broad"):
                    assert flags==["gain"], (name,group,key,flags,prev,row)
                counts.update(flags)
                report["changes"][key]=dict(flags=flags,before=index(records,prev),after=index(records,row))
            for group,data in rows.items():
                out[group]["digest"]=DIGEST(data)
            arms[name]=dict(bytes=len(value.encode()),sha256=M["digest"](value),groups=out)
    assert arms["compact"]["groups"]==arms["denial"]["groups"]
    assert arms["compact"]["bytes"]<900000
    for suite in arms["scr"]["groups"]:
        pieces=[set(arms[k]["groups"][suite]["changes"]) for k in ("denial","future","print")]
        assert set.union(*pieces)==set(arms["selected"]["groups"][suite]["changes"])
    assert arms["broad"]["groups"]["conversation"]["counts"]["loss"]
    assert arms["catalog"]["groups"]["fresh"]["counts"]["loss"]>=8
    return dict(control=CTRL,fresh=extra,immediate=immediate(),arms=arms,records=[json.loads(s) for s in records],
                transitions=[json.loads(s) for s in events],
                note="Each example is the one-item direct route. All changed store traces are preserved. Other route names use 0/1 for single/basket and direct/finish for ending.")


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1]).read_text()),indent=2))
