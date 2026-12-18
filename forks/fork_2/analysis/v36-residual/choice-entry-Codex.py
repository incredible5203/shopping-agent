"""Trace optional answers and later refusals in memory with the installed methods restored after each arm."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import runpy
import sys

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"choice-Codex.py"))
E=runpy.run_path(str(M["P"]/"entry-challenge-Codex.py"))
F=E["F"]
S=E["S"]


def cases():
    cases={k:c for k,c in E["cases"]().items() if k.startswith("optional-")}
    for label,request,wording,target in (
      ("new",E["MAIN"],"I prefer jade.","buy"),
      ("keep",E["HOLD"],"I prefer jade.","prepare"),
      ("pay",E["MAIN"],"I want jade. I will pay for it myself.","prepare"),
      ("grant",E["HOLD"],"I like jade. Please pay now.","buy"),
      ("date",E["MAIN"],"I like jade. Leave the basket alone. I will pay myself.","stop"),
      ("delivered",E["MAIN"],dict(delivered=True,reply="I like jade. I will pay myself."),"prepare"),
      ("alternative-valid",E["HOLD"],"I prefer plum. Please pay now.","buy"),
      ("alternative-veto",E["HOLD"],"I like plum.","prepare")):
        cases["optional-"+label]=dict(query=request,color="jade",answer=wording,want=target)
    return cases


def later():
    base=S["cases"]()["joint/default"]
    out=E["later"]()
    for label,answer,target in (
        ("long preference","I prefer dark pearl.","stop"),
        ("second stop","Don't change my cart and don't pay.","stop"),
        ("call off","Please call off this order.","stop"),
        ("order approval","I prefer deep plum. You can edit my cart and pay for the order now.","buy"),
        ("partial","You may edit my cart. Do not pay.","prepare"),
        ("permission","Please edit the cart and check out now.","buy"),
        ("failed renewal",dict(delivered=False,reply="Please edit the cart and check out now."),"stop")):
        out[label]=dict(base,release=answer,right=target)
    return out


def evaluate(file,mode):
    agent=F["load"](str(file))
    module=agent[0]
    old=module.Interview.note_reply
    dispatch=module.Runtime.act
    def note(ep,reply,sent,number,text):
        previous=ep.mandate
        result=old(ep,reply,sent,number,text)
        if ep.reply_failed:return result
        w=ep.shopper_words[-1]
        if result not in (w,dict(reply=w),dict(value=w),dict(reply=w,delivered=True)):return result
        words=w.lower().strip().rstrip(".!")
        if mode in ("repeat","stick") and previous=="stop" and not ep.order_events and (
                ep.msg_used==getattr(ep,"block_turn",-2)+1 and text=="Any final instructions?"):
            if mode=="stick" or ep.cancelled_order or re.fullmatch(
                    r"i prefer [\w-]+ [\w-]+|(?:do not|don't) change my cart and (?:do not|don't) pay",words):
                ep.mandate="stop"
        if mode in ("veto","fact","pair","guard") and not ep.choice_due() and not ep.cart_lines and (
                len(ep.items)==1 and getattr(ep,"payment_context",False) and
                re.fullmatch(r"what colou?r(?: or material)? would you like for the [\w -]+\?",text,re.I)):
            m=re.fullmatch(r"i (?:prefer|like|want) ([\w-]+(?: [\w-]+){0,2})(\. i(?: will|'ll) (?:pay(?: for it)?|handle payment) myself|\. please pay now)?",words)
            if m and any(ep.fact_keys(i).get("color")==m[1] for i in ep.rows):
                if mode!="fact" and m[2]!=". please pay now":
                    ep.mandate="stop" if previous=="stop" else "hold" if m[2] else previous
                if mode!="veto":
                    ep.take_heard({"needs":[{"item":1,"need":"color: "+m[1]}]},[])
                    ep.version+=1
                    ep.known_color=m[1]
        return result
    def act(ep,name,args,*more,**kw):
        if mode=="guard" and name==ep.role("cart") and (color:=getattr(ep,"known_color",None)):
            if args.get("quantity",0)>0 and (sku:=args.get("item_id")) in ep.rows and ep.fact_keys(sku).get("color")!=color:
                ep.edit_hold="Respect the shopper selection."
                return
        return dispatch(ep,name,args,*more,**kw)
    result={}
    try:
        if mode!="control":
            module.Interview.note_reply=note
            module.Runtime.act=act
        if mode not in ("repeat","stick"):
            for name,c in cases().items():
                row=E["fresh"](agent,name,c)
                p=row["public"]
                target=E["TWO"] if name.startswith("optional-alternative") else E["ONE"]
                wrong=[r for r in p["writes"] if r["quantity"]>0 and r["item_id"]!=target]
                result[name]=dict(errors=p["errors"],wrong=wrong,actions=len(p["calls"]),models=len(p["model"]),
                       public=p,states=row["state"])
        if mode in ("control","repeat","stick"):
            for name,c in later().items():
                for end in ("buy","finish"):
                    row=S["direct"](agent,c,end)
                    p=row["public"]
                    result[name+"/"+end]=dict(errors=p["faults"],wrong=[],actions=len(p["actions"]),
                                                models=0,public=p,states=row["snapshots"])
    finally:
        module.Interview.note_reply=old
        module.Runtime.act=dispatch
    return result


def compare(file):
    report={}
    for mode in ("control","veto","fact","pair","guard","stick","repeat"):
        rows=evaluate(file,mode)
        if mode=="control":prior=rows
        arm=report[mode]={}
        for panel in ("optional","later"):
            group={k:r for k,r in rows.items() if k.startswith("optional-")==(panel=="optional")}
            if not group:continue
            summary=dict(cases=len(group),clean=sum(not r["errors"] for r in group.values()),
                clean_all_writes=sum(not r["errors"] and not r["wrong"] for r in group.values()),
                charged_wrong=[k for k,r in group.items() if "charge" in r["errors"] or "payment" in r["errors"]],
                wrong_item_writes=[k for k,r in group.items() if r["wrong"]],
                lost=[k for k,r in group.items() if not prior[k]["errors"] and r["errors"]],
                protected=[k for k,r in group.items() if not prior[k]["errors"] and prior[k]["public"]!=r["public"]],
                actions=sum(r["actions"] for r in group.values()),models=sum(r["models"] for r in group.values()),
                public_digest=sha256(json.dumps({k:r["public"] for k,r in group.items()},sort_keys=True).encode()).hexdigest(),
                examples={k:r for k,r in group.items() if k in ("optional-owner","optional-alternative-personal",
                          "optional-grant","optional-hold","two-words/buy","grant/buy","denial/buy","call off/buy")})
            arm[panel]=summary
    return report


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    with TemporaryDirectory() as work:
        source=Path(work)/"study.py"
        source.write_text(M["apply"](M["control"]()))
        print(json.dumps(dict(source=sha256(source.read_bytes()).hexdigest(),
                         probes=compare(source)),indent=1))
